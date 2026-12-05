from dataclasses import dataclass
import json
from pathlib import Path
from types import SimpleNamespace

from docx import Document
import pytest

from app.core.client import get_client
from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.services.knowledge_service import clear_knowledge_cache


def build_minimal_pdf_bytes(text: str) -> bytes:
    """Construct a valid single-page PDF containing `text` without extra dependencies."""
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("latin-1")
            + stream
            + b"\nendstream\nendobj\n"
        ),
    ]

    header = b"%PDF-1.4\n"
    body = bytearray(header)
    offsets = [0]
    for obj in objects:
        offsets.append(len(body))
        body.extend(obj)

    xref_pos = len(body)
    body.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    body.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        body.extend(f"{offset:010d} 00000 n \n".encode("latin-1"))

    body.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "latin-1"
        )
    )
    return bytes(body)


def write_sample_docx(path: Path) -> Path:
    doc = Document()
    doc.add_paragraph("Arkapravo Roy")
    doc.add_paragraph("B.Tech Computer Science and Engineering, GCECT")
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Skills"
    table.rows[0].cells[1].text = "Python, FastAPI, SQL, Groq"
    doc.save(str(path))
    return path


@dataclass
class FakeGroqRouter:
    """Deterministic fake Groq completions client for unit and API tests."""

    chat_reply: str = "Arkapravo Roy built AskMeAI using Python, FastAPI, and Groq."
    stream_tokens: tuple[str, ...] = ("Arkapravo ", "works with ", "Python and FastAPI.")
    resume_payload: dict | None = None
    jd_payload: dict | None = None
    eval_payload: dict | None = None
    intent_override: str | None = None
    calls: int = 0
    last_system_prompt: str = ""

    def __post_init__(self) -> None:
        if self.resume_payload is None:
            self.resume_payload = {
                "name": "Arkapravo Roy",
                "age": None,
                "phone": "+91-9999999999",
                "email": "arkapravo@example.com",
                "education": "B.Tech CSE, GCECT",
                "total_experience": [
                    {
                        "company": "Acme AI",
                        "role": "AI Intern",
                        "skills": ["Python", "SQL"],
                        "duration": 0.5,
                    }
                ],
                "total_duration": 0.5,
                "skills": ["Python", "FastAPI", "SQL", "Pydantic"],
                "projects": ["AskMeAI", "Data Warehouse Pipeline"],
                "certificates": ["Applied AI"],
            }
        if self.jd_payload is None:
            self.jd_payload = {
                "role": "Backend AI Engineer",
                "minimum_experience": 0.0,
                "required_skills": ["Python", "FastAPI", "Docker"],
                "preferred_skills": ["SQL"],
                "minimum_education": "B.Tech",
            }
        if self.eval_payload is None:
            self.eval_payload = {
                "match_score": 82,
                "matching_skills": ["Python", "FastAPI", "SQL"],
                "missing_skills": ["Docker"],
                "relevant_experience": ["AI Intern at Acme AI", "AskMeAI project"],
                "educational_compatibility": "B.Tech CSE meets requirement.",
                "overall_suitability": "Strong match for entry-level AI backend roles.",
                "verdict": "Strong Match",
            }
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, *, messages, stream=False, **kwargs):
        del kwargs
        self.calls += 1
        system_text = str(messages[0].get("content", ""))
        self.last_system_prompt = system_text
        user_text = str(messages[-1].get("content", ""))

        if "expert resume extractor" in system_text:
            return self._msg_response(json.dumps(self.resume_payload))

        if "intent classifier" in system_text:
            if self.intent_override is not None:
                return self._msg_response(json.dumps({"intent": self.intent_override}))
            lower = user_text.lower()
            if "requirements:" in lower or "responsibilities:" in lower or "required skills" in lower:
                intent = "job_description_provided"
            elif "match" in lower or "evaluate" in lower or "share a jd" in lower:
                intent = "job_match_request"
            else:
                intent = "chat"
            return self._msg_response(json.dumps({"intent": intent}))

        if "Job Description Information Extractor" in system_text:
            return self._msg_response(json.dumps(self.jd_payload))

        if "professional resume evaluator" in system_text:
            return self._msg_response(json.dumps(self.eval_payload))

        if stream:
            return iter(
                [
                    SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=tok))])
                    for tok in self.stream_tokens
                ]
            )

        return self._msg_response(self.chat_reply)

    @staticmethod
    def _msg_response(content: str):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


@pytest.fixture(autouse=True)
def reset_caches_and_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Isolate environment variables and LRU caches between tests."""
    get_settings.cache_clear()
    get_client.cache_clear()
    clear_knowledge_cache()
    rate_limiter.reset()

    monkeypatch.setattr("app.core.config.load_dotenv", lambda *args, **kwargs: False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("groq_api_key", raising=False)
    monkeypatch.delenv("CANDIDATE_NAME", raising=False)
    monkeypatch.delenv("RESUME_PATH", raising=False)
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    monkeypatch.setenv("CACHE_DIR", str(tmp_path / ".cache"))
    monkeypatch.setenv("KNOWLEDGE_DIR", str(tmp_path / "knowledge"))

    yield

    get_settings.cache_clear()
    get_client.cache_clear()
    clear_knowledge_cache()
    rate_limiter.reset()


@pytest.fixture
def configured_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """Create a sample DOCX resume and configure test env vars."""
    resume_file = write_sample_docx(tmp_path / "sample_resume.docx")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("RESUME_PATH", str(resume_file))
    get_settings.cache_clear()
    get_client.cache_clear()
    clear_knowledge_cache()
    return resume_file


@pytest.fixture
def fake_groq(monkeypatch: pytest.MonkeyPatch) -> FakeGroqRouter:
    """Patch `get_client` across all modules to use `FakeGroqRouter`."""
    router = FakeGroqRouter()
    monkeypatch.setattr("app.core.client.get_client", lambda: router)
    monkeypatch.setattr("app.core.chat_handler.get_client", lambda: router)
    monkeypatch.setattr("app.core.intent_search.get_client", lambda: router)
    monkeypatch.setattr("app.services.resume_format.get_client", lambda: router)
    return router
