from pydantic import BaseModel, Field
from typing import List, Optional
from app.models.syllabus import Board, Subject


class Example(BaseModel):
    problem: str
    solution: List[str]
    explanation: Optional[str] = None


class WorksheetQuestion(BaseModel):
    id: str
    text: str
    difficulty: str = Field(..., pattern="^(basic|medium|advanced)$")
    type: str = Field(..., pattern="^(MCQ|short_answer|numerical|reasoning)$")
    expected_time: int = Field(..., ge=1)  # in minutes
    answer_hint: Optional[str] = None


class ConceptContentRequest(BaseModel):
    board: Board
    grade: int = Field(..., ge=1, le=12)
    subject: Subject
    chapter_id: str
    concept_id: str


class ConceptContentResponse(BaseModel):
    concept_id: str
    explanation: str  # Can contain markdown with Mermaid code blocks
    examples: List[Example]  # Backward compatibility - can be populated from combined arrays
    basic_examples: Optional[List[Example]] = None  # Basic level examples
    intermediate_examples: Optional[List[Example]] = None  # Intermediate level examples
    advanced_examples: Optional[List[Example]] = None  # Advanced level examples
    real_life_uses: List[str]
    worksheets: List[WorksheetQuestion]
    estimated_time: int = Field(..., ge=1)  # in minutes

