from app.core.client import client, model
from groq.types.chat import (ChatCompletionUserMessageParam, ChatCompletionSystemMessageParam)

sys_prompt = f"""
Check whether the intention of the user is to ask for job description or not. If the user or the reviewer is asking to match my profile based on the resume, return the text "yes" and if the intention is not giving the job description, return the text "no".
"""
sys_msg: ChatCompletionSystemMessageParam = {
    "role": "system",
    "content": sys_prompt
}

messages = [sys_msg]

response = client.chat.completions.create(model=model, messages=messages)

answer = response.choices[0].message.content