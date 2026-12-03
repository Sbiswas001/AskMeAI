from app.schemas.resume_schema import resume_full_schema
from groq.types.chat import (
    ChatCompletionUserMessageParam,
    ChatCompletionSystemMessageParam
)
from groq.types.chat.completion_create_params import ResponseFormatResponseFormatJsonObject
from app.services.resume_parse import extract_resume
from app.core.client import client, model

def create_resume_json(resume):
    resume_text = extract_resume(resume)

    response_format: ResponseFormatResponseFormatJsonObject = {
        "type": "json_object"
    }

    sys_prompt = f"""
    You are an expert resume extractor. Read the whole {resume_full_schema} schema and check the given resume. Convert the whole resume into proper json format using the {resume_full_schema} schema and give the json. Don't invent any thing. Give the items correctly.
    """

    user_prompt = f"""
    {resume_text} here is the full resume parsed using functions. Convert it to json format.
    """

    sys_msg: ChatCompletionSystemMessageParam = {
        "role":"system",
        "content": sys_prompt
    }

    user_msg: ChatCompletionUserMessageParam = {
        "role": "user",
        "content": user_prompt
    }

    messages = [sys_msg, user_msg]

    response = client.chat.completions.create(model=model, messages=messages, response_format=response_format, temperature=0)

    answer = response.choices[0].message.content

    return answer