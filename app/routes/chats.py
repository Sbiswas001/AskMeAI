from collections.abc import Iterator
import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
import groq

from app.core.chat_handler import (
    create_conversation_history,
    format_job_match_summary,
    handle_chat,
    handle_job_match_structured,
    stream_chat,
    trim_conversation_history,
)
from app.core.client import ConfigurationError
from app.core.config import get_settings
from app.core.intent_search import classify_intent
from app.core.rate_limit import enforce_rate_limit
from app.schemas.chat_schema import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    IntentType,
    JobMatchRequest,
    JobMatchResponse,
    ProfileResponse,
    SessionHistoryResponse,
    SessionMessage,
)
from app.services.knowledge_service import get_knowledge_bundle
from app.services.session_store import SessionRecord, SessionStore

logger = logging.getLogger(__name__)

router = APIRouter()


def _get_session_store(request: Request) -> SessionStore:
    store = getattr(request.app.state, "session_store", None)
    if store is None:
        settings = get_settings()
        store = SessionStore(
            max_sessions=settings.max_sessions,
            ttl_seconds=settings.session_ttl_seconds,
        )
        request.app.state.session_store = store
    return store


def _map_exception(exc: Exception) -> HTTPException:
    if isinstance(exc, HTTPException):
        return exc
    if isinstance(exc, (ConfigurationError, FileNotFoundError)):
        return HTTPException(status_code=503, detail=str(exc))
    if isinstance(exc, groq.RateLimitError):
        return HTTPException(status_code=429, detail="Upstream LLM rate limit reached. Please retry shortly.")
    if isinstance(exc, groq.APITimeoutError):
        return HTTPException(status_code=504, detail="Upstream LLM request timed out.")
    if isinstance(exc, (groq.APIConnectionError, groq.APIStatusError)):
        return HTTPException(status_code=502, detail="Upstream LLM service error.")
    if isinstance(exc, ValueError):
        return HTTPException(status_code=502, detail=str(exc))
    logger.exception("Unhandled error in chat route")
    return HTTPException(status_code=500, detail="Internal server error.")


def _sse_event(event: str, payload: dict[str, object]) -> str:
    return f"event: {event}\ndata: {json.dumps(payload)}\n\n"


def _looks_like_followup_jd(message: str) -> bool:
    return len(message.split()) >= 10


def _resolve_session_and_intent(
    request: ChatRequest,
    store: SessionStore,
) -> tuple[str, SessionRecord, IntentType]:
    session_id, session = store.get_or_create(request.session_id, create_conversation_history)
    intent = classify_intent(request.message)
    if session.awaiting_jd and intent == "chat" and _looks_like_followup_jd(request.message):
        intent = "job_description_provided"
    return session_id, session, intent


def _record_turn(session: SessionRecord, user_text: str, assistant_text: str) -> None:
    session.history.append({"role": "user", "content": user_text})
    session.history.append({"role": "assistant", "content": assistant_text})
    trim_conversation_history(session.history)


def _jd_prompt_reply() -> str:
    candidate_name = get_settings().candidate_name
    return (
        f"I'd be happy to evaluate how {candidate_name}'s profile fits a role. "
        "Please paste the job description here."
    )


@router.get("/api/status")
def api_status() -> dict[str, str]:
    return {"message": "Hi! This is AskMeAPI! It is Running!"}


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    try:
        get_knowledge_bundle()
        return HealthResponse(
            status="ok",
            resume_loaded=True,
            model=settings.groq_model,
        )
    except (FileNotFoundError, ConfigurationError, ValueError) as exc:
        return HealthResponse(
            status="degraded",
            resume_loaded=False,
            model=settings.groq_model,
            detail=str(exc),
        )


@router.get("/profile", response_model=ProfileResponse)
def get_profile() -> ProfileResponse:
    settings = get_settings()
    try:
        resume = get_knowledge_bundle().structured_resume
    except Exception as exc:
        raise _map_exception(exc) from exc

    return ProfileResponse(
        name=resume.name if resume.name != "Unknown" else settings.candidate_name,
        education=resume.education,
        total_duration=resume.total_duration,
        total_experience=resume.total_experience,
        skills=resume.skills,
        projects=resume.projects,
        certificates=resume.certificates,
        email=None if settings.redact_contact_info else resume.email,
        phone=None if settings.redact_contact_info else resume.phone,
    )


