from groq.types.chat import (
    ChatCompletionMessageParam,
    ChatCompletionSystemMessageParam,
    ChatCompletionUserMessageParam,
)
from groq.types.chat.completion_create_params import ResponseFormatResponseFormatJsonObject

from app.core.client import get_client, get_model
from app.core.llm_utils import validate_llm_json
from app.schemas.resume_schema import Resume, resume_full_schema


def parse_resume_structured(resume_text: str) -> Resume:
    """Extract structured resume fields from raw resume text and validate against `Resume`."""
    if not resume_text or not resume_text.strip():
        raise ValueError("Cannot format an empty resume.")

    response_format: ResponseFormatResponseFormatJsonObject = {"type": "json_object"}
    sys_prompt = (
        "You are an expert resume extractor.\n"
        f"Convert the provided resume text into valid JSON matching this schema:\n{resume_full_schema}\n\n"
        "RULES:\n"
        "1. Use ONLY information explicitly present in the resume.\n"
        "2. Never invent skills, companies, dates, or projects.\n"
        "3. Use null or empty lists when optional fields are absent."
    )
    sys_msg: ChatCompletionSystemMessageParam = {"role": "system", "content": sys_prompt}
    user_msg: ChatCompletionUserMessageParam = {
        "role": "user",
        "content": f"Extract the resume below into JSON:\n\n{resume_text}",
    }
    messages: list[ChatCompletionMessageParam] = [sys_msg, user_msg]

    client = get_client()
    model = get_model()
    last_error: Exception | None = None

    for _attempt in range(2):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            response_format=response_format,
            temperature=0,
        )
        answer = response.choices[0].message.content
        try:
            return validate_llm_json(answer, Resume)
        except ValueError as exc:
            last_error = exc
            messages.append({"role": "assistant", "content": answer or ""})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"Your JSON failed schema validation ({exc}). "
                        "Return corrected valid JSON matching the schema only."
                    ),
                }
            )

    raise ValueError(f"Failed to parse structured resume after retry: {last_error}")


def create_resume_json(resume_text: str) -> str:
    """Convert extracted resume text into a validated JSON string."""
    structured = parse_resume_structured(resume_text)
    return structured.model_dump_json(indent=2)
