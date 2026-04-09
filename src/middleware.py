"""Logging middleware for the e-commerce support agent."""
from datetime import datetime
from langchain.agents.middleware import wrap_model_call, wrap_tool_call

@wrap_model_call
def model_logging_middleware(request, handler):
    """Middleware that logs all model calls with timestamps."""

    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    # Log the request
    messages = request.state.get('messages', [])
    print(f"\n [{timestamp}] MODEL REQUEST")
    #print(f"   Model: {getattr(request, 'model', 'unknown')}")
    print(f"   Messages: {len(messages)} in conversation")

    if messages:
        last_msg = messages[-1]
        content = last_msg.content
        print(f"   Last message: {content}")

    # Call the actual model
    try:
        response = handler(request)        
        # Log the response
        print(f" [{timestamp}] MODEL RESPONSE received")
        last_msg=response.result[0]
        print(f"   Response content: {last_msg.content}")

        if last_msg.tool_calls:
           for tc in last_msg.tool_calls:
               print(f" Tool Call: {tc}")

        return response

        

    except Exception as e:
        print(f" [{timestamp}] MODEL ERROR: {e}")
        raise

@wrap_tool_call
def tool_logging_middleware(request, handler):
    """Middleware that logs all tool calls with timestamps."""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # Get state from request, then messages from state
    state = getattr(request, 'state', {})
    messages = state.get('messages', [])

    # Get tool name and input from the last message's tool_calls
    tool_name = 'unknown'
    tool_input = {}
    
    if messages:
        last_msg = messages[-1]
        # Check if the last message has tool_calls
        if hasattr(last_msg, 'tool_calls') and last_msg.tool_calls:
            # Get the first tool call (most recent)
            tool_call = last_msg.tool_calls[0]
            tool_name = tool_call.get('name', 'unknown')
            tool_input = tool_call.get('args', {})

        elif hasattr(last_msg, 'content') and isinstance(last_msg.content, list):
            # Sometimes tool_calls are in content
            for item in last_msg.content:
                if hasattr(item, 'tool_calls') and item.tool_calls:
                    tool_call = item.tool_calls[0]
                    tool_name = tool_call.get('name', 'unknown')
                    tool_input = tool_call.get('args', {})
                    break

    
    # Log the tool call
    print(f"\n [{timestamp}] TOOL CALL: {tool_name}")

    # Truncate long inputs
    input_str = str(tool_input)
    if len(input_str) > 200:
        input_str = input_str[:200] + "..."

    print(f"   Input: {input_str}")

    # Call the actual tool
    try:
        response = handler(request)

        # Log the response
        print(f"[{timestamp}] TOOL RESPONSE from {tool_name}")

        return response

    except Exception as e:
        print(f"[{timestamp}] TOOL ERROR ({tool_name}): {e}")
        raise

def get_logging_middleware() -> list:
    """Return the list of logging middleware to apply to the agent."""
    return [model_logging_middleware, tool_logging_middleware]

__all__ = [
    "model_logging_middleware", 
    "tool_logging_middleware", 
    "get_logging_middleware",
]