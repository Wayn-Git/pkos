import os
import json
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from backend.models.chat import ChatRequest

# Use langgraph's create_react_agent to build a streaming agent
from langgraph.prebuilt import create_react_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from backend.config import get_settings
from backend.tools.github_tools import get_github_tools
from backend.tools.gmail_tools import get_gmail_tools

router = APIRouter()

def get_agent():
    settings = get_settings()
    
    # Auto-detect provider based on available keys if not explicitly set
    gemini_key = (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GEMENI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
        or getattr(settings, 'gemini_api_key', None)
        or getattr(settings, 'gemeni_api_key', None)
        or getattr(settings, 'google_api_key', None)
    )
    
    nvidia_key = os.getenv("NVIDIA_API_KEY") or getattr(settings, 'nvidia_api_key', None)
    
    PROVIDER = os.getenv("LLM_PROVIDER")
    if not PROVIDER:
        PROVIDER = "gemini" if gemini_key else "nvidia"
    
    if PROVIDER == "gemini":
        llm = ChatGoogleGenerativeAI(
            model="gemini-3.6-flash", 
            api_key=gemini_key,
        )
    else:
        llm = ChatNVIDIA(
            model="nvidia/nemotron-3-ultra-550b-a55b",
            api_key=nvidia_key,
            temperature=1,
            top_p=0.95,
        )
        
    github_tools = get_github_tools()
    gmail_tools = get_gmail_tools()
    
    system_prompt = (
        "You are PKOS, a helpful AI assistant. "
        "IMPORTANT: Always format your responses using rich, structured Markdown. "
        "Use headings (##, ###) for clear hierarchy. "
        "Use **bold** and *italics* for emphasis. "
        "Use bulleted or numbered lists for multiple items. "
        "Always format code and commands in proper markdown code blocks with syntax highlighting. "
        "When presenting structured data or comparisons, always use Markdown tables."
    )
    
    agent = create_react_agent(
        llm, 
        tools=github_tools + gmail_tools,
        prompt=system_prompt
    )
    return agent

_agent = None

@router.post("/chat")
async def chat_endpoint(request: ChatRequest):
    global _agent
    if _agent is None:
        _agent = get_agent()
        
    async def generate():
        formatted_messages = [
            ("user" if msg.role == "user" else "assistant", msg.content) 
            for msg in request.messages
        ]
        
        try:
            # Stream messages token by token
            async for msg, metadata in _agent.astream(
                {"messages": formatted_messages},
                stream_mode="messages"
            ):
                # Print debug info
                print(f"DEBUG msg type: {type(msg)}, content: {getattr(msg, 'content', None)}")
                if hasattr(msg, "content") and msg.content:
                    if isinstance(msg.content, str):
                        yield f"data: {json.dumps({'content': msg.content})}\n\n"
                    elif isinstance(msg.content, list) and len(msg.content) > 0:
                        # Handle list content (common with Gemini)
                        text_parts = [p.get("text", "") for p in msg.content if isinstance(p, dict)]
                        if text_parts:
                            yield f"data: {json.dumps({'content': ''.join(text_parts)})}\n\n"
                elif hasattr(msg, "tool_calls") and msg.tool_calls:
                    for tool_call in msg.tool_calls:
                        tool_msg = f'\n> Using {tool_call["name"]}...\n'
                        yield f"data: {json.dumps({'content': tool_msg})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        finally:
            yield "data: [DONE]\n\n"
            
    return StreamingResponse(generate(), media_type="text/event-stream")
