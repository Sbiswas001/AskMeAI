import logging

from groq.types.chat import (
    ChatCompletionMessageParam,
    ChatCompletionSystemMessageParam,
    ChatCompletionUserMessageParam,
)
from groq.types.chat.completion_create_params import ResponseFormatResponseFormatJsonObject

from app.core.client import get_client, get_model
from app.core.llm_utils import validate_llm_json
from app.schemas.chat_schema import IntentResult, IntentType

logger = logging.getLogger(__name__)

_INTENT_SYSTEM_PROMPT = """
You are an intent classifier for AskMeAI, an interactive candidate portfolio assistant.

Classify the user's message into ONE of three intents and return JSON: {"intent": "<value>"}

Values:
1. "job_description_provided" — The message contains a job description, role requirements, required skills list, or qualifications to evaluate the candidate against.
2. "job_match_request" — The user asks to match, compare, or evaluate the candidate against a job description, WITHOUT pasting the job description yet (e.g., "Can I share a JD?", "Evaluate him for a role").
3. "chat" — Any other question about the candidate's background, skills, projects, education, experience, greeting, or follow-up discussion.

Return ONLY valid JSON matching {"intent": "..."}.
""".strip()


def classify_intent(user_prompt: str) -> IntentType:
    """Classify a user message into `chat`, `job_match_request`, or `job_description_provided`."""
    if not user_prompt or not user_prompt.strip():
        return "chat"

    sys_msg: ChatCompletionSystemMessageParam = {
        "role": "system",
        "content": _INTENT_SYSTEM_PROMPT,
    }
    user_msg: ChatCompletionUserMessageParam = {
        "role": "user",
        "content": user_prompt,
    }
    messages: list[ChatCompletionMessageParam] = [sys_msg, user_msg]
    response_format: ResponseFormatResponseFormatJsonObject = {"type": "json_object"}

    response = get_client().chat.completions.create(
        model=get_model(),
        messages=messages,
        max_tokens=80,
        temperature=0,
        response_format=response_format,
    )
    answer = response.choices[0].message.content

    try:
        return validate_llm_json(answer, IntentResult).intent
    except ValueError as exc:
        logger.warning("Intent JSON validation fallback triggered (%s): %r", exc, answer)
        normalized = (answer or "").strip().lower()
        if normalized == "yes":
            return "job_match_request"
        return "chat"


def check_intent(user_prompt: str) -> str:
    """Legacy `"yes"`/`"no"` intent helper kept for compatibility."""
    intent = classify_intent(user_prompt)
    return "no" if intent == "chat" else "yes"
