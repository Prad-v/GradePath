from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum


class Board(str, Enum):
    CBSE = "CBSE"
    ICSE = "ICSE"
    IGCSE = "IGCSE"
    Other = "Other"


class Subject(str, Enum):
    Physics = "Physics"
    Chemistry = "Chemistry"
    Maths = "Maths"
    Biology = "Biology"
    English = "English"
    SocialScience = "Social Science"


class Concept(BaseModel):
    id: str
    title: str
    brief_description: str


class Chapter(BaseModel):
    id: str
    name: str
    order: int
    concepts: List[Concept]


class SyllabusRequest(BaseModel):
    board: Board
    grade: int = Field(..., ge=1, le=12)
    subject: Subject
    chapter_filter: Optional[str] = None


class SyllabusResponse(BaseModel):
    board: Board
    grade: int
    subject: Subject
    chapters: List[Chapter]

