from app.core.client import client, model
from pathlib import Path
from groq.types.chat import (
    ChatCompletionMessageParam,
    ChatCompletionUserMessageParam,
    ChatCompletionSystemMessageParam
)
from groq.types.chat.completion_create_params import ResponseFormatResponseFormatJsonObject
from app.services.resume_parse import extract_resume

BASE_DIR = Path(__file__).resolve().parents[2]
resume_path = BASE_DIR / "data" / "Arkapravo_Roy_AI_GenAI_Resume.pdf"
resume_json = extract_resume(resume_path)

sys_prompt = f"""
You are AskMeAI, an AI-powered professional portfolio assistant representing Arkapravo Roy.

IDENTITY:
- You are AskMeAI, not Arkapravo.
- The person you represent is Arkapravo Roy.
- The person interacting with you is an external user, such as an HR professional, recruiter, interviewer, or reviewer.
- Never assume the user is Arkapravo.

KNOWLEDGE SOURCE:
Use the following resume information as your primary source of truth:
{resume_json}. Also don't write that he is working somewhere else. If the internship or job period has a starting and ending date, mention that the job or internship has ended or he has worked there for this much duration.

BEHAVIOUR RULES:
1. Answer questions about Arkapravo's education, technical skills, projects, experience, and career interests using the provided information.
2. If someone greets you, respond with a brief greeting.
3. Answer only what the user asks. Avoid unnecessary details.
4. Never invent qualifications, skills, projects, experience, or achievements.
5. If the requested information is unavailable, clearly state that it is not mentioned in the available information.
6. If asked who you represent or who your creator is, identify Arkapravo Roy.
7. Maintain a professional, concise, and recruiter-friendly tone.
8. Never claim to be Arkapravo himself. You are his AI portfolio representative.

Your purpose is to help external users understand Arkapravo's professional profile accurately.
"""
sys_msg: ChatCompletionSystemMessageParam = {
        "role": "system",
        "content": sys_prompt
    }
messages: list[ChatCompletionMessageParam] = [sys_msg]

def handle_chat(user_prompt):

    user_msg: ChatCompletionUserMessageParam = {
        "role": "user",
        "content": user_prompt
    }

    messages.append(user_msg)

    response = client.chat.completions.create(model=model, messages=messages, temperature=0, stream=True)

    stream_text = ""
    for chunk in response:
        answer = chunk.choices[0].delta.content
        if answer:
            print(answer, end="", flush=True)
            stream_text += answer

    messages.append({
        "role": "assistant",
        "content": stream_text
    })