@router.post("/chat", response_model=ChatResponse, dependencies=[Depends(enforce_rate_limit)])
def chat(request: ChatRequest, http_request: Request) -> ChatResponse:
    store = _get_session_store(http_request)
    try:
        session_id, session, intent = _resolve_session_and_intent(request, store)

        if intent == "job_description_provided":
            session.awaiting_jd = False
            _, evaluation = handle_job_match_structured(request.message)
            summary = format_job_match_summary(evaluation)
            _record_turn(session, request.message, summary)
            return ChatResponse(
                session_id=session_id,
                message=summary,
                intent="job_description_provided",
                match_evaluation=evaluation,
            )

        if intent == "job_match_request":
            session.awaiting_jd = True
            prompt_reply = _jd_prompt_reply()
            _record_turn(session, request.message, prompt_reply)
            return ChatResponse(
                session_id=session_id,
                message=prompt_reply,
                intent="job_match_request",
            )

        session.awaiting_jd = False
        answer = handle_chat(request.message, session.history)
        return ChatResponse(
            session_id=session_id,
            message=answer,
            intent="chat",
        )
    except Exception as exc:
        raise _map_exception(exc) from exc


@router.post("/chat/stream", dependencies=[Depends(enforce_rate_limit)])
def chat_stream(request: ChatRequest, http_request: Request) -> StreamingResponse:
    store = _get_session_store(http_request)
    try:
        session_id, session, intent = _resolve_session_and_intent(request, store)
    except Exception as exc:
        raise _map_exception(exc) from exc

    def event_generator() -> Iterator[str]:
        yield _sse_event("session", {"session_id": session_id, "intent": intent})
        try:
            if intent == "job_description_provided":
                session.awaiting_jd = False
                _, evaluation = handle_job_match_structured(request.message)
                summary = format_job_match_summary(evaluation)
                _record_turn(session, request.message, summary)
                yield _sse_event("match", evaluation.model_dump())
                yield _sse_event("token", {"content": summary})
            elif intent == "job_match_request":
                session.awaiting_jd = True
                prompt_reply = _jd_prompt_reply()
                _record_turn(session, request.message, prompt_reply)
                yield _sse_event("token", {"content": prompt_reply})
            else:
                session.awaiting_jd = False
                for delta in stream_chat(request.message, session.history):
                    yield _sse_event("token", {"content": delta})

            yield _sse_event("done", {"session_id": session_id})
        except Exception as exc:
            http_exc = _map_exception(exc)
            yield _sse_event("error", {"detail": http_exc.detail, "status_code": http_exc.status_code})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/match", response_model=JobMatchResponse, dependencies=[Depends(enforce_rate_limit)])
def match_job(request: JobMatchRequest) -> JobMatchResponse:
    try:
        parsed_jd, evaluation = handle_job_match_structured(request.job_description)
        return JobMatchResponse(job_description=parsed_jd, evaluation=evaluation)
    except Exception as exc:
        raise _map_exception(exc) from exc


@router.get("/sessions/{session_id}", response_model=SessionHistoryResponse)
def get_session_history(session_id: str, http_request: Request) -> SessionHistoryResponse:
    store = _get_session_store(http_request)
    session = store.get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")

    messages: list[SessionMessage] = []
    for msg in session.history:
        role = msg.get("role")
        if role == "user" or role == "assistant":
            messages.append(SessionMessage(role=role, content=str(msg.get("content") or "")))
    return SessionHistoryResponse(session_id=session_id, messages=messages)


@router.delete("/sessions/{session_id}")
def delete_session(session_id: str, http_request: Request) -> dict[str, object]:
    store = _get_session_store(http_request)
    if not store.delete(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    return {"deleted": True, "session_id": session_id}
