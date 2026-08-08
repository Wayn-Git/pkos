import os

import pprint


from langchain_nvidia_ai_endpoints import ChatNVIDIA

from langchain.agents import create_agent

from langchain_core.tools import tool 

@tool
def get_weather(location: str) -> str:
    """Get the weather of any cities"""
    return f"The weather in {location} is really crazily window"

@tool
def get_number() -> int: 
    """Get the number the user asks for"""
    return 25



llm = ChatNVIDIA(
  model="nvidia/nemotron-3-ultra-550b-a55b",
  api_key=os.getenv("NVIDIA_API_KEY"), 
  temperature=1,
  top_p=0.95,
  max_tokens=16384,
  reasoning_budget=16384,
  chat_template_kwargs={"enable_thinking":True},
)
agent = create_agent(
    llm,
    tools = [get_weather, get_number]
)

response = agent.invoke(
    {"messages": [{"role": "user", "content": "Get me a number" }]}
)

print(response["messages"][-1].content)