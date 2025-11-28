"""
Database models for GradePath.
SQLAlchemy ORM models for persistent storage.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Enum as SQLEnum
from sqlalchemy.sql import func
from datetime import datetime
import enum
from app.database import Base


class AgentType(str, enum.Enum):
    """Enum for agent types that support priority links."""
    SYLLABUS = "syllabus"
    QUESTION_PAPERS = "question_papers"
    CONTENT = "content"
    REVISION = "revision"
    WORKBOOK = "workbook"


class AgentPriorityLink(Base):
    """
    Stores user-provided priority links for each agent type.
    These links are parsed and used as high-priority sources in web search.
    Can be global (board/grade/subject = null) or specific to a syllabus.
    """
    __tablename__ = "agent_priority_links"

    id = Column(Integer, primary_key=True, index=True)
    agent_type = Column(SQLEnum(AgentType), nullable=False, index=True)
    board = Column(String(50), nullable=True, index=True)  # Optional: null = global link
    grade = Column(Integer, nullable=True, index=True)  # Optional: null = global link
    subject = Column(String(100), nullable=True, index=True)  # Optional: null = global link
    url = Column(String(2048), nullable=False)
    priority_order = Column(Integer, default=0, nullable=False)  # Lower number = higher priority
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

    def __repr__(self):
        scope = f"{self.board} Grade {self.grade} {self.subject}" if self.board else "Global"
        return f"<AgentPriorityLink(id={self.id}, agent_type={self.agent_type}, scope={scope}, url={self.url})>"


class CachedContent(Base):
    """
    Stores LLM-generated content in database for fast retrieval.
    Supports force refresh flag and content versioning via hash.
    """
    __tablename__ = "cached_content"

    id = Column(Integer, primary_key=True, index=True)
    agent_type = Column(SQLEnum(AgentType), nullable=False, index=True)
    board = Column(String(50), nullable=False, index=True)
    grade = Column(Integer, nullable=False, index=True)
    subject = Column(String(100), nullable=False, index=True)
    chapter_id = Column(String(100), nullable=True, index=True)
    concept_id = Column(String(100), nullable=True, index=True)
    content_json = Column(Text, nullable=False)  # JSON string of the content
    content_hash = Column(String(64), nullable=False, index=True)  # SHA256 hash for quick comparison
    force_refresh_flag = Column(Boolean, default=False, nullable=False)  # Flag to force LLM refresh
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

    def __repr__(self):
        return f"<CachedContent(id={self.id}, agent_type={self.agent_type}, board={self.board}, grade={self.grade}, subject={self.subject})>"

