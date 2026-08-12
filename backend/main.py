from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api.chat import router as chat_router
from backend.api.sources import router as sources_router
from backend.api.search import router as search_router
from backend.api.personas import router as personas_router
from backend.api.memory import router as memory_router

app = FastAPI(title="PKOS API")

# Allow requests from Vite dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router, prefix="/api")
app.include_router(sources_router, prefix="/api")
app.include_router(search_router, prefix="/api")
app.include_router(personas_router, prefix="/api")
app.include_router(memory_router, prefix="/api")

@app.get("/health")
def health_check():
    return {"status": "ok"}
