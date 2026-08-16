"""Comprehensive end-to-end integration test for PKOS Backend."""
import os
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["system"] == "PKOS"
    assert "nemotron" in data["llm_model"]


def test_models_list():
    res = client.get("/api/models")
    assert res.status_code == 200
    models = res.json()
    assert len(models) >= 3
    default_model = next((m for m in models if m.get("is_default")), None)
    assert default_model is not None
    assert "Nemotron 550B" in default_model["name"]


def test_skills_crud():
    # 1. List
    res = client.get("/api/skills")
    assert res.status_code == 200
    initial_count = len(res.json())
    assert initial_count >= 5

    # 2. Create
    res = client.post("/api/skills", json={
        "name": "concise-test-skill",
        "description": "Output ultra concise responses.",
        "prompt": "Limit responses to one sentence.",
        "author": "TestRunner",
        "enabled": True
    })
    assert res.status_code == 200
    skill_id = res.json()["id"]

    # 3. Toggle
    res = client.post(f"/api/skills/{skill_id}/toggle")
    assert res.status_code == 200
    assert res.json()["enabled"] is False

    # 4. Delete
    res = client.delete(f"/api/skills/{skill_id}")
    assert res.status_code == 200


def test_official_github_authentication_flows():
    # 1. Test In-App Token Authentication without .env
    token = os.getenv("GITHUB_TOKEN", "")
    if token:
        res = client.post("/api/auth/github/token", json={"token": token})
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "success"
        assert data["profile"]["login"] == "Wayn-Git"

    # 2. Test Auth Status
    status_res = client.get("/api/auth/status")
    assert status_res.status_code == 200
    auth_data = status_res.json()
    assert "github" in auth_data
    assert auth_data["github"]["connected"] is True

    # 3. Test Device Authorization Start Flow
    dev_res = client.post("/api/auth/github/device/start", json={})
    assert dev_res.status_code == 200
    dev_data = dev_res.json()
    assert "token_generator_url" in dev_data or "user_code" in dev_data


def test_knowledge_ingestion_and_search():
    # 1. Ingest
    res = client.post("/api/knowledge/ingest", json={
        "title": "NVIDIA Nemotron 550B Architecture",
        "content": "NVIDIA Nemotron 550B is an ultra-scale language model tailored for advanced agentic tool calling and reasoning.",
        "source": "unit_test"
    })
    assert res.status_code == 200
    assert res.json()["status"] == "success"

    # 2. Search
    res = client.post("/api/knowledge/search", json={
        "query": "What is Nemotron 550B used for?",
        "limit": 3
    })
    assert res.status_code == 200
    results = res.json()
    assert len(results) >= 1
    assert "Nemotron" in results[0]["title"] or "Nemotron" in results[0]["content"]


def test_knowledge_graph():
    res = client.get("/api/knowledge/graph")
    assert res.status_code == 200
    data = res.json()
    assert "nodes" in data
    assert "edges" in data
    assert len(data["nodes"]) >= 3


def test_memory_crud():
    # 1. Add
    res = client.post("/api/memory", json={
        "content": "User prefers concise python code with type annotations.",
        "category": "preferences",
        "importance": 2
    })
    assert res.status_code == 200
    mem_id = res.json()["id"]

    # 2. List
    res = client.get("/api/memory")
    assert res.status_code == 200
    assert any(m["id"] == mem_id for m in res.json())

    # 3. Delete
    res = client.delete(f"/api/memory/{mem_id}")
    assert res.status_code == 200


def test_chat_agent_nemotron_550b():
    res = client.post("/api/chat", json={
        "messages": [
            {"role": "user", "content": "What is PKOS and what LLM model are you using?"}
        ],
        "model": "nvidia/nemotron-3-ultra-550b-a55b"
    })
    assert res.status_code == 200
    data = res.json()
    assert "reply" in data
    assert "thinking" in data
    assert "actions" in data
    assert len(data["reply"]) > 5


def test_gmail_and_github_action_traces():
    # Test Gmail recent emails tool execution and trace
    res = client.post("/api/chat", json={
        "messages": [
            {"role": "user", "content": "Get me the recent 30 emails"}
        ],
        "model": "nvidia/nemotron-3-ultra-550b-a55b"
    })
    assert res.status_code == 200
    data = res.json()
    assert len(data["actions"]) >= 1
    assert any("gmail" in act["tool"] for act in data["actions"])
    assert "thinking" in data
    assert len(data["reply"]) > 10
