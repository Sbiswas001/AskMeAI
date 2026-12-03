from groq import Groq
from pathlib import Path
from groq.types.chat import (ChatCompletionSystemMessageParam, ChatCompletionUserMessageParam)
import os
from dotenv import load_dotenv
from app.schemas.resume_schema import resume_full_schema
from app.services.resume_parse import extract_resume

load_dotenv()

my_api_key = os.getenv("groq_api_key")

if not my_api_key:
    raise ValueError("API key not found!")

model = "qwen/qwen3.8-27b"
client = Groq(api_key=my_api_key)

