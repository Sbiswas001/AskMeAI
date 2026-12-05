from functools import lru_cache
import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parents[2]


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_origins(value: str | None) -> list[str]:
    if not value or not value.strip():
        return ["*"]
    return [origin.strip() for origin in value.split(",") if origin.strip()]


class Settings(BaseModel):
    """Application settings loaded from environment variables."""

    groq_api_key: str | None = None
    groq_model: str = "qwen/qwen3.8-27b"
    candidate_name: str = "Arkapravo Roy"
    resume_path: Path = Field(default_factory=lambda: BASE_DIR / "data" / "Arkapravo_Roy_AI_GenAI_Resume.pdf")
    knowledge_dir: Path = Field(default_factory=lambda: BASE_DIR / "data" / "knowledge")
    cache_dir: Path = Field(default_factory=lambda: BASE_DIR / ".cache")
    max_history_messages: int = Field(default=20, ge=2)
    session_ttl_seconds: int = Field(default=3600, ge=60)
    max_sessions: int = Field(default=200, ge=1)
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])
    redact_contact_info: bool = True
    rate_limit_per_minute: int = Field(default=30, ge=1)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load and cache application settings from `.env` and process environment."""
    load_dotenv(BASE_DIR / ".env")
    load_dotenv()

    api_key = os.getenv("GROQ_API_KEY") or os.getenv("groq_api_key")
    resume_env = os.getenv("RESUME_PATH")
    knowledge_env = os.getenv("KNOWLEDGE_DIR")
    cache_env = os.getenv("CACHE_DIR")

    return Settings(
        groq_api_key=api_key.strip() if api_key else None,
        groq_model=os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b"),
        candidate_name=os.getenv("CANDIDATE_NAME", "Arkapravo Roy"),
        resume_path=Path(resume_env)
        if resume_env
        else BASE_DIR / "data" / "Arkapravo_Roy_AI_GenAI_Resume.pdf",
        knowledge_dir=Path(knowledge_env) if knowledge_env else BASE_DIR / "data" / "knowledge",
        cache_dir=Path(cache_env) if cache_env else BASE_DIR / ".cache",
        max_history_messages=int(os.getenv("MAX_HISTORY_MESSAGES", "20")),
        session_ttl_seconds=int(os.getenv("SESSION_TTL_SECONDS", "3600")),
        max_sessions=int(os.getenv("MAX_SESSIONS", "200")),
        cors_origins=_parse_origins(os.getenv("CORS_ORIGINS")),
        redact_contact_info=_parse_bool(os.getenv("REDACT_CONTACT_INFO"), True),
        rate_limit_per_minute=int(os.getenv("RATE_LIMIT_PER_MINUTE", "30")),
    )
