import os
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langchain_core.tools import tool
from langchain.agents import create_agent
# Or from langgraph.prebuilt import create_react_agent

NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY")

# 1. Initialize ChatNVIDIA model (ensure to use a model supporting function calling, e.g. meta/llama-3.1-70b-instruct)
llm = ChatNVIDIA(
    model="meta/llama-3.1-70b-instruct",
    api_key=NVIDIA_API_KEY,
)

# 2. Define tools using the @tool decorator with type annotations and docstring
@tool
def meow(message: str) -> str:
    """Returns a formatted meow response with the given message."""
    return f"meow {message} meow meow"

# 3. Create the agent with the model and tools
agent = create_agent(model=llm, tools=[meow])

# 4. Invoke the agent
response = agent.invoke({"messages": [{"role": "user", "content": "Say hi with meow"}]})

# Print responses
for msg in response["messages"]:
    print(f"[{msg.type.upper()}]: {msg.content}")
    if getattr(msg, "tool_calls", None):
        print(f"  Tool Calls: {msg.tool_calls}")