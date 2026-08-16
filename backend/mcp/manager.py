"""MCP Server Manager for PKOS with reliable process management and LangChain integration."""
import os
import json
import asyncio
import logging
from typing import Optional, Any
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langchain_core.tools import StructuredTool

from backend.config import get_settings
from backend.db import get_db, ConnectorModel
from backend.mcp.converter import convert_mcp_to_langchain_tool

logger = logging.getLogger("pkos.mcp.manager")


class MCPManager:
    def __init__(self):
        self.settings = get_settings()
        self.db = get_db()
        self._tools_cache: list[dict] = []
        self._server_cache_key: str = ""

    def get_configured_servers(self) -> list[dict]:
        """Combine environment MCP_SERVERS with database connectors that are enabled and ready."""
        configs = []
        # 1. From .env
        env_servers = self.settings.parsed_mcp_servers
        for s in env_servers:
            configs.append(s)

        # 2. From database
        try:
            db_connectors = self.db.get_connectors()
            for c in db_connectors:
                # Include enabled connectors with valid commands and connected status
                if c.enabled and c.command and c.status == "connected":
                    if not any(x.get("name") == c.id for x in configs):
                        configs.append({
                            "name": c.id,
                            "command": c.command,
                            "args": c.args,
                            "env": c.env,
                        })
        except Exception as e:
            logger.warning(f"Error fetching DB connectors in MCP manager: {e}")

        # Inject dynamic tokens
        github_token = self.settings.effective_github_token
        for cfg in configs:
            if cfg.get("name") == "github" and github_token:
                if "env" not in cfg:
                    cfg["env"] = {}
                cfg["env"]["GITHUB_PERSONAL_ACCESS_TOKEN"] = github_token

        return configs

    def _get_server_params(self, config: dict) -> StdioServerParameters:
        env = os.environ.copy()
        if "env" in config and isinstance(config["env"], dict):
            env.update(config["env"])
        return StdioServerParameters(
            command=config["command"],
            args=config.get("args", []),
            env=env
        )

    async def get_all_tools(self, force_refresh: bool = False) -> list[dict]:
        """Fetch all tools exposed by all configured MCP servers."""
        configs = self.get_configured_servers()
        cache_key = json.dumps([c.get("name") for c in configs])

        if self._tools_cache and cache_key == self._server_cache_key and not force_refresh:
            return self._tools_cache

        tools = []
        for config in configs:
            name = config.get("name", "unknown")
            command = config.get("command")
            if not command:
                continue

            try:
                params = self._get_server_params(config)
                async with asyncio.timeout(6.0):
                    async with stdio_client(params) as (read, write):
                        async with ClientSession(read, write) as session:
                            await session.initialize()
                            mcp_tools = await session.list_tools()
                            for t in mcp_tools.tools:
                                tools.append({
                                    "type": "function",
                                    "server": name,
                                    "function": {
                                        "name": f"{name}__{t.name}",
                                        "description": t.description or f"Tool {t.name} from {name}",
                                        "parameters": getattr(t, "input_schema", getattr(t, "inputSchema", {}))
                                    }
                                })
                            logger.info(f"Discovered {len(mcp_tools.tools)} tools from MCP server '{name}'")
            except Exception as e:
                logger.warning(f"Could not discover tools from MCP server '{name}': {e}")

        self._tools_cache = tools
        self._server_cache_key = cache_key
        return tools

    async def call_tool(self, full_name: str, arguments: dict) -> Any:
        """Execute a tool on the respective MCP server by prefixed name (e.g. 'github__search_repositories')."""
        if "__" not in full_name:
            raise ValueError(f"Invalid tool name '{full_name}'. Must be 'server__tool'.")

        server_name, tool_name = full_name.split("__", 1)
        configs = [c for c in self.get_configured_servers() if c.get("name") == server_name]
        if not configs:
            raise ValueError(f"MCP server '{server_name}' is not configured or enabled.")

        config = configs[0]
        params = self._get_server_params(config)

        try:
            async with asyncio.timeout(30.0):
                async with stdio_client(params) as (read, write):
                    async with ClientSession(read, write) as session:
                        await session.initialize()
                        result = await session.call_tool(tool_name, arguments)
                        if getattr(result, "isError", False):
                            raise ValueError(f"MCP Tool error: {result.content}")

                        # Format output
                        if hasattr(result, "content") and isinstance(result.content, list):
                            text_parts = []
                            for item in result.content:
                                if hasattr(item, "text"):
                                    text_parts.append(item.text)
                                elif isinstance(item, dict) and "text" in item:
                                    text_parts.append(item["text"])
                                else:
                                    text_parts.append(str(item))
                            return "\n".join(text_parts)
                        return result.content if hasattr(result, "content") else str(result)
        except Exception as e:
            logger.error(f"Error executing MCP tool {full_name}: {e}")
            raise

    async def reload_server(self, name: str):
        """Invalidate cache so tools refresh next turn."""
        self._tools_cache = []
        self._server_cache_key = ""

    async def get_langchain_tools(self) -> list[StructuredTool]:
        """Convert all available MCP tools into LangChain StructuredTools for the agent."""
        raw_tools = await self.get_all_tools()
        lc_tools = []
        for raw in raw_tools:
            try:
                tool = convert_mcp_to_langchain_tool(raw, self.call_tool)
                lc_tools.append(tool)
            except Exception as e:
                logger.warning(f"Could not convert MCP tool {raw.get('function', {}).get('name')}: {e}")
        return lc_tools


_mcp_manager: Optional[MCPManager] = None

def get_mcp_manager() -> MCPManager:
    global _mcp_manager
    if _mcp_manager is None:
        _mcp_manager = MCPManager()
    return _mcp_manager
