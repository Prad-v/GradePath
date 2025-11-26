from pydantic import BaseModel, Field
from typing import Optional
from app.models.syllabus import Board, Subject


class PDFExportRequest(BaseModel):
    board: Board
    grade: int = Field(..., ge=1, le=12)
    subject: Subject
    scope: str = Field(..., pattern="^(course|chapter|concept)$")
    chapter_id: Optional[str] = None
    concept_id: Optional[str] = None

