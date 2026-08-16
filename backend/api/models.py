"""Supported LLM models endpoint."""
from fastapi import APIRouter
from backend.config import get_settings

router = APIRouter()


@router.get("/models")
def list_models():
    """List available LLM models with primary Nemotron 550B."""
    settings = get_settings()
    return [
        {
            "id": "nvidia/nemotron-3-ultra-550b-a55b",
            "name": "Nemotron 550B (NVIDIA)",
            "provider": "NVIDIA NIM",
            "is_default": True,
            "description": "State-of-the-art 550B reasoning and tool-calling model"
        },
        {
            "id": "Sonnet 5 Max",
            "name": "Sonnet 5 Max",
            "provider": "Anthropic / Routed",
            "is_default": False,
            "description": "High performance general knowledge and coding"
        },
        {
            "id": "Gemini 3.1 Pro",
            "name": "Gemini 3.1 Pro",
            "provider": "Google",
            "is_default": False,
            "description": "Multimodal reasoning with massive context"
        },
        {
            "id": "meta/llama-3.1-70b-instruct",
            "name": "Llama 3.1 70B (NVIDIA NIM)",
            "provider": "NVIDIA NIM",
            "is_default": False,
            "description": "Fast, high precision open weights model"
        }
    ]
