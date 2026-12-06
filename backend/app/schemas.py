from pydantic import BaseModel, ConfigDict, Field, field_validator
from enum import Enum

class JobDescriptionRequest(BaseModel):
    """Validated input contract for job description analysis."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(
        default=None,
        min_length=2,
        max_length=160,
        description="Optional job title if separate from the main description body.",
    )
    company: str | None = Field(
        default=None,
        min_length=1,
        max_length=160,
        description="Optional hiring organization name.",
    )
    job_description: str = Field(
        ...,
        min_length=30,
        max_length=30000,
        description="Raw job description text submitted for security and role analysis.",
    )
    source_url: str | None = Field(
        default=None,
        max_length=2048,
        description="Optional source URL where the job posting was found.",
    )

    @field_validator("job_description")
    @classmethod
    def validate_non_empty_description(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("job_description must not be blank or whitespace-only.")
        return cleaned

    @field_validator("source_url")
    @classmethod
    def validate_http_url(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        if not value.startswith(("https://", "http://")):
            raise ValueError("source_url must start with http:// or https://.")
        return value
    
class RiskLevel(str, Enum):
    """Normalized severity levels for job description security and role findings."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class SecurityFlag(BaseModel):
    """Structured finding for suspicious patterns, scam signals, or prompt risks."""

    model_config = ConfigDict(str_strip_whitespace=True)

    category: str = Field(
        ...,
        min_length=2,
        max_length=80,
        description="Short category label such as compensation_anomaly, urgency_pressure, or suspicious_link.",
    )
    severity: RiskLevel = Field(
        default=RiskLevel.LOW,
        description="Estimated severity of this finding.",
    )
    detail: str = Field(
        ...,
        min_length=5,
        max_length=500,
        description="Concise explanation of why this signal was flagged.",
    )


class JobAnalysisResponse(BaseModel):
    """Validated output contract returned after analyzing a job description."""

    model_config = ConfigDict(str_strip_whitespace=True)

    role_title: str = Field(
        ...,
        min_length=2,
        max_length=160,
        description="Identified or normalized role title.",
    )
    seniority_level: str = Field(
        default="unspecified",
        min_length=2,
        max_length=60,
        description="Estimated seniority tier (e.g., junior, mid, senior, lead, unspecified).",
    )
    summary: str = Field(
        ...,
        min_length=10,
        max_length=1500,
        description="Concise summary of the role and core responsibilities.",
    )
    key_skills: list[str] = Field(
        default_factory=list,
        max_length=25,
        description="Extracted technical or domain skills mentioned in the posting.",
    )
    risk_level: RiskLevel = Field(
        default=RiskLevel.LOW,
        description="Overall security/risk assessment for the job posting.",
    )
    security_flags: list[SecurityFlag] = Field(
        default_factory=list,
        max_length=20,
        description="Specific security or credibility observations found during analysis.",
    )
    confidence_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Model confidence in the structured extraction between 0.0 and 1.0.",
    )
