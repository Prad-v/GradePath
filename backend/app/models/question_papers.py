from pydantic import BaseModel, HttpUrl
from typing import List, Optional


class QuestionPaperRequest(BaseModel):
    board: str
    grade: int
    subject: str


class QuestionPaper(BaseModel):
    year: int
    title: str
    download_url: HttpUrl | str
    source: Optional[str] = None
    snippet: Optional[str] = None
    confidence: Optional[float] = None


class QuestionPaperResponse(BaseModel):
    board: str
    grade: int
    subject: str
    papers: List[QuestionPaper]


