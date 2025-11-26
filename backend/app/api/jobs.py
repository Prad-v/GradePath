from fastapi import APIRouter, HTTPException, Path, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.models.job import JobStatusResponse
from app.agents.orchestrator import EducationOrchestrator
from app.config import settings

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get("/jobs/{job_id}", response_model=JobStatusResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def get_job_status(request: Request, job_id: str = Path(..., description="Job ID")):
    """
    Get the status of a background job.
    """
    try:
        orchestrator = EducationOrchestrator()
        job_status = await orchestrator.get_job_status(job_id)

        if not job_status:
            raise HTTPException(status_code=404, detail="Job not found")

        return job_status
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

