"""Minimal FastAPI application."""
import os
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api import router
from backend.db import init_db

app = FastAPI(title="PKOS Pure MCP Hub")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")

@app.on_event("startup")
def on_startup():
    try:
        init_db()
        print("Database initialized.")
    except Exception as e:
        print(f"Warning: DB init failed (is Postgres running?): {e}")

@app.get("/health")
def health():
    return {"status": "ok"}
