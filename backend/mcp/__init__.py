"""MCP Package exports."""
from backend.mcp.manager import get_mcp_manager, MCPManager
from backend.mcp.converter import convert_mcp_to_langchain_tool

async def get_all_tools():
    return await get_mcp_manager().get_all_tools()

async def call_tool(full_name: str, arguments: dict):
    return await get_mcp_manager().call_tool(full_name, arguments)

async def reload_mcp_server(name: str):
    return await get_mcp_manager().reload_server(name)
