from app.core.client import client, model
from groq.types.chat import (ChatCompletionSystemMessageParam, ChatCompletionUserMessageParam)

def check_intent(user_prompt):
    sys_prompt = f"""
    Check whether the intention of the user message is to ask for job description or not. If the user or the reviewer is asking to match my profile based on the resume, return the text "yes" and if the intention is not giving the job description, return the text "no".
    """
    sys_msg: ChatCompletionSystemMessageParam = {
        "role": "system",
        "content": sys_prompt
    }

    user_msg: ChatCompletionUserMessageParam = {
        "role": "user",
        "content": user_prompt
    }

    messages = [sys_msg, user_msg]

    response = client.chat.completions.create(model=model, messages=messages, max_tokens=100)

    answer = response.choices[0].message.content

    return answer