"""Interactive agent playground — invoke the PKOS agent with all tools.

This is NOT a test.  It creates a LangGraph agent wired to both GitHub
and Gmail tools and sends a user query to it.  Use it to experiment
with the agent interactively.

Run from the project root::

    .venv/bin/python experiments/agent_playground.py
"""

import os
import sys
from pathlib import Path

# Ensure project root is in sys.path
_project_root = str(Path(__file__).resolve().parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from langchain.agents import create_agent  # noqa: E402
from langchain_google_genai import ChatGoogleGenerativeAI  # noqa: E402
from langchain_nvidia_ai_endpoints import ChatNVIDIA  # noqa: E402

from backend.config import get_settings  # noqa: E402
from backend.tools.github_tools import get_github_tools  # noqa: E402
from backend.tools.gmail_tools import get_gmail_tools  # noqa: E402

settings = get_settings()

# ── Select LLM Provider ─────────────────────────────────────────────
PROVIDER = os.getenv("LLM_PROVIDER", "gemini")  # "gemini" or "nvidia"

if PROVIDER == "gemini":
    gemini_key = (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GEMENI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
        or settings.gemini_api_key
        or settings.gemeni_api_key
        or settings.google_api_key
    )
    if not gemini_key:
        print("ERROR: Neither GEMINI_API_KEY nor GOOGLE_API_KEY is set.")
        print("Please check your .env file at the project root.")
        sys.exit(1)

    llm = ChatGoogleGenerativeAI(
        model="gemini-3.6-flash",
        api_key=gemini_key,
    )
else:
    nvidia_key = os.getenv("NVIDIA_API_KEY") or settings.nvidia_api_key
    if not nvidia_key:
        print("ERROR: NVIDIA_API_KEY is not set in .env.")
        sys.exit(1)

    llm = ChatNVIDIA(
        model="nvidia/nemotron-3-ultra-550b-a55b",
        api_key=nvidia_key,
        temperature=1,
        top_p=0.95,
    )

# ── Wire Agent ──────────────────────────────────────────────────────
github_tools = get_github_tools()
gmail_tools = get_gmail_tools()

agent = create_agent(
    llm,
    tools=github_tools + gmail_tools,
)

response = agent.invoke(
    {
        "messages": [
            {
                "role": "user",
                "content": (
                    "Get me the 5 most recent emails that I've received and my top 5 most recent github repositories"
                ),
            }
        ]
    }
)

print(response["messages"][-1].content)
