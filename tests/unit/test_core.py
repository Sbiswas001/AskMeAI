from datetime import date
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core import chat_handler, intent_search
from app.core.client import ConfigurationError, get_client
from app.core.config import get_settings
from app.core.llm_utils import extract_json_payload, validate_llm_json
from app.schemas.job_schema import JobDescription, JobMatchEvaluation
from app.schemas.resume_schema import Resume
from app.services import knowledge_service, resume_format, resume_parse
from app.services.session_store import SessionStore
from tests.conftest import build_minimal_pdf_bytes


def test_config_and_lazy_client_do_not_crash_on_missing_key(monkeypatch: pytest.MonkeyPatch):
    # `get_settings()` succeeds even without an API key; `get_client()` fails lazily when called.
    settings = get_settings()
    assert settings.groq_api_key is None
    with pytest.raises(ConfigurationError):
        get_client()

    monkeypatch.setenv("groq_api_key", "YOUR_GROQ_API_KEY")
    get_settings.cache_clear()
    with pytest.raises(ConfigurationError):
        get_client()

    monkeypatch.setenv("groq_api_key", "legacy-secret")
    get_settings.cache_clear()
    assert get_settings().groq_api_key == "legacy-secret"


def test_llm_utils_strips_fences_and_validates_schema():
    fenced = '```json\n{"role": "ML Engineer", "required_skills": ["Python"]}\n```'
    assert extract_json_payload(fenced) == '{"role": "ML Engineer", "required_skills": ["Python"]}'

    parsed = validate_llm_json(fenced, JobDescription)
    assert parsed.role == "ML Engineer"
    assert parsed.required_skills == ["Python"]

    with pytest.raises(ValueError):
        validate_llm_json("", JobDescription)

    with pytest.raises(ValueError):
        validate_llm_json('{"required_skills": "not-a-list"}', JobDescription)


def test_extract_resume_supports_pdf_docx_and_rejects_invalid(tmp_path: Path):
    pdf_path = tmp_path / "resume.pdf"
    pdf_path.write_bytes(build_minimal_pdf_bytes("Arkapravo Roy Python FastAPI"))
    pdf_text = resume_parse.extract_resume(pdf_path)
    assert "Arkapravo Roy" in pdf_text

    docx_path = tmp_path / "empty.txt"
    docx_path.write_text("hello", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported resume format"):
        resume_parse.extract_resume(docx_path)

    with pytest.raises(FileNotFoundError):
        resume_parse.extract_resume(tmp_path / "missing.pdf")


def test_create_resume_json_retries_after_invalid_json(monkeypatch: pytest.MonkeyPatch, configured_env: Path):
    del configured_env
    attempts = {"count": 0}
    valid_payload = json.dumps({"name": "Arkapravo Roy", "skills": ["Python"]})

    def create_with_retry(**kwargs):
        del kwargs
        attempts["count"] += 1
        content = "not-json" if attempts["count"] == 1 else valid_payload
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    fake = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create_with_retry)))
    monkeypatch.setattr("app.services.resume_format.get_client", lambda: fake)

    result_json = resume_format.create_resume_json("Arkapravo Roy skills: Python")
    assert attempts["count"] == 2
    assert Resume.model_validate_json(result_json).name == "Arkapravo Roy"


def test_knowledge_service_uses_disk_cache_and_supplementary_notes(
    configured_env: Path,
    fake_groq,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
):
    del configured_env
    knowledge_dir = tmp_path / "knowledge"
    knowledge_dir.mkdir(parents=True, exist_ok=True)
    (knowledge_dir / "projects.md").write_text("Built AskMeAI with Groq.", encoding="utf-8")
    monkeypatch.setenv("KNOWLEDGE_DIR", str(knowledge_dir))
    get_settings.cache_clear()

    bundle_first = knowledge_service.get_knowledge_bundle()
    assert bundle_first.structured_resume.name == "Arkapravo Roy"
    assert "Built AskMeAI with Groq." in bundle_first.supplementary_knowledge
    calls_after_first = fake_groq.calls

    # Clear only in-memory cache; disk cache should prevent an extra LLM call.
    knowledge_service.clear_knowledge_cache()
    bundle_second = knowledge_service.get_knowledge_bundle()
    assert bundle_second.structured_resume.name == "Arkapravo Roy"
    assert fake_groq.calls == calls_after_first


def test_intent_classification_and_legacy_helper(fake_groq):
    assert intent_search.classify_intent("Tell me about his Python projects") == "chat"
    assert intent_search.classify_intent("Can I share a JD to evaluate him?") == "job_match_request"
    assert (
        intent_search.classify_intent("Role: Backend Engineer. Requirements: Python, FastAPI, SQL.")
        == "job_description_provided"
    )
    assert intent_search.check_intent("Evaluate him for a role") == "yes"
    assert intent_search.check_intent("Hello") == "no"

    fake_groq.intent_override = "unexpected"
    assert intent_search.classify_intent("Hello") == "chat"


def test_chat_handler_history_trimming_streaming_and_job_match(
    configured_env: Path,
    fake_groq,
    monkeypatch: pytest.MonkeyPatch,
):
    del configured_env
    monkeypatch.setenv("MAX_HISTORY_MESSAGES", "4")
    get_settings.cache_clear()

    history = chat_handler.create_conversation_history()
    assert history[0]["role"] == "system"

    for i in range(4):
        reply = chat_handler.handle_chat(f"Question {i}", history)
        assert reply == fake_groq.chat_reply

    # System prompt pinned + at most 4 recent non-system messages.
    assert history[0]["role"] == "system"
    assert len(history) == 5

    chunks = list(chat_handler.stream_chat("Stream question", history))
    assert "".join(chunks) == "Arkapravo works with Python and FastAPI."
    assert history[-1] == {"role": "assistant", "content": "Arkapravo works with Python and FastAPI."}

    parsed_jd, evaluation = chat_handler.handle_job_match_structured("Requirements: Python, FastAPI")
    assert parsed_jd.role == "Backend AI Engineer"
    assert isinstance(evaluation, JobMatchEvaluation)
    assert evaluation.match_score == 82
    assert "CANDIDATE FULL RESUME DETAILS:" in fake_groq.last_system_prompt
    assert "Python, FastAPI, SQL, Groq" in fake_groq.last_system_prompt

    bundle = knowledge_service.get_knowledge_bundle()
    prompt_text = chat_handler.build_system_prompt(bundle, "Sayan Biswas", current_date=date(2026, 12, 5))
    assert "CURRENT DATE: December 05, 2026" in prompt_text


def test_session_store_ttl_and_lru_eviction():
    store = SessionStore(max_sessions=2, ttl_seconds=60)
    store.get_or_create("s1", lambda: [{"role": "system", "content": "sys"}])
    store.get_or_create("s2", lambda: [{"role": "system", "content": "sys"}])
    # Touch s1 so s2 becomes least recently used.
    assert store.get("s1") is not None
    store.get_or_create("s3", lambda: [{"role": "system", "content": "sys"}])

    assert store.get("s2") is None
    assert store.get("s1") is not None
    assert store.get("s3") is not None
    assert store.delete("s1") is True
    assert store.delete("s1") is False
