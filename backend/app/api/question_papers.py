from fastapi import APIRouter, HTTPException, Query, Request, Depends
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from app.config import settings
from app.agents.orchestrator import EducationOrchestrator
from app.models.question_papers import (
    QuestionPaperRequest,
    QuestionPaperResponse,
)
from app.database import get_db

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get("/question-papers", response_model=QuestionPaperResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def get_question_papers(
    request: Request,
    board: str = Query(..., description="Board name (CBSE, ICSE, IGCSE, Other)"),
    grade: int = Query(..., ge=1, le=12, description="Grade level (1-12)"),
    subject: str = Query(..., description="Subject name"),
    force_llm: bool = Query(False, description="Force LLM generation, bypass cache"),
    db: Session = Depends(get_db),
):
    """
    Retrieve links to the last five years of previous-question papers using web search.
    Checks database cache first unless force_llm=True.
    """
    try:
        request_model = QuestionPaperRequest(
            board=board,
            grade=grade,
            subject=subject,
        )

        orchestrator = EducationOrchestrator(db=db)
        if force_llm:
            papers = await orchestrator.get_question_papers(
                request_model, force_llm=True
            )
        else:
            papers = await orchestrator.get_question_papers(request_model)
        return papers
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}") from e

