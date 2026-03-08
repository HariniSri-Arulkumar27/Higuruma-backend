"""
Pydantic models and schemas for API requests/responses.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class LanguageEnum(str, Enum):
    """Supported languages"""
    EN = "en"
    TA = "ta"


class MessageRole(str, Enum):
    """Message roles in conversation"""
    USER = "user"
    ASSISTANT = "assistant"


class ChatMessage(BaseModel):
    """Schema for a single chat message"""
    role: MessageRole
    content: str
    timestamp: Optional[datetime] = None
    language: Optional[LanguageEnum] = LanguageEnum.EN


class QueryRequest(BaseModel):
    """Schema for incoming query requests"""
    query: str = Field(..., min_length=1, max_length=2000)
    language: LanguageEnum = LanguageEnum.EN
    session_id: Optional[str] = None
    user_id: Optional[str] = None


class LegalReference(BaseModel):
    """Schema for legal IPC section reference"""
    section: str
    title: str
    description: str
    severity: Optional[str] = None


class BotResponse(BaseModel):
    """Schema for bot response"""
    response: str
    language: LanguageEnum
    legal_references: List[LegalReference] = []
    disclaimer: str = (
        "Higuruma provides general legal information and is not a substitute "
        "for professional legal advice."
    )
    confidence: Optional[float] = None


class ChatHistory(BaseModel):
    """Schema for chat history"""
    session_id: str
    user_id: Optional[str] = None
    messages: List[ChatMessage]
    language: LanguageEnum
    created_at: datetime
    last_updated: datetime


class HealthResponse(BaseModel):
    """Schema for health check response"""
    status: str
    version: str
    timestamp: datetime


class ErrorResponse(BaseModel):
    """Schema for error responses"""
    error: str
    detail: Optional[str] = None
    timestamp: datetime
