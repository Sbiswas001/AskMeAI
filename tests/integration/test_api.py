import json
from pathlib import Path

from fastapi.testclient import TestClient
import groq
import httpx
import pytest

from app.core.config import get_settings
from app.main import create_app


def test_health_degraded_when_resume_missing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("RESUME_PATH", str(tmp_path / "does_not_exist.pdf"))
    get_settings.cache_clear()

    with TestClient(create_app()) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "degraded"
        assert body["resume_loaded"] is False


def test_health_and_profile_endpoints(configured_env: Path, fake_groq, monkeypatch: pytest.MonkeyPatch):
    del configured_env, fake_groq
    with TestClient(create_app()) as client:
        health_resp = client.get("/health")
        assert health_resp.status_code == 200
        assert health_resp.json()["status"] == "ok"
        assert health_resp.json()["resume_loaded"] is True

        profile_resp = client.get("/profile")
        assert profile_resp.status_code == 200
        profile = profile_resp.json()
        assert profile["name"] == "Arkapravo Roy"
        assert profile["email"] is None
        assert profile["phone"] is None

    monkeypatch.setenv("REDACT_CONTACT_INFO", "false")
    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        unredacted = client.get("/profile").json()
        assert unredacted["email"] == "arkapravo@example.com"


def test_chat_session_lifecycle_and_jd_followup(configured_env: Path, fake_groq):
    del configured_env
    with TestClient(create_app()) as client:
        # 1. Empty message rejected by Pydantic validation.
        assert client.post("/chat", json={"message": ""}).status_code == 422

        # 2. Normal chat creates a session.
        chat_resp = client.post("/chat", json={"message": "Tell me about Arkapravo."})
        assert chat_resp.status_code == 200
        data = chat_resp.json()
        session_id = data["session_id"]
        assert data["intent"] == "chat"
        assert data["message"] == fake_groq.chat_reply

        # 3. Follow-up asking to evaluate a JD puts session into awaiting_jd state.
        ask_jd = client.post(
            "/chat",
            json={"session_id": session_id, "message": "Can I share a JD to evaluate him?"},
        )
        assert ask_jd.status_code == 200
        assert ask_jd.json()["intent"] == "job_match_request"

        # 4. Pasting a role description (even without explicit "requirements:" keyword) evaluates it.
        fake_groq.intent_override = "chat"
        jd_turn = client.post(
            "/chat",
            json={
                "session_id": session_id,
                "message": (
                    "We are hiring a junior backend engineer with Python FastAPI SQL "
                    "experience and a computer science degree for API development."
                ),
            },
        )
        fake_groq.intent_override = None
        assert jd_turn.status_code == 200
        jd_body = jd_turn.json()
        assert jd_body["intent"] == "job_description_provided"
        assert jd_body["match_evaluation"]["match_score"] == 82

        # 5. Session transcript retrieval & deletion.
        hist_resp = client.get(f"/sessions/{session_id}")
        assert hist_resp.status_code == 200
        assert len(hist_resp.json()["messages"]) == 6

        del_resp = client.delete(f"/sessions/{session_id}")
        assert del_resp.status_code == 200
        assert del_resp.json()["deleted"] is True
        assert client.get(f"/sessions/{session_id}").status_code == 404


def test_streaming_chat_and_match_endpoints(configured_env: Path, fake_groq):
    del configured_env, fake_groq
    with TestClient(create_app()) as client:
        with client.stream("POST", "/chat/stream", json={"message": "What skills does he have?"}) as resp:
            assert resp.status_code == 200
            raw = "".join(resp.iter_text())

        events = []
        for block in raw.strip().split("\n\n"):
            lines = block.splitlines()
            ev_name = lines[0].removeprefix("event: ").strip()
            ev_data = json.loads(lines[1].removeprefix("data: ").strip())
            events.append((ev_name, ev_data))

        assert events[0][0] == "session"
        session_id = events[0][1]["session_id"]
        tokens = "".join(data["content"] for name, data in events if name == "token")
        assert tokens == "Arkapravo works with Python and FastAPI."
        assert events[-1] == ("done", {"session_id": session_id})

        hist = client.get(f"/sessions/{session_id}").json()
        assert hist["messages"][-1]["content"] == "Arkapravo works with Python and FastAPI."

        match_resp = client.post(
            "/match",
            json={"job_description": "Seeking Backend AI Engineer with Python, FastAPI, Docker, SQL."},
        )
        assert match_resp.status_code == 200
        assert match_resp.json()["evaluation"]["match_score"] == 82


def test_rate_limit_and_upstream_error_mapping(
    configured_env: Path,
    fake_groq,
    monkeypatch: pytest.MonkeyPatch,
):
    del configured_env
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "2")
    get_settings.cache_clear()

    with TestClient(create_app()) as client:
        assert client.post("/chat", json={"message": "First"}).status_code == 200
        assert client.post("/chat", json={"message": "Second"}).status_code == 200
        assert client.post("/chat", json={"message": "Third"}).status_code == 429

    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "30")
    get_settings.cache_clear()

    def raise_rate_limit(*args, **kwargs):
        del args, kwargs
        req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
        resp = httpx.Response(429, request=req)
        raise groq.RateLimitError("rate limited", response=resp, body=None)

    monkeypatch.setattr("app.routes.chats.classify_intent", raise_rate_limit)
    with TestClient(create_app()) as client:
        err_resp = client.post("/chat", json={"message": "Hello"})
        assert err_resp.status_code == 429


def test_web_ui_and_static_assets_served(configured_env: Path, fake_groq):
    del configured_env, fake_groq
    with TestClient(create_app()) as client:
        index_resp = client.get("/")
        assert index_resp.status_code == 200
        assert "AskMeAI" in index_resp.text
        assert client.get("/static/styles.css").status_code == 200
        assert client.get("/static/app.js").status_code == 200
        assert client.get("/api/status").json()["message"] == "Hi! This is AskMeAPI! It is Running!"
