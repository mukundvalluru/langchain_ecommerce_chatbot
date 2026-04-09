AI-Powered E-commerce Support Agent

A production-grade customer support system built with LangChain (v1.x), LangGraph, and Streamlit. This agent features a hybrid architecture combining Retrieval-Augmented Generation (RAG) for policy queries and SQL-integrated tools for transactional operations.



🚀 Features

Intelligent Routing: Uses a graph-based state machine to route queries between RAG tools and database tools.



RAG (Retrieval-Augmented Generation): Answers customer questions about shipping, returns, and FAQs using a vector store.



SQL Tool Integration: Directly queries an SQLite database to fetch order history and status.



Human-in-the-Loop (HITL): Includes an Admin Dashboard where sensitive actions (like order cancellations or returns) are held for manual approval.



Stateful Memory: Persistent conversation history using SQLite-based checkpointers.



Modern Tooling: Built with uv for lightning-fast dependency management.



🛠️ Tech Stack

Framework: LangChain, LangGraph



LLM: OpenAI GPT-4o



Database: SQLite (Transactional), ChromaDB (Vector Store)



UI: Streamlit



Environment: Python (managed by uv)



📂 Project Structure

Plaintext

├── app.py                  # Customer-facing Streamlit app

├── app\_admin.py            # Admin Dashboard (Human-in-the-loop)

├── policies/               # Source documents for RAG

├── src/

│   └── langchain\_bot/

│       ├── agent.py        # LangGraph state machine logic

│       ├── rag\_tool.py     # ChromaDB \& Embedding setup

│       ├── sql\_tools.py    # Database query tools

│       ├── action\_tools.py # Order management logic

│       └── auth.py         # User authentication

└── ecommerce\_setup.sql     # Database schema and seed data

⚙️ Setup \& Installation

1\. Prerequisites

Ensure you have uv installed. If not, install it via:



Bash

curl -LsSf https://astral.sh/uv/install.sh | sh

2\. Environment Variables

Create a .env file in the root directory and add your OpenAI API key:



Plaintext

OPENAI\_API\_KEY=your\_openai\_api\_key\_here

CHECKPOINTS\_DB\_PATH=checkpoints.sqlite

3\. Install Dependencies

Bash

python -m uv sync

4\. Initialize the Database

Before running the app, set up your SQLite database and vector store:



Bash

python -m uv run python -m langchain\_bot.db\_init

🖥️ Running the Application

Customer Interface

Launch the main customer support chat:



Bash

python -m uv run streamlit run app.py

Admin Dashboard (Approvals)

Launch the admin panel on a separate port to approve or reject pending actions:



python -m uv run streamlit run app\_admin.py --server.port 8502



🧪 Example Scenarios to Test

Policy Inquiry: Ask, "What is your return policy for damaged items?" (Triggers RAG).



Order Status: Ask, "Can you show me my recent orders?" (Triggers SQL tools).



Complex Action: Ask, "I want to return the keyboard from my last order."



The agent will initiate the process.



Check the Admin Dashboard to approve the return.



The agent will then confirm the return to the customer.

