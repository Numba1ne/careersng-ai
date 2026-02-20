"""
Pydantic models for API requests and responses
"""
from pydantic import BaseModel, Field
from typing import Optional, List


class ChatRequest(BaseModel):
    """Request model for chat endpoint"""
    message: str = Field(..., min_length=1, max_length=600, description="User message/query (max 600 chars)")
    session_id: Optional[str] = Field(None, description="Optional session ID for conversation history")
    category_filter: Optional[str] = Field(None, description="Optional category to filter results")
    stream: bool = Field(False, description="Whether to stream the response")


class Source(BaseModel):
    """Source information model"""
    url: str
    title: str


class ChatResponse(BaseModel):
    """Response model for chat endpoint"""
    answer: str
    sources: List[Source]
    session_id: Optional[str] = None


class HealthResponse(BaseModel):
    """Response model for health endpoint"""
    status: str
    chunks_indexed: int
    model: str


class CategoriesResponse(BaseModel):
    """Response model for categories endpoint"""
    categories: List[str]
