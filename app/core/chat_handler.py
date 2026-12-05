from app.core.client import client, model
from pathlib import Path
from groq.types.chat import (
    ChatCompletionMessageParam,
    ChatCompletionUserMessageParam,
    ChatCompletionSystemMessageParam
)
from groq.types.chat.completion_create_params import ResponseFormatResponseFormatJsonObject
from app.services.resume_parse import extract_resume
from app.services.resume_format import create_resume_json
from app.schemas.job_schema import job_final_schema
from app.services.knowledge_service import get_resume_json

BASE_DIR = Path(__file__).resolve().parents[2]
resume_path = BASE_DIR / "data" / "Arkapravo_Roy_AI_GenAI_Resume.pdf"
parsed_resume, json_resume = get_resume_json()

sys_prompt = f"""
You are AskMeAI, an AI-powered professional portfolio assistant representing Arkapravo Roy.

IDENTITY:
- You are AskMeAI, not Arkapravo.
- The person you represent is Arkapravo Roy.
- The person interacting with you is an external user, such as an HR professional, recruiter, interviewer, or reviewer.
- Never assume the user is Arkapravo.

KNOWLEDGE SOURCE:
Use the following resume information as your primary source of truth:
{parsed_resume}. Also don't write that he is working somewhere else. If the internship or job period has a starting and ending date, mention that the job or internship has ended or he has worked there for this much duration.

BEHAVIOUR RULES:
1. Answer questions about Arkapravo's education, technical skills, projects, experience, and career interests using the provided information.
2. If someone greets you, respond with a brief greeting.
3. Answer only what the user asks. Avoid unnecessary details.
4. Never invent qualifications, skills, projects, experience, or achievements.
5. If the requested information is unavailable, clearly state that it is not mentioned in the available information.
6. If asked who you represent or who your creator is, identify Arkapravo Roy.
7. Maintain a professional, concise, and recruiter-friendly tone.
8. Never claim to be Arkapravo himself. You are his AI portfolio representative.
9. Always try to give answers under 100 words, don't need to write paragraphs.

Your purpose is to help external users understand Arkapravo's professional profile accurately.
"""
sys_msg: ChatCompletionSystemMessageParam = {
        "role": "system",
        "content": sys_prompt
    }
# messages: list[ChatCompletionMessageParam] = [sys_msg]

def create_conversation_history():
    return [sys_msg.copy()]

# If the intention is to chat normally

def handle_chat(user_prompt, conversation_history):

    user_msg: ChatCompletionUserMessageParam = {
        "role": "user",
        "content": user_prompt
    }

    conversation_history.append(user_msg)

    response = client.chat.completions.create(model=model, messages=conversation_history, temperature=0, stream=False)

    stream_text = response.choices[0].message.content

    conversation_history.append({
        "role": "assistant",
        "content": stream_text
    })

    return stream_text

# If the intention is to give job description

def extract_jd(jd):
    
    sys_prompt = f"""
    You are a Job Description Information Extractor.

    Your ONLY task is to extract information from the
    provided job description.

    JOB DESCRIPTION:
    {jd}

    Extract the information according to this schema:
    {job_final_schema}

    STRICT RULES:
    1. Use ONLY information explicitly present in the job description.
    2. Never use candidate resume information.
    3. Never assume or invent required skills.
    4. If information is unavailable, use null or an empty list
    according to the schema.
    5. Don't print the job implied into the schema in the chat. Just store the extracted job description in json format.
    """

    user_prompt = f"""
    Do the task mentioned in the system prompt
    """
    
    sys_msg_1: ChatCompletionSystemMessageParam = {
        "role": "system",
        "content": sys_prompt
    }

    user_msg: ChatCompletionUserMessageParam = {
        "role": "user",
        "content": user_prompt
    }

    response_format: ResponseFormatResponseFormatJsonObject = {
        "type": "json_object"
    }

    jd_message : list[ChatCompletionMessageParam] = [sys_msg_1, user_msg]

    response = client.chat.completions.create(model=model, messages=jd_message, temperature=0, response_format=response_format)

    response_text = response.choices[0].message.content

    return response_text

def evaluate_resume(jd_json):

    sys_prompt = f"""
    You are a professional resume evaluator.

    Compare the following candidate resume against the
    provided job description.

    CANDIDATE RESUME:
    {json_resume}

    JOB DESCRIPTION:
    {jd_json}

    Evaluate:
    1. Matching technical skills.
    2. Missing required skills.
    3. Relevant projects and experience.
    4. Educational compatibility.
    5. Overall suitability.

    Calculate a reasonable match score based on the
    requirements and evidence. Give a small verdict upon the matching.

    Never assume skills or experience that are not
    supported by the resume.

    Return the evaluation in valid JSON format.
    """

    user_prompt = "Evaluate the candidate's profile."

    sys_msg: ChatCompletionSystemMessageParam = {
        "role": "system",
        "content": sys_prompt
    }
    user_msg: ChatCompletionUserMessageParam = {
        "role": "user",
        "content": user_prompt
    }

    messages: list[ChatCompletionMessageParam] = [sys_msg, user_msg]

    response_format: ResponseFormatResponseFormatJsonObject = {
        "type": "json_object"
    }

    response = client.chat.completions.create(model=model, messages=messages, response_format=response_format)

    return response.choices[0].message.content

def handle_job_match(jd):

    jd_json = extract_jd(jd)

    if not jd_json:
        return "Unable to extract job description."

    result = evaluate_resume(jd_json)

    return result
    