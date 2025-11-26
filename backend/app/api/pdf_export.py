from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
import io

from app.models.pdf import PDFExportRequest
from app.services.pdf_service import PDFService
from app.config import settings

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get("/pdf-export")
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def export_pdf(
    request: Request,
    board: str = Query(..., description="Board name"),
    grade: int = Query(..., ge=1, le=12, description="Grade level"),
    subject: str = Query(..., description="Subject name"),
    scope: str = Query(..., pattern="^(course|chapter|concept)$", description="Export scope"),
    chapter_id: str = Query(None, description="Chapter ID (required for chapter/concept scope)"),
    concept_id: str = Query(None, description="Concept ID (required for concept scope)"),
):
    """
    Export course/chapter/concept as PDF.
    """
    try:
        if scope in ["chapter", "concept"] and not chapter_id:
            raise HTTPException(status_code=400, detail="chapter_id required for chapter/concept scope")
        if scope == "concept" and not concept_id:
            raise HTTPException(status_code=400, detail="concept_id required for concept scope")

        request = PDFExportRequest(
            board=board,
            grade=grade,
            subject=subject,
            scope=scope,
            chapter_id=chapter_id,
            concept_id=concept_id,
        )

        pdf_service = PDFService()
        pdf_bytes = await pdf_service.generate_pdf(request)

        filename = f"{board}_Grade{grade}_{subject}_{scope}"
        if chapter_id:
            filename += f"_Chapter{chapter_id}"
        if concept_id:
            filename += f"_Concept{concept_id}"
        filename += ".pdf"

        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

