from fastapi import APIRouter, HTTPException, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.models.workbook import WorkbookRequest, WorkbookResponse
from app.agents.orchestrator import EducationOrchestrator
from app.config import settings

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get("/workbook", response_model=WorkbookResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def get_workbook(
    request: Request,
    board: str = Query(..., description="Board name"),
    grade: int = Query(..., ge=1, le=12, description="Grade level"),
    subject: str = Query(..., description="Subject name"),
    difficulty: str = Query(..., pattern="^(basic|medium|expert)$", description="Difficulty level"),
    chapter_id: str = Query(None, description="Optional chapter ID filter"),
):
    """
    Retrieve workbook with questions for given criteria.
    """
    try:
        request = WorkbookRequest(
            board=board,
            grade=grade,
            subject=subject,
            difficulty=difficulty,
            chapter_id=chapter_id,
        )

        orchestrator = EducationOrchestrator()
        workbook = await orchestrator.get_workbook(request)

        return workbook
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

