import os
import sys
from pathlib import Path

# Ensure project root is in sys.path
_project_root = str(Path(__file__).resolve().parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from langchain.agents import create_agent
from langchain_nvidia_ai_endpoints import ChatNVIDIA

from backend.config import get_settings
from backend.tools.github_tools import get_github_tools
from backend.tools.gmail_tools import get_gmail_tools

settings = get_settings()
api_key = os.getenv("NVIDIA_API_KEY") or settings.nvidia_api_key

llm = ChatNVIDIA(
    model="nvidia/nemotron-3-ultra-550b-a55b",
    api_key=api_key,
    temperature=1,
    top_p=0.95,
    max_tokens=16384,
    reasoning_budget=16384,
    chat_template_kwargs={"enable_thinking": True},
)

github_tools = get_github_tools()
gmail_tools = get_gmail_tools()

agent = create_agent(
    llm,
    tools=github_tools + gmail_tools,
)

response = agent.invoke(
    {"messages": [{"role": "user", "content": "Get me the most recent emails that you would think is important to me."}]}
)

print(response["messages"][-1].content)