from functools import lru_cache
from pathlib import Path

from app.services.resume_parse import extract_resume
from app.services.resume_format import create_resume_json


@lru_cache(maxsize=1)
def get_resume_json():

    BASE_DIR = Path(__file__).resolve().parents[2]

    resume_path = BASE_DIR / "data" / "Arkapravo_Roy_AI_GenAI_Resume.pdf"

    parsed_resume = extract_resume(resume_path)

    json_resume = create_resume_json(parsed_resume)

    return (parsed_resume, json_resume)