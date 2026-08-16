"""Integration test suite verifying that all skills and connectors are fully functional and executable."""
import os
import io
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.services.document_service import get_document_service

client = TestClient(app)


def test_word_document_creation_and_download():
    # 1. Create Word Doc via service
    svc = get_document_service()
    res = svc.create_word_document(
        title="PKOS Specification",
        content="# Architecture\n- Core: FastAPI & Nemotron 550B\n- RAG: pgvector\n- Tools: Word, PDF, Excel"
    )
    assert res["status"] == "success"
    filename = res["filename"]

    # 2. Download from API
    down_res = client.get(f"/api/files/download/{filename}")
    assert down_res.status_code == 200
    assert len(down_res.content) > 1000


def test_pdf_document_creation_and_download():
    svc = get_document_service()
    res = svc.create_pdf(
        title="PKOS Executive Brief",
        content="# Summary\nHigh-performance second brain with native MCP execution."
    )
    assert res["status"] == "success"
    filename = res["filename"]

    down_res = client.get(f"/api/files/download/{filename}")
    assert down_res.status_code == 200
    assert down_res.content.startswith(b"%PDF")


def test_powerpoint_presentation_creation_and_download():
    svc = get_document_service()
    res = svc.create_presentation(
        title="PKOS Pitch",
        subtitle="Autonomous AI OS",
        slides=[
            {"title": "Vision", "points": ["Full data ownership", "Native tool execution"]}
        ]
    )
    assert res["status"] == "success"
    filename = res["filename"]

    down_res = client.get(f"/api/files/download/{filename}")
    assert down_res.status_code == 200
    assert len(down_res.content) > 1000


def test_excel_spreadsheet_creation_and_download():
    svc = get_document_service()
    res = svc.create_spreadsheet(
        sheet_name="Repositories",
        headers=["Name", "Status", "Pushed At"],
        rows=[["pkos", "Active", "2026-08-16"]]
    )
    assert res["status"] == "success"
    filename = res["filename"]

    down_res = client.get(f"/api/files/download/{filename}")
    assert down_res.status_code == 200
    assert len(down_res.content) > 1000


def test_multipart_file_upload_and_ingestion():
    # Simulate a file upload of a markdown / text document
    file_content = b"# Personal Knowledge Note\nUser prefers dark mode UI and concise responses."
    file_obj = io.BytesIO(file_content)

    res = client.post(
        "/api/knowledge/upload",
        files={"file": ("user_preferences.md", file_obj, "text/markdown")}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert data["filename"] == "user_preferences.md"
    assert data["chunks_indexed"] >= 1


def test_direct_github_repositories_query():
    from backend.tools.connector_tools import github_get_user_repositories
    res = github_get_user_repositories.invoke({"username": "Wayn-Git", "limit": 5})
    assert "Wayn-Git" in res or "pkos" in res or "MLExplroationRepo" in res
