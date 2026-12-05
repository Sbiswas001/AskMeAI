from pydantic import BaseModel, Field


class JobDescription(BaseModel):
    """Structured requirements extracted from a job description."""

    role: str = "Unspecified Role"
    minimum_experience: float | None = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    minimum_education: str | None = None


class JobMatchEvaluation(BaseModel):
    """Structured comparison between a candidate resume and a job description."""

    match_score: int = Field(default=0, ge=0, le=100)
    matching_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    relevant_experience: list[str] = Field(default_factory=list)
    educational_compatibility: str = ""
    overall_suitability: str = ""
    verdict: str = ""


# Backwards-compatible alias for existing imports.
jobD = JobDescription

job_final_schema = JobDescription.model_json_schema()
job_match_schema = JobMatchEvaluation.model_json_schema()
