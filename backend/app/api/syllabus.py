from fastapi import APIRouter, HTTPException, Query, Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

from app.models.syllabus import SyllabusRequest, SyllabusResponse
from app.agents.orchestrator import EducationOrchestrator
from app.config import settings

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get("/syllabus", response_model=SyllabusResponse)
async def get_syllabus(
    request: Request,
    board: str = Query(..., description="Board name (CBSE, ICSE, IGCSE, Other)"),
    grade: int = Query(..., ge=1, le=12, description="Grade level (1-12)"),
    subject: str = Query(..., description="Subject name"),
    chapter_filter: str = Query(None, description="Optional chapter filter"),
):
    """
    Retrieve syllabus for given board, grade, and subject.
    """
    try:
        request = SyllabusRequest(
            board=board,
            grade=grade,
            subject=subject,
            chapter_filter=chapter_filter,
        )

        orchestrator = EducationOrchestrator()
        syllabus = await orchestrator.get_syllabus(request)

        return syllabus
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

