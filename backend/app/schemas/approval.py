"""
Pydantic schemas for HITL Approval requests and responses.
"""

import uuid
from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field, ConfigDict


class ApprovalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    approval_id: Optional[uuid.UUID] = None
    user_id: uuid.UUID
    session_id: Optional[str] = None
    action: str
    arguments: Dict[str, Any]
    status: str  # PENDING, APPROVED, DENIED, EXPIRED, CONSUMED
    created_at: datetime
    expires_at: datetime
    approved_at: Optional[datetime] = None
    approved_by: Optional[str] = None
    consumed_at: Optional[datetime] = None

    def model_post_init(self, __context):
        if not self.approval_id:
            self.approval_id = self.id


class ApprovalActionResponse(BaseModel):
    approval_id: uuid.UUID
    status: str
    message: str
    execution_result: Optional[Dict[str, Any]] = None
