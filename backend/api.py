"""FastAPI Router for PKOS using LangChain and NVIDIA NIM."""
import os
import json
from fastapi import APIRouter
from pydantic import BaseModel
from backend.mcp import get_all_tools, call_tool

from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langchain_core.tools import StructuredTool
from langchain.agents import create_agent
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

router = APIRouter()

def get_llm_client():
    model_name = os.getenv("LLM_MODEL", "meta/llama-3.1-70b-instruct")
    api_key = os.getenv("NVIDIA_API_KEY")
    return ChatNVIDIA(
        model=model_name,
        api_key=api_key,
    )

class ChatRequest(BaseModel):
    messages: list[dict]

SYSTEM_PROMPT_TEXT = (
    "You are PKOS, a personal knowledge and automation assistant with access to MCP tools. "
    "You MUST use the provided tools (like github__search_repositories or browser__puppeteer_navigate) "
    "whenever the user asks to perform actions or fetch data. "
    "Do NOT reply that you lack access to accounts or repositories—use the available tools!"
)

import asyncio
from pydantic import create_model, Field

def _json_schema_to_pydantic(name: str, schema: dict):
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
            
    return create_model(f"{name}_input", **fields)

def _convert_mcp_to_langchain_tool(mcp_tool: dict) -> StructuredTool:
    """Convert an MCP tool definition into a LangChain StructuredTool with full args_schema."""
    fn_def = mcp_tool["function"]
    name = fn_def["name"]
    description = fn_def.get("description") or f"MCP tool {name}"
    parameters = fn_def.get("parameters", {})
    args_schema = _json_schema_to_pydantic(name, parameters)

    async def _arun(**kwargs) -> str:
        clean_args = {k: v for k, v in kwargs.items() if v is not None}
        res = await call_tool(name, clean_args)
        return json.dumps(res, default=str) if not isinstance(res, str) else res

    def _run(**kwargs) -> str:
        clean_args = {k: v for k, v in kwargs.items() if v is not None}
        res = asyncio.run(call_tool(name, clean_args))
        return json.dumps(res, default=str) if not isinstance(res, str) else res

    return StructuredTool.from_function(
        func=_run,
        coroutine=_arun,
        name=name,
        description=description,
        args_schema=args_schema,
    )       

from fastapi import HTTPException

@router.post("/chat")
async def chat(req: ChatRequest):
    """Chat with the LLM, executing tool workflows automatically via LangChain."""
    try:
        llm = get_llm_client()
        raw_tools = await get_all_tools()
        
        lc_tools = [_convert_mcp_to_langchain_tool(t) for t in raw_tools]
        
        agent = create_agent(model=llm, tools=lc_tools)
        
        formatted_messages = [SystemMessage(content=SYSTEM_PROMPT_TEXT)]
        for m in req.messages:
            role = m.get("role")
            content = m.get("content", "")
            if not content or not str(content).strip():
                continue
            if role == "user":
                formatted_messages.append(HumanMessage(content=content))
            elif role == "assistant":
                formatted_messages.append(AIMessage(content=content))

        result = await agent.ainvoke({"messages": formatted_messages})
        
        reply_str = ""
        for msg in reversed(result["messages"]):
            if isinstance(msg, AIMessage) and msg.content:
                content = msg.content
                if isinstance(content, list):
                    text = "".join([c.get("text", "") if isinstance(c, dict) else str(c) for c in content]).strip()
                else:
                    text = str(content or "").strip()
                if text:
                    reply_str = text
                    break

        if not reply_str:
            for msg in reversed(result["messages"]):
                if hasattr(msg, "content") and msg.content:
                    text = str(msg.content).strip()
                    if text:
                        reply_str = text
                        break

        return {"reply": reply_str or "Completed request."}
    except Exception as e:
        print(f"Error in /chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/mcp/tools")
async def list_mcp_tools():
    """List all available tools from all connected MCP servers."""
    return await get_all_tools()

