"""
Pydantic models for settings API endpoints.
"""
from pydantic import BaseModel, HttpUrl, Field
from typing import Optional, List
from datetime import datetime
from app.models.db_models import AgentType


class PriorityLinkRequest(BaseModel):
    """Request model for creating/updating priority links."""
    agent_type: AgentType
    board: Optional[str] = Field(None, description="Board name (CBSE, ICSE, etc.) - null for global links")
    grade: Optional[int] = Field(None, ge=1, le=12, description="Grade level (1-12) - null for global links")
    subject: Optional[str] = Field(None, description="Subject name - null for global links")
    url: str = Field(..., description="URL to prioritize")
    priority_order: int = Field(default=0, ge=0, description="Lower number = higher priority")


class PriorityLinkResponse(BaseModel):
    """Response model for priority links."""
    id: int
    agent_type: AgentType
    board: Optional[str] = None
    grade: Optional[int] = None
    subject: Optional[str] = None
    url: str
    priority_order: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True  # For SQLAlchemy ORM


class PriorityLinksByAgent(BaseModel):
    """Response model grouping priority links by agent type."""
    agent_type: AgentType
    links: List[PriorityLinkResponse]


class AllPriorityLinksResponse(BaseModel):
    """Response model for all priority links grouped by agent."""
    links_by_agent: List[PriorityLinksByAgent]

