from pydantic import BaseModel, Field


class Experience(BaseModel):
    """Single work or internship entry extracted from a resume."""

    company: str | None = None
    role: str | None = None
    skills: list[str] = Field(default_factory=list)
    duration: float | None = None


class Resume(BaseModel):
    """Structured representation of the candidate's resume."""

    name: str = "Unknown"
    age: int | None = None
    phone: str | None = None
    email: str | None = None
    education: str = ""
    total_experience: list[Experience] = Field(default_factory=list)
    total_duration: float = 0.0
    skills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certificates: list[str] = Field(default_factory=list)


# Backwards-compatible alias for existing imports.
resume = Resume

resume_full_schema = Resume.model_json_schema()
