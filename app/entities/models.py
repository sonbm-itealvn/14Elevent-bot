from pydantic import BaseModel, validator
from typing import Any, Dict, List, Optional
from datetime import datetime

class ChatRequest(BaseModel):
    conversation_id: Optional[str] = None
    message: str
    user_id: Optional[str] = None  # user_id để Java BE xử lý

class MessageResponse(BaseModel):
    content: str
    reply: str  # Thêm field reply để tương thích với frontend
    agent: str

class AgentEvent(BaseModel):
    id: str
    type: str
    agent: str
    content: str
    metadata: Optional[Dict[str, Any]] = None
    timestamp: Optional[float] = None

class GuardrailCheck(BaseModel):
    id: str
    name: str
    input: str
    reasoning: str
    passed: bool
    timestamp: float

class ChatResponse(BaseModel):
    conversation_id: str
    current_agent: str
    messages: List[MessageResponse]
    events: List[AgentEvent]
    context: Dict[str, Any]
    agents: List[Dict[str, Any]]
    guardrails: List[GuardrailCheck] = []
    reply: Optional[str] = None  # Thêm field reply chính để tương thích với frontend
    metadata: Optional[Dict[str, Any]] = None  # Thêm metadata để hỗ trợ requires_support_form

# Removed User, ChatHistory, TechnicalErrorReport models - Java BE handles all database models now

