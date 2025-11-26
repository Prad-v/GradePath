import logging
import uuid
from typing import Dict, Optional
from app.models.syllabus import SyllabusRequest, SyllabusResponse
from app.models.content import ConceptContentRequest, ConceptContentResponse
from app.models.revision import RevisionCardRequest, RevisionCardResponse
from app.models.workbook import WorkbookRequest, WorkbookResponse
from app.models.question_papers import (
    QuestionPaperRequest,
    QuestionPaperResponse,
)
from app.models.job import JobStatus, JobStatusResponse
from app.agents.syllabus_agent import SyllabusAgent
from app.agents.content_agent import ContentAgent
from app.agents.revision_agent import RevisionAgent
from app.agents.workbook_agent import WorkbookAgent
from app.agents.question_paper_agent import QuestionPaperAgent

logger = logging.getLogger(__name__)


class EducationOrchestrator:
    """
    Root orchestrator that manages multi-agent workflow using Google ADK.
    Implements the 5-phase orchestration logic from the functional spec.
    
    All agents use Google ADK with OpenAI models via LiteLLM wrapper.
    The orchestrator coordinates agent execution and manages workflow state.
    """

    def __init__(self):
        # Initialize ADK-based agents (each uses OpenAI model via LiteLLM)
        self.syllabus_agent = SyllabusAgent()
        self.content_agent = ContentAgent()
        self.revision_agent = RevisionAgent()
        self.workbook_agent = WorkbookAgent()
        self.question_paper_agent = QuestionPaperAgent()
        self.jobs: Dict[str, JobStatusResponse] = {}

    async def get_syllabus(self, request: SyllabusRequest) -> SyllabusResponse:
        """
        Phase 1: Setup - Validate and create job
        Phase 2: Syllabus retrieval
        """
        job_id = str(uuid.uuid4())
        self.jobs[job_id] = JobStatusResponse(
            job_id=job_id,
            status=JobStatus.PROCESSING,
            progress=0,
            message="Fetching syllabus...",
        )

        try:
            # Phase 2: Syllabus retrieval
            syllabus = await self.syllabus_agent.fetch_syllabus(request)

            self.jobs[job_id] = JobStatusResponse(
                job_id=job_id,
                status=JobStatus.COMPLETED,
                progress=100,
                message="Syllabus retrieved successfully",
            )

            return syllabus
        except Exception as e:
            logger.error(f"Error in syllabus retrieval: {str(e)}")
            self.jobs[job_id] = JobStatusResponse(
                job_id=job_id,
                status=JobStatus.FAILED,
                progress=0,
                message=f"Error: {str(e)}",
            )
            raise

    async def get_concept_content(
        self, request: ConceptContentRequest
    ) -> ConceptContentResponse:
        """
        Phase 3: Parallel content generation
        """
        job_id = str(uuid.uuid4())
        self.jobs[job_id] = JobStatusResponse(
            job_id=job_id,
            status=JobStatus.PROCESSING,
            progress=0,
            message="Generating content...",
        )

        try:
            content = await self.content_agent.generate_content(request)

            self.jobs[job_id] = JobStatusResponse(
                job_id=job_id,
                status=JobStatus.COMPLETED,
                progress=100,
                message="Content generated successfully",
            )

            return content
        except Exception as e:
            logger.error(f"Error in content generation: {str(e)}")
            self.jobs[job_id] = JobStatusResponse(
                job_id=job_id,
                status=JobStatus.FAILED,
                progress=0,
                message=f"Error: {str(e)}",
            )
            raise

    async def get_revision_card(
        self, request: RevisionCardRequest
    ) -> RevisionCardResponse:
        """
        Phase 3: Parallel content generation (revision tips)
        """
        job_id = str(uuid.uuid4())
        self.jobs[job_id] = JobStatusResponse(
            job_id=job_id,
            status=JobStatus.PROCESSING,
            progress=0,
            message="Generating revision tips...",
        )

        try:
            revision_card = await self.revision_agent.generate_revision_card(request)

            self.jobs[job_id] = JobStatusResponse(
                job_id=job_id,
                status=JobStatus.COMPLETED,
                progress=100,
                message="Revision card generated successfully",
            )

            return revision_card
        except Exception as e:
            logger.error(f"Error in revision card generation: {str(e)}")
            self.jobs[job_id] = JobStatusResponse(
                job_id=job_id,
                status=JobStatus.FAILED,
                progress=0,
                message=f"Error: {str(e)}",
            )
            raise

    async def get_workbook(self, request: WorkbookRequest) -> WorkbookResponse:
        """
        Phase 3: Workbook generation
        """
        job_id = str(uuid.uuid4())
        self.jobs[job_id] = JobStatusResponse(
            job_id=job_id,
            status=JobStatus.PROCESSING,
            progress=0,
            message="Generating workbook...",
        )

        try:
            workbook = await self.workbook_agent.generate_workbook(request)

            self.jobs[job_id] = JobStatusResponse(
                job_id=job_id,
                status=JobStatus.COMPLETED,
                progress=100,
                message="Workbook generated successfully",
            )

            return workbook
        except Exception as e:
            logger.error(f"Error in workbook generation: {str(e)}")
            self.jobs[job_id] = JobStatusResponse(
                job_id=job_id,
                status=JobStatus.FAILED,
                progress=0,
                message=f"Error: {str(e)}",
            )
            raise

    async def get_question_papers(
        self, request: QuestionPaperRequest
    ) -> QuestionPaperResponse:
        """
        Retrieve last five years of previous-question papers using web search.
        """
        job_id = str(uuid.uuid4())
        self.jobs[job_id] = JobStatusResponse(
            job_id=job_id,
            status=JobStatus.PROCESSING,
            progress=0,
            message="Collecting previous question papers...",
        )

        try:
            papers = await self.question_paper_agent.fetch_question_papers(request)

            self.jobs[job_id] = JobStatusResponse(
                job_id=job_id,
                status=JobStatus.COMPLETED,
                progress=100,
                message="Question papers aggregated successfully",
            )

            return papers
        except Exception as e:
            logger.error(f"Error fetching question papers: {str(e)}")
            self.jobs[job_id] = JobStatusResponse(
                job_id=job_id,
                status=JobStatus.FAILED,
                progress=0,
                message=f"Error: {str(e)}",
            )
            raise

    async def get_job_status(self, job_id: str) -> Optional[JobStatusResponse]:
        """Get the status of a background job."""
        return self.jobs.get(job_id)

