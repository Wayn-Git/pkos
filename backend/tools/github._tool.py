from langchain_core.tools import tool 

@tool
def get_weather(location: str) -> str:
    """Get the weather of any cities"""
    return f"The weather in {location} is really crazily window"

@tool
def get_number() -> int: 
    """Get the desired number"""
    return 25