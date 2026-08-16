"""MCP Server manager."""
import os
import json
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

def _get_mcp_config() -> list:
    from backend.db import get_setting
    raw = os.getenv("MCP_SERVERS", "[]")
    try:
        configs = json.loads(raw)
        github_token = get_setting("github_token")
        for config in configs:
            if config.get("name") == "github" and github_token:
                if "env" not in config:
                    config["env"] = {}
                config["env"]["GITHUB_PERSONAL_ACCESS_TOKEN"] = github_token
        return configs
    except Exception as e:
        print(f"Error parsing MCP_SERVERS JSON: {e}")
        return []

_ACTIVE_CLIENTS = {}

async def _connect_server(config: dict):
    env = os.environ.copy()
    if "env" in config and isinstance(config["env"], dict):
        env.update(config["env"])
    server_params = StdioServerParameters(command=config["command"], args=config.get("args", []), env=env)
    transport = stdio_client(server_params)
    read, write = await transport.__aenter__()
    session = ClientSession(read, write)
    await session.__aenter__()
    await session.initialize()
    return {"transport": transport, "session": session}

async def reload_mcp_server(name: str):
    """Disconnect and remove a server so it reconnects on next use."""
    if name in _ACTIVE_CLIENTS:
        client = _ACTIVE_CLIENTS.pop(name)
        try:
            await client["session"].__aexit__(None, None, None)
            await client["transport"].__aexit__(None, None, None)
        except Exception as e:
            print(f"Error closing server {name}: {e}")

async def get_all_tools() -> list:
    """Connect to all configured MCP servers and return their tools."""
    tools = []
    configs = _get_mcp_config()
    for config in configs:
        name = config["name"]
        if name not in _ACTIVE_CLIENTS:
            try:
                _ACTIVE_CLIENTS[name] = await _connect_server(config)
            except Exception as e:
                print(f"Failed to connect MCP {name}: {e}")
                continue
        
        session = _ACTIVE_CLIENTS[name]["session"]
        try:
            mcp_tools = await session.list_tools()
            for t in mcp_tools.tools:
                tools.append({
                    "type": "function",
                    "function": {
                        "name": f"{name}__{t.name}",
                        "description": t.description or "",
                        "parameters": getattr(t, "input_schema", getattr(t, "inputSchema", {}))
                    }
                })
        except Exception as e:
            print(f"Failed to list tools for {name}: {e}")
    return tools

async def call_tool(full_name: str, arguments: dict):
    """Call a specific tool by its prefixed name (e.g., 'math__add')."""
    server_name, tool_name = full_name.split("__", 1)
    if server_name not in _ACTIVE_CLIENTS:
        raise ValueError(f"MCP server {server_name} not connected")
    
    session = _ACTIVE_CLIENTS[server_name]["session"]
    result = await session.call_tool(tool_name, arguments)
    if getattr(result, "isError", False):
        raise ValueError(f"Tool error: {result.content}")
    return result.content
