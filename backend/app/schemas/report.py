"""Report schemas."""

from typing import Any, Dict, Optional

import uuid

from pydantic import BaseModel, EmailStr, Field, field_serializer


class ReportGenerateRequest(BaseModel):
    session_id: str = Field(..., max_length=128)
    report_type: str = Field("full", max_length=50)
    profile_type: Optional[str] = "undergraduate"
    send_email: bool = False
    email_recipient: Optional[EmailStr] = None


class ReportResponse(BaseModel):
    id: Any
    session_id: str
    report_type: str
    title: str
    summary: Optional[str] = None
    content: Dict[str, Any] = {}
    pdf_path: Optional[str] = None
    email_sent: bool = False
    created_at: str

    @field_serializer('id')
    def serialize_uuid(self, v: Any) -> str:
        return str(v)

    @field_serializer('pdf_path')
    def serialize_pdf_path(self, v: Any) -> Optional[str]:
        # Never leak the server filesystem path; the UI only needs truthiness.
        return "available" if v else None

    model_config = {"from_attributes": True}


class EmailReportRequest(BaseModel):
    # UUID type: a malformed id is a clean 422, not a 500 from the DB layer.
    report_id: uuid.UUID
    recipient: EmailStr
    subject: Optional[str] = Field(None, max_length=200)
    message: Optional[str] = Field(None, max_length=2000)
