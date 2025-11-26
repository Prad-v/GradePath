from pydantic import BaseModel, Field
from typing import List
from app.models.syllabus import Board, Subject


class RevisionCardRequest(BaseModel):
    board: Board
    grade: int = Field(..., ge=1, le=12)
    subject: Subject
    concept_id: str


class RevisionCardResponse(BaseModel):
    concept_id: str
    key_ideas: List[str]
    fast_methods: List[str]
    common_mistakes: List[str]

