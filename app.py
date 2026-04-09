"""Streamlit chat UI with login, conversation list, and RAG-powered agent."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage

from langchain_bot.auth import authenticate_user
from langchain_bot.agent import (
    get_agent, 
    get_thread_config, 
    build_thread_id,
)
from langchain_bot.rag_tool import initialize_vector_store
from langchain_bot.gmail_tools import initialize_gmail, is_gmail_available
from langchain_bot.context import SessionContext
from langchain_bot.hitl_utils import handle_interrupt


def init_session() -> None:
    """Initialize session defaults."""
    st.session_state.setdefault("conversations", {})
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("user_email", None)
    st.session_state.setdefault("user_role", None)
    st.session_state.setdefault("conversation_id", None)
    st.session_state.setdefault("vector_store_ready", False)
    st.session_state.setdefault("gmail_ready", False)


def start_new_conversation() -> None:
    """Reset chat history and issue a new conversation_id."""
    st.session_state.conversation_id = str(uuid4())
    st.session_state.messages = [
        AIMessage(content="Hi! I'm your e-commerce support assistant. I can help you with:\n\n"
                  "- 📦 **View your orders** - Ask about order status, history\n"
                  "- 📋 **Policy questions** - Returns, refunds, shipping info\n"
                  "- ❌ **Cancel orders** - Cancel orders that haven't shipped\n"
                  "- ↩️ **Return items** - Create return requests\n\n"
                  "How can I help you today?")
    ]
    st.session_state.conversations[st.session_state.conversation_id] = list(
        st.session_state.messages
    )
    save_conversation(
        st.session_state.conversation_id,
        st.session_state.user_email,
        st.session_state.messages,
    )


def ensure_conv_store() -> Path:
    """Ensure the conversation SQLite store exists and return its path."""
    path = Path(__file__).resolve().parent / "conversations.db"
    with sqlite3.connect(path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                user_email TEXT NOT NULL,
                messages TEXT NOT NULL
            )
            """
        )
        conn.commit()
    return path


def serialize_messages(messages):
    return json.dumps(
        [
            {"role": "human" if isinstance(m, HumanMessage) else "ai", "content": m.content}
            for m in messages
        ]
    )


def deserialize_messages(payload: str):
    raw = json.loads(payload)
    out = []
    for item in raw:
        if item.get("role") == "human":
            out.append(HumanMessage(content=item.get("content", "")))
        else:
            out.append(AIMessage(content=item.get("content", "")))
    return out


def save_conversation(conv_id: str, user_email: str, messages) -> None:
    store = ensure_conv_store()
    with sqlite3.connect(store) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO conversations (id, user_email, messages) VALUES (?, ?, ?)",
            (conv_id, user_email, serialize_messages(messages)),
        )
        conn.commit()


def load_conversations(user_email: str):
    store = ensure_conv_store()
    with sqlite3.connect(store) as conn:
        rows = conn.execute(
            "SELECT id, messages FROM conversations WHERE user_email = ?", (user_email,)
        ).fetchall()
    conversations = {}
    for conv_id, payload in rows:
        conversations[conv_id] = deserialize_messages(payload)
    return conversations


def load_conversation(conv_id: str) -> None:
    """Switch to an existing conversation by id."""
    if conv_id in st.session_state.conversations:
        st.session_state.conversation_id = conv_id
        st.session_state.messages = list(st.session_state.conversations[conv_id])


def get_db_path() -> Path:
    """Return the path to the ecommerce database."""
    return Path(__file__).resolve().parent / "ecommerce.db"


