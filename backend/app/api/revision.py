from fastapi import APIRouter, HTTPException, Query, Request, Depends
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from app.models.revision import RevisionCardRequest, RevisionCardResponse
from app.agents.orchestrator import EducationOrchestrator
from app.config import settings
from app.database import get_db

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get("/revision", response_model=RevisionCardResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def get_revision_card(
    request: Request,
    board: str = Query(..., description="Board name"),
    grade: int = Query(..., ge=1, le=12, description="Grade level"),
    subject: str = Query(..., description="Subject name"),
    concept_id: str = Query(..., description="Concept ID"),
    force_llm: bool = Query(False, description="Force LLM generation, bypass cache"),
    db: Session = Depends(get_db),
):
    """
    Retrieve revision tips and tricks for a specific concept.
    Checks database cache first unless force_llm=True.
    """
    try:
        request = RevisionCardRequest(
            board=board,
            grade=grade,
            subject=subject,
            concept_id=concept_id,
        )

        orchestrator = EducationOrchestrator(db=db)
        revision_card = await orchestrator.get_revision_card(request, force_llm=force_llm)

        return revision_card
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

