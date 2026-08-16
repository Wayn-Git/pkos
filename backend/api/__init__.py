"""API router uniting all PKOS sub-routers."""
from fastapi import APIRouter

from backend.api.chat import router as chat_router
from backend.api.connectors import router as connectors_router
from backend.api.mcp import router as mcp_router
from backend.api.skills import router as skills_router
from backend.api.knowledge import router as knowledge_router
from backend.api.memory import router as memory_router
from backend.api.models import router as models_router
from backend.api.auth import router as auth_router
from backend.api.files import router as files_router

router = APIRouter()

router.include_router(chat_router, tags=["Chat"])
router.include_router(connectors_router, tags=["Connectors"])
router.include_router(mcp_router, tags=["MCP"])
router.include_router(skills_router, tags=["Skills"])
router.include_router(knowledge_router, tags=["Knowledge"])
router.include_router(memory_router, tags=["Memory"])
router.include_router(models_router, tags=["Models"])
router.include_router(auth_router, tags=["Auth"])
router.include_router(files_router, tags=["Files"])
