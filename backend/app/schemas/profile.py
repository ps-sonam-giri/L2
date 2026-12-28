"""Student profile request/response schemas."""

import uuid
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_serializer, field_validator


class ProfileCreateRequest(BaseModel):
    profile_type: Optional[str] = "undergraduate"  # "undergraduate" or "postgraduate"
    class_12_percentage: Optional[float] = Field(None, ge=0, le=100)
    class_12_stream: Optional[str] = None
    class_10_percentage: Optional[float] = Field(None, ge=0, le=100)
    cgpa: Optional[float] = Field(None, ge=0, le=10)
    cgpa_scale: Optional[float] = 10.0
    backlogs: Optional[int] = 0
    degree: Optional[str] = None
    specialization: Optional[str] = None
    graduation_year: Optional[int] = None
    university_name: Optional[str] = None
    ielts_score: Optional[float] = Field(None, ge=0, le=9)
    toefl_score: Optional[int] = Field(None, ge=0, le=120)
    pte_score: Optional[int] = None
    sat_score: Optional[int] = Field(None, ge=0, le=1600)
    act_score: Optional[int] = Field(None, ge=0, le=36)
    gre_score: Optional[int] = Field(None, ge=0, le=340)
    gmat_score: Optional[int] = Field(None, ge=0, le=805)
    preferred_countries: Optional[List[str]] = Field(default_factory=list, max_length=20)
    course_interest: Optional[str] = None
    career_goal: Optional[str] = None
    target_intake: Optional[str] = None
    total_budget_usd: Optional[float] = Field(None, ge=0, le=10_000_000)
    financial_background: Optional[str] = None
    work_experience_years: Optional[int] = 0
    work_description: Optional[str] = None

    model_config = {"extra": "ignore"}

    @field_validator(
        "class_12_percentage", "class_10_percentage", "cgpa", "cgpa_scale",
        "backlogs", "ielts_score", "toefl_score", "pte_score", "sat_score",
        "act_score", "gre_score", "gmat_score", "total_budget_usd", "work_experience_years",
        mode="before"
    )
    @classmethod
    def ensure_non_negative(cls, v: Any) -> Any:
        if v is not None and v != "":
            try:
                val_num = float(v)
                if val_num < 0:
                    return 0.0 if isinstance(v, float) else 0
                return val_num if isinstance(v, float) else int(val_num)
            except (ValueError, TypeError):
                pass
        return v


class ProfileUpdateRequest(ProfileCreateRequest):
    pass


class ProfileResponse(BaseModel):
    id: Any
    user_id: Any
    profile_type: str = "undergraduate"
    class_12_percentage: Optional[float] = None
    class_12_stream: Optional[str] = None
    class_10_percentage: Optional[float] = None
    cgpa: Optional[float] = None
    cgpa_scale: float = 10.0
    backlogs: int = 0
    degree: Optional[str] = None
    specialization: Optional[str] = None
    graduation_year: Optional[int] = None
    university_name: Optional[str] = None
    ielts_score: Optional[float] = None
    toefl_score: Optional[int] = None
    pte_score: Optional[int] = None
    sat_score: Optional[int] = None
    act_score: Optional[int] = None
    gre_score: Optional[int] = None
    gmat_score: Optional[int] = None
    preferred_countries: List[str] = []
    course_interest: Optional[str] = None
    career_goal: Optional[str] = None
    target_intake: Optional[str] = None
    total_budget_usd: Optional[float] = None
    financial_background: Optional[str] = None
    work_experience_years: int = 0
    work_description: Optional[str] = None
    documents: Dict[str, Any] = {}
    extracted_data: Dict[str, Any] = {}

    @field_validator('documents', mode='before')
    @classmethod
    def strip_document_paths(cls, v: Any) -> Any:
        # Stored documents contain server file paths; never expose them.
        if isinstance(v, dict):
            return {
                k: ({kk: vv for kk, vv in val.items() if kk != 'path'}
                    if isinstance(val, dict) else val)
                for k, val in v.items()
            }
        return v or {}

    # Serialize UUID fields to string automatically
    @field_serializer('id', 'user_id')
    def serialize_uuid(self, v: Any) -> str:
        return str(v)

    model_config = {"from_attributes": True}
