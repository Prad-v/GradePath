from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from app.config import settings
from app.services.syllabus_storage import syllabus_storage
from app.services.cache_service import cache_service
import logging

logger = logging.getLogger(__name__)

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.post("/syllabus/upload")
async def upload_syllabus(
    request: Request,
    file: UploadFile = File(..., description="Syllabus file (JSON, PDF, or TXT)"),
    board: str = Form(..., description="Curriculum board (CBSE, ICSE, IGCSE, Other)"),
    grade: int = Form(..., ge=1, le=12, description="Grade level (1-12)"),
    subject: str = Form(..., description="Subject name"),
    user_id: str = Form(None, description="Optional user ID"),
):
    """
    Upload a syllabus file for a specific board, grade, and subject.
    Supported formats: JSON, PDF, TXT
    
    The uploaded syllabus will be used instead of web search for this combination.
    """
    # Validate file type
    file_ext = file.filename.split(".")[-1].lower() if "." in file.filename else ""
    if file_ext not in ["json", "pdf", "txt", "text"]:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Supported formats: JSON, PDF, TXT. Got: {file_ext}",
        )

    # Validate file size (max 10MB)
    file_content = await file.read()
    if len(file_content) > 10 * 1024 * 1024:  # 10MB
        raise HTTPException(status_code=400, detail="File size exceeds 10MB limit")

    try:
        # Save uploaded file
        file_id = await syllabus_storage.save_uploaded_syllabus(
            file_content=file_content,
            filename=file.filename,
            board=board,
            grade=grade,
            subject=subject,
            user_id=user_id,
        )

        # Clear cache for this combination to use uploaded file
        cache_service.clear(board=board, grade=grade, subject=subject)

        logger.info(f"Syllabus uploaded: {file_id} for {board} Grade {grade} {subject}")

        return {
            "message": "Syllabus uploaded successfully",
            "file_id": file_id,
            "board": board,
            "grade": grade,
            "subject": subject,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error uploading syllabus: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to upload syllabus: {str(e)}")


@router.get("/syllabus/uploaded")
async def list_uploaded_syllabi(request: Request):
    """
    List all uploaded syllabi.
    """
    try:
        syllabi = syllabus_storage.list_uploaded_syllabi()
        return {"syllabi": syllabi, "count": len(syllabi)}
    except Exception as e:
        logger.error(f"Error listing uploaded syllabi: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list uploaded syllabi: {str(e)}")


@router.delete("/syllabus/uploaded")
async def delete_uploaded_syllabus(
    request: Request,
    board: str,
    grade: int,
    subject: str,
):
    """
    Delete an uploaded syllabus.
    """
    try:
        success = syllabus_storage.delete_uploaded_syllabus(board, grade, subject)
        if success:
            # Clear cache
            cache_service.clear(board=board, grade=grade, subject=subject)
            return {"message": "Syllabus deleted successfully"}
        else:
            raise HTTPException(status_code=404, detail="Uploaded syllabus not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting syllabus: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete syllabus: {str(e)}")

