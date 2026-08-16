"""Dynamic conversion of MCP Tool definitions into LangChain StructuredTools with safe error handling."""
import json
import asyncio
import logging
from typing import Any, Callable
from pydantic import create_model, Field
from langchain_core.tools import StructuredTool

logger = logging.getLogger("pkos.mcp.converter")


def json_schema_to_pydantic(name: str, schema: dict) -> Any:
    """Dynamically convert a JSON Schema dict into a Pydantic model for LangChain StructuredTool."""
    if not isinstance(schema, dict) or "properties" not in schema:
        return None
        
    props = schema.get("properties", {})
    required = set(schema.get("required", []))
    fields = {}
    
    type_map = {
        "string": str,
        "integer": int,
        "number": float,
        "boolean": bool,
        "array": list,
        "object": dict,
    }
    
    for prop_name, prop_info in props.items():
        if not isinstance(prop_info, dict):
            prop_info = {}
        prop_type = type_map.get(prop_info.get("type"), str)
        desc = prop_info.get("description", "")
        if prop_name in required:
            fields[prop_name] = (prop_type, Field(description=desc))
        else:
            fields[prop_name] = (prop_type | None, Field(default=None, description=desc))
            
    try:
        return create_model(f"{name}_input", **fields)
    except Exception as e:
        logger.warning(f"Failed to create pydantic schema for {name}: {e}")
        return None


def convert_mcp_to_langchain_tool(
    mcp_tool: dict,
    call_handler: Callable[[str, dict], Any]
) -> StructuredTool:
    """Convert an MCP tool definition into a LangChain StructuredTool with safe exception boundaries."""
    fn_def = mcp_tool.get("function", {})
    name = fn_def.get("name", "unnamed_tool")
    description = fn_def.get("description") or f"MCP tool {name}"
    parameters = fn_def.get("parameters", {})
    args_schema = json_schema_to_pydantic(name, parameters)

    async def _arun(**kwargs) -> str:
        clean_args = {k: v for k, v in kwargs.items() if v is not None}
        try:
            res = await call_handler(name, clean_args)
            if isinstance(res, (dict, list)):
                return json.dumps(res, default=str)
            return str(res)
        except Exception as e:
            logger.warning(f"Handled error in MCP tool '{name}': {e}")
            return f"Error executing tool '{name}': {str(e)}"

    def _run(**kwargs) -> str:
        clean_args = {k: v for k, v in kwargs.items() if v is not None}
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    res = pool.submit(lambda: asyncio.run(call_handler(name, clean_args))).result()
            else:
                res = asyncio.run(call_handler(name, clean_args))
        except Exception as e:
            logger.warning(f"Handled error in MCP tool '{name}': {e}")
            return f"Error executing tool '{name}': {str(e)}"
            
        if isinstance(res, (dict, list)):
            return json.dumps(res, default=str)
        return str(res)

    return StructuredTool.from_function(
        func=_run,
        coroutine=_arun,
        name=name,
        description=description,
        args_schema=args_schema,
    )
