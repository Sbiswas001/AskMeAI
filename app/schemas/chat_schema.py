from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.job_schema import JobDescription, JobMatchEvaluation
from app.schemas.resume_schema import Experience

IntentType = Literal["chat", "job_match_request", "job_description_provided"]


class IntentResult(BaseModel):
    """Structured intent classification returned by the router model."""

    intent: IntentType


class ChatRequest(BaseModel):
    """Incoming conversational turn for AskMeAI."""

    session_id: str | None = None
    message: str = Field(min_length=1, max_length=12000)


class ChatResponse(BaseModel):
    """Response returned by the chat endpoint."""

    session_id: str
    message: str
    intent: IntentType = "chat"
    match_evaluation: JobMatchEvaluation | None = None


class JobMatchRequest(BaseModel):
    """Direct job description evaluation payload."""

    job_description: str = Field(min_length=10, max_length=20000)


class JobMatchResponse(BaseModel):
    """Structured job-matching result including parsed JD."""

    job_description: JobDescription
    evaluation: JobMatchEvaluation


class ProfileResponse(BaseModel):
    """Public candidate overview exposed to the portfolio UI."""

    name: str
    education: str
    total_duration: float
    total_experience: list[Experience] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certificates: list[str] = Field(default_factory=list)
    email: str | None = None
    phone: str | None = None


class SessionMessage(BaseModel):
    """Single non-system turn stored in a session."""

    role: Literal["user", "assistant"]
    content: str


class SessionHistoryResponse(BaseModel):
    """Serialized conversation transcript for a session."""

    session_id: str
    messages: list[SessionMessage] = Field(default_factory=list)


class HealthResponse(BaseModel):
    """Health/readiness status payload."""

    status: Literal["ok", "degraded"]
    resume_loaded: bool
    model: str
    detail: str | None = None
