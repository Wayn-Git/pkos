"""Prompt engineering and dynamic system prompt builder for PKOS."""
from typing import Optional
from backend.db import get_db, SkillModel, MemoryModel, ConnectorModel


BASE_SYSTEM_PROMPT = """You are PKOS (Personal Knowledge Operating System), an autonomous single-user second-brain AI assistant.
You are powered by NVIDIA Nemotron 550B and have direct access to the user's personal knowledge base, long-term memory, and MCP automation tools.

### Core Execution Rules:
1. Actively use your available tools when the user requests information from repositories, files, web pages, or external services.
2. Ground your responses in the retrieved knowledge base context when provided.
3. Be concise, direct, structured, and high-signal. Avoid unnecessary preambles or filler.
4. When formatting lists, comparisons, repositories, emails, or tabular data, ALWAYS generate clean GitHub Flavored Markdown (GFM) tables with proper column headers and rows, or formatted bullet lists with bold keys.
"""


def build_system_prompt(
    context_docs: Optional[list[dict]] = None,
    memories: Optional[list[MemoryModel]] = None,
    custom_instruction: Optional[str] = None
) -> str:
    """Construct dynamic system prompt with active skills, retrieved context, connected identities, and user memories."""
    db = get_db()
    prompt_parts = [BASE_SYSTEM_PROMPT]

    # 1. Inject Connected Accounts & Identities
    try:
        connectors = db.get_connectors()
        connected = [c for c in connectors if c.status == "connected" and c.enabled]
        if connected:
            prompt_parts.append("\n### Connected User Accounts & Integrations:")
            for c in connected:
                acc_info = f" (Account: {c.account})" if c.account else ""
                prompt_parts.append(f"- **{c.name}**: Connected{acc_info}")
            
            # Special identity instructions
            gh = next((c for c in connected if c.id == "github"), None)
            if gh and gh.account:
                prompt_parts.append(
                    f"\n**IMPORTANT IDENTIFICATION RULE FOR GITHUB**: The authenticated GitHub user is `{gh.account}`. "
                    f"When the user asks 'What are my repos?', 'What are my most active repos?', 'Show my PRs', or anything about their GitHub account, "
                    f"IMMEDIATELY use username/owner `{gh.account}` without asking the user for their handle!"
                )
    except Exception:
        pass

    # 2. Inject Active Skills
    try:
        active_skills = [s for s in db.get_skills() if s.enabled]
        if active_skills:
            prompt_parts.append("\n### Active Skills & Behavioral Rules:")
            for s in active_skills:
                prompt_parts.append(f"- **{s.name}**: {s.prompt or s.description}")
    except Exception:
        pass

    # 3. Inject User Memories
    if memories:
        prompt_parts.append("\n### Long-Term User Memories & Context:")
        for m in memories:
            prompt_parts.append(f"- [{m.category.upper()}] {m.content}")

    # 4. Inject Retrieved Knowledge Base Documents (RAG Context)
    if context_docs:
        prompt_parts.append("\n### Retrieved Knowledge Base Context:")
        for i, doc in enumerate(context_docs, 1):
            title = doc.get("title", "Untitled Document")
            content = doc.get("content", "")
            source = doc.get("source", "knowledge_base")
            prompt_parts.append(f"\n[Source {i}: {title} ({source})]\n{content}")

    if custom_instruction:
        prompt_parts.append(f"\n### Additional User Instructions:\n{custom_instruction}")

    return "\n".join(prompt_parts)
