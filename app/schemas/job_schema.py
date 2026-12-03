from pydantic import BaseModel

class jobD (BaseModel):
    role: str
    minimum_experience: float | None = None
    required_skills: list[str]
    preferred_skills: list[str] = []
    minimum_education: str | None = None

job_final_schema = jobD.model_json_schema()

response_format = {
    "type": "json_object"
}