def save_pending_action(
    thread_id: str,
    user_email: str,
    action_type: str,
    order_id: int,
    product_name: str | None = None,
    reason: str | None = None,
) -> None:
    """
    Save a pending action to the database when agent is interrupted by HITL.
    
    Args:
        thread_id: The conversation thread ID (user_email:conversation_id)
        user_email: Customer email
        action_type: 'CANCEL_ORDER' or 'CREATE_RETURN'
        order_id: The order ID for the action
        product_name: Product name (for returns, None for cancellations)
        reason: Reason (for returns, None for cancellations)
    """
    db_path = get_db_path()
    now = datetime.now().isoformat()
    
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO pending_actions 
            (thread_id, user_email, action_type, order_id, product_name, reason, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 'PENDING', ?, ?)
            """,
            (thread_id, user_email, action_type, order_id, product_name, reason, now, now),
        )
        conn.commit()


def render_history() -> None:
    """Display chat history."""
    for msg in st.session_state.messages:
        role = "user" if isinstance(msg, HumanMessage) else "assistant"
        with st.chat_message(role):
            st.markdown(msg.content)


def chat_round(user_input: str) -> None:
    """Send the user prompt through the agent and save reply.
    
    Handles HITL (Human-in-the-Loop) interruption:
    - When agent calls action tools, HITL pauses
    - User is notified their request is pending admin approval
    """
    st.session_state.messages.append(HumanMessage(content=user_input))
    
    agent = get_agent()
    user_email = st.session_state.user_email
    conversation_id = st.session_state.conversation_id
    config = get_thread_config(user_email, conversation_id)
    
    thread_id = build_thread_id(user_email, conversation_id)
    
    user_context = f"[User: {user_email}] [Thread: {thread_id}] "
    new_message = {"role": "user", "content": user_context + user_input}
    
    context = SessionContext(
        user_email=user_email,
        conversation_id=conversation_id,
        role=st.session_state.user_role or "customer",
    )
    
    result = agent.invoke({"messages": [new_message]}, config=config, context=context)
    
    is_interrupted_flag, interrupt_response = handle_interrupt(result, thread_id, user_email)
    
    if is_interrupted_flag:
        agent_response = interrupt_response
    else:
        agent_response = result["messages"][-1].content if result.get("messages") else ""
    
    if not agent_response:
        agent_response = "I'm sorry, I couldn't process that request."
    
    st.session_state.messages.append(AIMessage(content=agent_response))
    
    if conversation_id:
        st.session_state.conversations[conversation_id] = list(st.session_state.messages)
        if user_email:
            save_conversation(conversation_id, user_email, st.session_state.messages)


def main() -> None:
    st.set_page_config(page_title="E-Commerce Support Bot", page_icon="🛒")
    st.title("🛒 E-Commerce Support Bot")
    st.caption("AI-powered assistant for policy questions, returns, shipping & more")

    load_dotenv()
    init_session()
    
    if not st.session_state.vector_store_ready:
        with st.spinner("🔄 Initializing knowledge base..."):
            try:
                initialize_vector_store()
                st.session_state.vector_store_ready = True
            except Exception as e:
                st.error(f"Failed to initialize knowledge base: {e}")
                st.stop()
    
    if not st.session_state.gmail_ready:
        st.session_state.gmail_ready = initialize_gmail()

    user_email = st.session_state.user_email
    user_role = st.session_state.user_role

    if not user_email:
        with st.form("login_form"):
            st.subheader("Login")
            email = st.text_input("Email", value="mukundvalluru@gmail.com")
            password = st.text_input("Password", type="password", value="test@123")
            role = st.selectbox("Role", ["customer", "admin"], index=0)
            submitted = st.form_submit_button("Login")
            if submitted:
                user = authenticate_user(email.strip(), password.strip(), role.strip())
                if user:
                    st.session_state.user_email = user["email"]
                    st.session_state.user_role = user["role"]
                    st.session_state.conversations = load_conversations(user["email"])
                    if st.session_state.conversations:
                        # Load first conversation
                        first = next(iter(st.session_state.conversations))
                        load_conversation(first)
                    else:
                        start_new_conversation()
                    st.success(f"Logged in as {user['email']} ({user['role']})")
                    st.rerun()
                else:
                    st.error("Invalid credentials. Use the seeded users from the database.")
        return

    with st.sidebar:
        st.header("💬 Conversations")
        conv_ids = list(st.session_state.conversations.keys())
        if conv_ids:
            current = (
                conv_ids.index(st.session_state.conversation_id)
                if st.session_state.conversation_id in conv_ids
                else 0
            )
            selected = st.selectbox("Select conversation", conv_ids, index=current)
            if selected != st.session_state.conversation_id:
                load_conversation(selected)
                st.rerun()
        if st.button("➕ Start new conversation"):
            start_new_conversation()
            st.rerun()
        
        st.divider()
        st.subheader("ℹ️ I can help with:")
        st.markdown("""
        -  **View orders** & status
        -  **Policy questions**
        -  **Cancel orders**
        -  **Return items**
        -  **Refund status**
        -  **Shipping info**
        """)
        
        # Show Gmail status
        if is_gmail_available():
            st.success("📧 Gmail: Enabled")
        else:
            st.warning("📧 Gmail: Not configured")
        
        st.divider()
        if st.button("🚪 Logout"):
            st.session_state.user_email = None
            st.session_state.user_role = None
            st.session_state.conversations = {}
            st.session_state.messages = []
            st.session_state.conversation_id = None
            st.rerun()

    st.info(
        f"👤 Logged in as **{user_email}** ({user_role})"
    )

    render_history()

    prompt = st.chat_input("Ask me about our policies, returns, shipping...")
    if prompt:
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("🔍 Searching policies..."):
                chat_round(prompt)
                # Display the latest response
                st.markdown(st.session_state.messages[-1].content)


if __name__ == "__main__":
    main()