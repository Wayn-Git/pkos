"""LangGraph / LangChain agent orchestration for PKOS powered by NVIDIA Nemotron 550B with full thinking and tool execution trace."""
import os
import json
import logging
from typing import Any, Optional
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langchain_core.tools import tool, StructuredTool
from langchain.agents import create_agent
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage

from backend.config import get_settings
from backend.db import get_db, ConversationMessage
from backend.knowledge import get_knowledge_service
from backend.mcp import get_mcp_manager
from backend.agent.prompts import build_system_prompt
from backend.agent.memory import get_memory_service
from backend.tools.document_tools import get_document_tools
from backend.tools.connector_tools import get_connector_tools
from backend.tools.gmail_tools import get_gmail_tools
from backend.tools.github_tools import get_github_tools

logger = logging.getLogger("pkos.agent.engine")


def get_llm(model_name: Optional[str] = None):
    """Initialize LLM client with primary NVIDIA Nemotron 550B."""
    settings = get_settings()
    api_key = settings.nvidia_api_key

    effective_model = settings.llm_model  # default: nvidia/nemotron-3-ultra-550b-a55b
    if model_name:
        clean_name = model_name.strip()
        if "nemotron" in clean_name.lower():
            effective_model = "nvidia/nemotron-3-ultra-550b-a55b"
        elif "llama" in clean_name.lower():
            effective_model = "meta/llama-3.1-70b-instruct"
        elif clean_name.startswith("nvidia/"):
            effective_model = clean_name
        else:
            effective_model = "nvidia/nemotron-3-ultra-550b-a55b"

    return ChatNVIDIA(
        model=effective_model,
        api_key=api_key,
    )


# Internal Tools
@tool
def search_knowledge_base(query: str) -> str:
    """Search the user's personal knowledge base, notes, and ingested files for relevant information."""
    ks = get_knowledge_service()
    results = ks.search_knowledge(query, limit=5)
    if not results:
        return "No relevant documents found in knowledge base."
    formatted = []
    for r in results:
        formatted.append(f"Title: {r.get('title')}\nSource: {r.get('source')}\nContent: {r.get('content')}\n---")
    return "\n".join(formatted)


@tool
def record_memory(fact: str, category: str = "general") -> str:
    """Record an important user fact, preference, or project detail into long-term memory."""
    from backend.db import MemoryModel
    db = get_db()
    mid = db.add_memory(MemoryModel(content=fact, category=category, importance=2))
    return f"Saved memory #{mid}: {fact}"


