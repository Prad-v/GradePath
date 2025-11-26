from fastapi import APIRouter, HTTPException, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import settings
from app.agents.orchestrator import EducationOrchestrator
from app.models.question_papers import (
    QuestionPaperRequest,
    QuestionPaperResponse,
)

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get("/question-papers", response_model=QuestionPaperResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def get_question_papers(
    request: Request,
    board: str = Query(..., description="Board name (CBSE, ICSE, IGCSE, Other)"),
    grade: int = Query(..., ge=1, le=12, description="Grade level (1-12)"),
    subject: str = Query(..., description="Subject name"),
):
    """
    Retrieve links to the last five years of previous-question papers using web search.
    """
    try:
        request_model = QuestionPaperRequest(
            board=board,
            grade=grade,
            subject=subject,
        )

        orchestrator = EducationOrchestrator()
        papers = await orchestrator.get_question_papers(request_model)
        return papers
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}") from e

