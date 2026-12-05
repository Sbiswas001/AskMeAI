import re

from pydantic import BaseModel, ValidationError

_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*\n?(.*?)\n?```$", re.DOTALL | re.IGNORECASE)


def extract_json_payload(raw_text: str | None) -> str:
    """Normalize an LLM JSON response by stripping whitespace and markdown code fences."""
    if raw_text is None or not raw_text.strip():
        raise ValueError("Model returned an empty response when JSON was expected.")

    cleaned = raw_text.strip()
    match = _CODE_FENCE_RE.match(cleaned)
    if match:
        cleaned = match.group(1).strip()

    if not cleaned:
        raise ValueError("Model returned empty JSON content.")
    return cleaned


def validate_llm_json[T: BaseModel](raw_text: str | None, model_cls: type[T]) -> T:
    """Parse and validate an LLM JSON payload against a Pydantic model."""
    payload = extract_json_payload(raw_text)
    try:
        return model_cls.model_validate_json(payload)
    except ValidationError as exc:
        raise ValueError(f"LLM output failed {model_cls.__name__} schema validation: {exc}") from exc
