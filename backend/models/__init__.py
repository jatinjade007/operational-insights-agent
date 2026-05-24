from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from enum import Enum


class QuestionType(str, Enum):
    TREND = "TREND"
    AGGREGATION = "AGGREGATION"
    COMPARISON = "COMPARISON"
    RISK = "RISK"


class UploadResponse(BaseModel):
    session_id: str
    filename: str
    columns: List[str]
    row_count: int
    data_types: Dict[str, str]
    preview: List[Dict[str, Any]]


class QueryRequest(BaseModel):
    session_id: str
    question: str = Field(..., min_length=5, max_length=500)


class AgentFinding(BaseModel):
    agent_name: str
    findings: List[str]
    evidence: Dict[str, Any]
    confidence: float


class QueryResponse(BaseModel):
    answer: str
    question_type: str
    agents_used: List[str]
    agent_findings: List[AgentFinding]


class SessionInfo(BaseModel):
    session_id: str
    filename: str
    row_count: int
    columns: List[str]
    created_at: str


class ErrorResponse(BaseModel):
    error: str
    type: str
