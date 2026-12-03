from groq import Groq
from pathlib import Path
from groq.types.chat import (ChatCompletionSystemMessageParam, ChatCompletionUserMessageParam)
import os
from dotenv import load_dotenv

load_dotenv()

my_api_key = os.getenv("groq_api_key")

if not my_api_key:
    raise ValueError("API key not found!")

client = Groq(api_key=my_api_key)
model = "qwen/qwen3.8-27b"

