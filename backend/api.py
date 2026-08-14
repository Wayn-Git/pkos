"""FastAPI Router for PKOS."""
import os
import json
from fastapi import APIRouter
from pydantic import BaseModel
from openai import AsyncOpenAI
from backend.mcp import get_all_tools, call_tool

router = APIRouter()

def get_llm_client():
    gemini_key = os.getenv("GEMENI_API_KEY") or os.getenv("GEMINI_API_KEY")
    # # if gemini_key:
    # return OpenAI(
    #         base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    #         api_key=gemini_key
    #     ), os.getenv("LLM_MODEL", "gemini-2.5-flash")
    
    return AsyncOpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=os.getenv("NVIDIA_API_KEY", "dummy")
    ), os.getenv("LLM_MODEL", "nvidia/llama-3.1-nemotron-70b-instruct")

class ChatRequest(BaseModel):
    messages: list[dict]

SYSTEM_PROMPT = {
    "role": "system",
    "content": (
        "You are PKOS, a personal knowledge and automation assistant with access to MCP tools. "
        "You MUST use the provided tools (like github__search_repositories or browser__puppeteer_navigate) "
        "whenever the user asks to perform actions or fetch data. "
        "Do NOT reply that you lack access to accounts or repositories—use the available tools!"
    )
}

@router.post("/chat")
async def chat(req: ChatRequest):
    """Chat with the LLM, providing it all active MCP tools and DB context."""
    client, model_name = get_llm_client()
    tools = await get_all_tools()
    
    messages = [SYSTEM_PROMPT] + [dict(m) for m in req.messages]
    
    response = await client.chat.completions.create(
        model=model_name,
        messages=messages,
        tools=tools if tools else None,
        tool_choice="auto" if tools else None
    )
    
    message = response.choices[0].message
    if message.tool_calls:
        # Convert message to dict format suitable for OpenAI API history
        messages.append({
            "role": "assistant",
            "content": message.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments}
                } for tc in message.tool_calls
            ]
        })
        
        # Execute each tool and append the result
        for tc in message.tool_calls:
            try:
                args = json.loads(tc.function.arguments)
                tool_res = await call_tool(tc.function.name, args)
                content_str = json.dumps(tool_res, default=str) if not isinstance(tool_res, str) else tool_res
            except Exception as e:
                content_str = f"Error executing tool {tc.function.name}: {e}"
            
            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": content_str
            })
        
        # Second call to get final answer from LLM with tool output
        second_response = await client.chat.completions.create(
            model=model_name,
            messages=messages
        )
        return {"reply": second_response.choices[0].message.content}
    
    return {"reply": message.content}

@router.get("/mcp/tools")
async def list_mcp_tools():
    """List all available tools from all connected MCP servers."""
    return await get_all_tools()