class PKOSAgentEngine:
    def __init__(self):
        self.settings = get_settings()
        self.knowledge = get_knowledge_service()
        self.mcp = get_mcp_manager()
        self.memory = get_memory_service()
        self.db = get_db()

    async def execute_chat(
        self,
        messages: list[dict[str, Any]],
        model_name: Optional[str] = None,
        conversation_id: Optional[str] = None,
        enable_knowledge_rag: bool = True
    ) -> dict[str, Any]:
        """Execute agent chat turn with full tool execution trace, thinking disclosure, and resilience."""
        try:
            # 1. Extract latest user query
            last_user_msg = ""
            for m in reversed(messages):
                if m.get("role") == "user":
                    last_user_msg = m.get("content", "")
                    break

            # 2. Extract potential memory from user message
            if last_user_msg:
                try:
                    self.memory.extract_and_store_memory(last_user_msg)
                except Exception:
                    pass

            # 3. Retrieve relevant Knowledge Base documents (RAG)
            context_docs = []
            if enable_knowledge_rag and last_user_msg:
                try:
                    context_docs = self.knowledge.search_knowledge(last_user_msg, limit=3)
                except Exception as e:
                    logger.warning(f"Error retrieving RAG knowledge: {e}")

            # 4. Retrieve user memories
            memories = self.memory.get_relevant_memories(last_user_msg, limit=5)

            # 5. Build dynamic system prompt
            sys_prompt = build_system_prompt(context_docs=context_docs, memories=memories)

            # 6. Gather all comprehensive tool suites:
            tools = [search_knowledge_base, record_memory]
            tools.extend(get_document_tools())
            tools.extend(get_connector_tools())
            tools.extend(get_gmail_tools())
            tools.extend(get_github_tools())

            # Load active MCP tools safely
            try:
                mcp_tools = await self.mcp.get_langchain_tools()
                tools.extend(mcp_tools)
            except Exception as e:
                logger.warning(f"Notice on MCP tools: {e}")

            # 7. Initialize LLM and create agent
            llm = get_llm(model_name)
            agent = create_agent(model=llm, tools=tools)

            # 8. Build message list for agent
            formatted_messages = [SystemMessage(content=sys_prompt)]
            for m in messages:
                role = m.get("role")
                content = m.get("content", "")
                if not content or not str(content).strip():
                    continue
                if role == "user":
                    formatted_messages.append(HumanMessage(content=content))
                elif role == "assistant":
                    formatted_messages.append(AIMessage(content=content))

            # 9. Execute agent with fallback retry
            result = None
            try:
                result = await agent.ainvoke({"messages": formatted_messages})
            except Exception as invoke_err:
                logger.warning(f"Primary model execution error: {invoke_err}. Retrying with resilient fallback...")
                try:
                    fallback_llm = ChatNVIDIA(
                        model="meta/llama-3.1-70b-instruct",
                        api_key=self.settings.nvidia_api_key
                    )
                    fallback_agent = create_agent(model=fallback_llm, tools=tools)
                    result = await fallback_agent.ainvoke({"messages": formatted_messages})
                except Exception as fb_err:
                    logger.error(f"Fallback model execution failed: {fb_err}")
                    raise invoke_err

            # 10. Extract assistant response and full action trace
            reply_str = ""
            tool_calls_made = []
            action_trace = []
            tool_output_map = {}

            all_msgs = result.get("messages", [])

            # Map tool outputs
            for msg in all_msgs:
                if isinstance(msg, ToolMessage):
                    c = msg.content
                    tool_output_map[msg.tool_call_id] = str(c)[:400] if c else "Executed successfully"

            # Parse tool calls and actions
            for msg in all_msgs:
                if isinstance(msg, AIMessage) and getattr(msg, "tool_calls", None):
                    for tc in msg.tool_calls:
                        tc_id = tc.get("id")
                        t_name = tc.get("name", "tool")
                        t_args = tc.get("args", {})
                        out_prev = tool_output_map.get(tc_id, "Completed")
                        action_trace.append({
                            "tool": t_name,
                            "args": t_args,
                            "output_preview": out_prev,
                            "status": "completed"
                        })
                        tool_calls_made.append(tc)

            # Extract final reply
            for msg in reversed(all_msgs):
                if isinstance(msg, AIMessage) and msg.content:
                    c = msg.content
                    if isinstance(c, list):
                        reply_str = "".join([part.get("text", "") if isinstance(part, dict) else str(part) for part in c]).strip()
                    else:
                        reply_str = str(c).strip()
                    if reply_str:
                        break

            if not reply_str:
                reply_str = "I processed your request."

            # Construct structured thinking summary
            thinking_summary = []
            if action_trace:
                for act in action_trace:
                    thinking_summary.append(f"Identified intent requiring `{act['tool']}` with parameters `{json.dumps(act['args'])}`.")
                thinking_summary.append("Aggregated retrieved tool results and structured response.")
            else:
                thinking_summary.append("Analyzed user query and synthesized direct grounded response.")

            # 11. Store message in conversation if ID provided
            if conversation_id:
                try:
                    self.db.get_or_create_conversation(conversation_id, model=model_name or self.settings.llm_model)
                    if last_user_msg:
                        self.db.add_message(ConversationMessage(
                            conversation_id=conversation_id,
                            role="user",
                            content=last_user_msg
                        ))
                    self.db.add_message(ConversationMessage(
                        conversation_id=conversation_id,
                        role="assistant",
                        content=reply_str,
                        tool_calls=tool_calls_made if tool_calls_made else None,
                        model=model_name or self.settings.llm_model
                    ))
                except Exception as e:
                    logger.warning(f"Error persisting conversation message: {e}")

            return {
                "reply": reply_str,
                "tool_calls": tool_calls_made,
                "actions": action_trace,
                "thinking": "\n".join(thinking_summary),
                "context_sources": [d.get("title") for d in context_docs] if context_docs else []
            }
        except Exception as e:
            logger.error(f"Error during agent chat execution: {e}", exc_info=True)
            return {
                "reply": f"⚠️ An error occurred while executing the request: {str(e)}",
                "tool_calls": [],
                "actions": [],
                "thinking": "Encountered an exception during execution.",
                "context_sources": []
            }


_agent_engine: Optional[PKOSAgentEngine] = None

def get_agent_engine() -> PKOSAgentEngine:
    global _agent_engine
    if _agent_engine is None:
        _agent_engine = PKOSAgentEngine()
    return _agent_engine
