"""MCP Tools API endpoints."""
from typing import Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.mcp import get_mcp_manager

router = APIRouter()


class ToolCallRequest(BaseModel):
    name: str
    arguments: dict[str, Any] = {}


@router.get("/mcp/tools")
async def list_mcp_tools():
    """List all available tools across connected MCP servers."""
    mcp = get_mcp_manager()
    return await mcp.get_all_tools()


@router.post("/mcp/call")
async def call_mcp_tool(req: ToolCallRequest):
    """Directly invoke an MCP tool by full name (e.g. 'github__search_repositories')."""
    mcp = get_mcp_manager()
    try:
        res = await mcp.call_tool(req.name, req.arguments)
        return {"result": res}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
