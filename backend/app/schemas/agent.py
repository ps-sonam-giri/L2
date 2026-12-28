"""Agent execution request/response schemas."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_serializer


class AgentRunRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = Field(None, max_length=128)
    profile_type: Optional[str] = "undergraduate"
    agents: Optional[List[str]] = Field(None, max_length=10)


class AgentRunResponse(BaseModel):
    session_id: str
    status: str
    agents_executed: List[str]
    result: Dict[str, Any]
    reasoning: Optional[str] = None
    tokens_used: int = 0
    execution_time_ms: float = 0.0


class AgentLogResponse(BaseModel):
    id: Any
    session_id: str
    agent_name: str
    action: Optional[str] = None
    status: str
    reasoning: Optional[str] = None
    tokens_used: int = 0
    execution_time_ms: Optional[float] = None
    created_at: str

    @field_serializer('id')
    def serialize_uuid(self, v: Any) -> str:
        return str(v)

    model_config = {"from_attributes": True}


class ChatMessage(BaseModel):
    role: str = Field(..., max_length=20)
    content: str = Field(..., max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = Field(None, max_length=128)
    profile_type: Optional[str] = "undergraduate"
    history: List[ChatMessage] = Field(default_factory=list, max_length=20)
