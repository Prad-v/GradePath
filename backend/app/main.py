from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import logging

from app.config import settings
from app.database import init_db
from app.api import (
    syllabus,
    content,
    revision,
    workbook,
    pdf_export,
    jobs,
    syllabus_upload,
    question_papers,
)
from app.api import settings_router

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)

# Create FastAPI app
app = FastAPI(
    title="GradePath API",
    description="Multi-Agentic Educational Learning Platform API",
    version="1.0.0",
)

# Add rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Initialize database on application startup."""
    init_db()

# Include routers
app.include_router(syllabus.router, prefix="/api", tags=["syllabus"])
app.include_router(syllabus_upload.router, prefix="/api", tags=["syllabus"])
app.include_router(content.router, prefix="/api", tags=["content"])
app.include_router(revision.router, prefix="/api", tags=["revision"])
app.include_router(workbook.router, prefix="/api", tags=["workbook"])
app.include_router(pdf_export.router, prefix="/api", tags=["pdf"])
app.include_router(jobs.router, prefix="/api", tags=["jobs"])
app.include_router(question_papers.router, prefix="/api", tags=["question-papers"])
app.include_router(settings_router.router, prefix="/api", tags=["settings"])


@app.get("/")
async def root():
    return {
        "message": "GradePath API",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}

