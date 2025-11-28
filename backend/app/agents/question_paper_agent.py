import logging
from datetime import datetime
from typing import List, Optional
from urllib.parse import quote_plus
from sqlalchemy.orm import Session

from app.models.question_papers import (
    QuestionPaper,
    QuestionPaperRequest,
    QuestionPaperResponse,
)
from app.tools.web_search_tool import WebSearchTool
from app.utils.adk_setup import create_openai_model, is_adk_available
from app.config import settings

logger = logging.getLogger(__name__)


class QuestionPaperAgent:
    """
    Agent responsible for discovering last 5 years of previous-question papers.
    Relies on the Browserbase-powered WebSearchTool to surface authoritative links.
    """

    def __init__(self, db: Optional[Session] = None):
        self.db = db
        self.web_search_tool = WebSearchTool(db=db)
        self.model = None
        self.instruction = (
            "You are a research assistant specialized in Indian school exams. "
            "Given a question paper link, generate a concise, trustworthy summary."
        )
        self.max_years = 5

        if is_adk_available() and settings.adk_enabled:
            self.model = create_openai_model()
        else:
            logger.warning(
                "ADK disabled or unavailable. QuestionPaperAgent will rely on raw web search results."
            )

    async def fetch_question_papers(
        self, request: QuestionPaperRequest
    ) -> QuestionPaperResponse:
        """
        Collect question papers for the last N years by combining web search signals.
        """
        current_year = datetime.utcnow().year
        papers: List[QuestionPaper] = []

        for year in range(current_year, current_year - self.max_years, -1):
            search_results = self.web_search_tool.search_question_papers(
                board=request.board,
                grade=request.grade,
                subject=request.subject,
                year=year,
            )

            if search_results:
                top_result = search_results[0]
                if self.model and not top_result.get("snippet"):
                    summary = await self._summarize_result(request, year, top_result)
                    if summary:
                        top_result["snippet"] = summary
                paper = self._convert_result_to_paper(year, request, top_result)
            else:
                paper = self._create_placeholder_paper(year, request)

            papers.append(paper)

        return QuestionPaperResponse(
            board=request.board,
            grade=request.grade,
            subject=request.subject,
            papers=papers,
        )

    def _convert_result_to_paper(
        self, year: int, request: QuestionPaperRequest, result: dict
    ) -> QuestionPaper:
        download_url = (
            result.get("url")
            or result.get("href")
            or self._build_search_url(request, year)
        )
        title = result.get("title") or (
            f"{request.board} Grade {request.grade} {request.subject} Question Paper {year}"
        )

        snippet = result.get("snippet") or result.get("body")
        source = result.get("source") or download_url

        return QuestionPaper(
            year=year,
            title=title,
            download_url=download_url,
            snippet=snippet,
            source=source,
        )

    def _create_placeholder_paper(
        self, year: int, request: QuestionPaperRequest
    ) -> QuestionPaper:
        """
        When direct links are not found, provide a curated search link pointing
        to the official query so the user can retrieve it manually.
        """
        query_url = self._build_search_url(request, year)
        title = (
            f"{request.board} Grade {request.grade} "
            f"{request.subject} Question Paper {year}"
        )
        snippet = (
            "Direct download link not auto-discovered. Use this curated search "
            "query to access the official paper manually."
        )

        return QuestionPaper(
            year=year,
            title=title,
            download_url=query_url,
            snippet=snippet,
            source="Curated Search",
        )

    def _build_search_url(self, request: QuestionPaperRequest, year: int) -> str:
        query = quote_plus(
            f"{request.board} grade {request.grade} {request.subject} {year} question paper pdf"
        )
        return f"https://www.google.com/search?q={query}"

    async def _summarize_result(
        self, request: QuestionPaperRequest, year: int, result: dict
    ) -> str:
        """
        Use the ADK/OpenAI model to produce a short, human-friendly summary of the result.
        """
        if not self.model:
            return ""

        from google.adk.models.llm_request import LlmRequest

        url = result.get("url") or result.get("href") or ""
        title = result.get("title") or "Question Paper"
        prompt = f"""
        {self.instruction}

        Board: {request.board}
        Grade: {request.grade}
        Subject: {request.subject}
        Year: {year}
        Title: {title}
        URL: {url}

        Respond with 1-2 sentences (max 300 characters) describing what the learner will get.
        """

        llm_request = LlmRequest(
            contents=[{"role": "user", "parts": [{"text": prompt.strip()}]}],
            config={"tools": []},
        )

        summary = ""
        async for chunk in self.model.generate_content_async(llm_request, stream=False):
            if hasattr(chunk, "text") and chunk.text:
                summary += chunk.text
            elif hasattr(chunk, "content") and chunk.content:
                content = chunk.content
                if isinstance(content, str):
                    summary += content
                elif hasattr(content, "parts"):
                    for part in content.parts:
                        if hasattr(part, "text") and part.text:
                            summary += part.text
            elif isinstance(chunk, str):
                summary += chunk

        return summary.strip()


