from pydantic import BaseModel
from pypdf import PdfReader
from docx import Document

class Experience(BaseModel):
    company: str | None = None
    role: str | None = None
    skills: list[str] = []
    duration: float | None = None

class resume(BaseModel):
    name: str
    age: int | None = None
    phone: str
    email: str
    education: str

    total_experience: list[Experience]
    total_duration: float
    skills: list[str] = []
    projects: list[str] = []
    certificates: list[str] = []

resume_full_schema = resume.model_json_schema()

response_format = {
    "type": "json_object"
}