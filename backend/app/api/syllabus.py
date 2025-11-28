from fastapi import APIRouter, HTTPException, Query, Request, Depends
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from app.models.syllabus import SyllabusRequest, SyllabusResponse
from app.agents.orchestrator import EducationOrchestrator
from app.config import settings
from app.database import get_db

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get("/syllabus", response_model=SyllabusResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def get_syllabus(
    request: Request,
    board: str = Query(..., description="Board name (CBSE, ICSE, IGCSE, Other)"),
    grade: int = Query(..., ge=1, le=12, description="Grade level (1-12)"),
    subject: str = Query(..., description="Subject name"),
    chapter_filter: str = Query(None, description="Optional chapter filter"),
    force_llm: bool = Query(False, description="Force LLM generation, bypass cache"),
    db: Session = Depends(get_db),
):
    """
    Retrieve syllabus for given board, grade, and subject.
    Checks database cache first unless force_llm=True.
    """
    try:
        request = SyllabusRequest(
            board=board,
            grade=grade,
            subject=subject,
            chapter_filter=chapter_filter,
        )

        orchestrator = EducationOrchestrator(db=db)
        syllabus = await orchestrator.get_syllabus(request, force_llm=force_llm)

        return syllabus
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

