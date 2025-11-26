from pydantic import BaseModel, Field
from typing import List, Optional
from app.models.syllabus import Board, Subject


class WorkbookQuestion(BaseModel):
    id: str
    concept_id: str
    chapter_id: str
    text: str
    difficulty: str = Field(..., pattern="^(basic|medium|expert)$")
    expected_time: int = Field(..., ge=1)  # in minutes


class WorkbookRequest(BaseModel):
    board: Board
    grade: int = Field(..., ge=1, le=12)
    subject: Subject
    difficulty: str = Field(..., pattern="^(basic|medium|expert)$")
    chapter_id: Optional[str] = None


class WorkbookResponse(BaseModel):
    id: str
    board: Board
    grade: int
    subject: Subject
    difficulty_level: str
    chapters: List[str]
    questions: List[WorkbookQuestion]

