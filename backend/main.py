"""FastAPI application entrypoint for PKOS (Personal Knowledge OS)."""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import get_settings
from backend.db import init_db, get_db
from backend.api import router as api_router
from backend.mcp import get_mcp_manager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("pkos.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    logger.info("Starting PKOS (Personal Knowledge OS) Backend...")
    settings = get_settings()
    
    # 1. Initialize Database
    try:
        init_db()
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.error(f"Database initialization error: {e}")

    # 2. Pre-warm MCP tool discovery in background
    try:
        mcp = get_mcp_manager()
        tools = await mcp.get_all_tools()
        logger.info(f"Loaded {len(tools)} MCP tools across active servers.")
    except Exception as e:
        logger.warning(f"MCP tools pre-warming notice: {e}")

    logger.info(f"PKOS ready. Primary LLM: {settings.llm_model}")
    yield
    logger.info("Shutting down PKOS...")


app = FastAPI(
    title="PKOS — Personal Knowledge OS",
    description="Single-user, self-hosted second brain with pgvector RAG, MCP extensibility, and NVIDIA Nemotron 550B.",
    version="0.1.0",
    lifespan=lifespan
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Router
app.include_router(api_router, prefix="/api")


@app.get("/health")
def health_check():
    """Health check endpoint."""
    settings = get_settings()
    db = get_db()
    return {
        "status": "ok",
        "system": "PKOS",
        "llm_model": settings.llm_model,
        "db_engine": db.engine
    }
