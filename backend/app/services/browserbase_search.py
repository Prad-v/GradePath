import json
import logging
from typing import Any, Dict, List, Optional, Sequence

from app.clients.browserbase_mcp_client import (
    BrowserbaseMcpClientError,
    browserbase_mcp_client,
)
from app.config import settings

logger = logging.getLogger(__name__)

ICSE_DEFAULT_DOMAINS = [
    "https://cisceboard.org/publications.html",
    "https://www.selfstudys.com/",
]


class BrowserbaseSearchService:
    """
    High-level helper that uses the Browserbase MCP agent tool to gather curated search results.
    """

    def __init__(self) -> None:
        self._client = browserbase_mcp_client

    @property
    def enabled(self) -> bool:
        return settings.web_search_enabled and self._client.available

    def search_syllabus(
        self,
        board: str,
        grade: int,
        subject: str,
        query: str,
        priority_links: Sequence[Dict[str, str]],
        max_results: int,
    ) -> List[Dict[str, Any]]:
        prompt = self._build_prompt(
            task="syllabus",
            board=board,
            grade=grade,
            subject=subject,
            year=None,
            query=query,
            priority_links=priority_links,
        )
        return self._execute(prompt, max_results)

    def search_question_papers(
        self,
        board: str,
        grade: int,
        subject: str,
        year: int,
        query: str,
        priority_links: Sequence[Dict[str, str]],
        max_results: int,
    ) -> List[Dict[str, Any]]:
        prompt = self._build_prompt(
            task="question_papers",
            board=board,
            grade=grade,
            subject=subject,
            year=year,
            query=query,
            priority_links=priority_links,
        )
        return self._execute(prompt, max_results)

    def _execute(self, prompt: str, max_results: int) -> List[Dict[str, Any]]:
        if not self.enabled:
            return []

        try:
            raw_text = self._client.run_agent_prompt(prompt)
            payload = self._extract_json_payload(raw_text)
            if not payload:
                logger.warning("Browserbase MCP agent returned no JSON payload")
                return []

            results = payload.get("results", payload)
            if not isinstance(results, list):
                logger.warning(
                    "Unexpected Browserbase response shape: %s", type(results).__name__
                )
                return []

            normalized: List[Dict[str, Any]] = []
            for result in results[:max_results]:
                normalized.append(
                    {
                        "title": result.get("title") or result.get("name", ""),
                        "snippet": result.get("snippet") or result.get("summary", ""),
                        "url": result.get("url") or result.get("link", ""),
                        "source": result.get("source") or result.get("source_type", ""),
                        "contains_pdf": bool(result.get("contains_pdf")),
                    }
                )
            return [r for r in normalized if r.get("url")]
        except BrowserbaseMcpClientError as exc:
            logger.error("Browserbase MCP error: %s", exc)
        except Exception as exc:  # pragma: no cover - defensive
            logger.exception("Unexpected Browserbase search failure: %s", exc)
        return []

    def _build_prompt(
        self,
        task: str,
        board: str,
        grade: int,
        subject: str,
        query: str,
        priority_links: Sequence[Dict[str, str]],
        year: Optional[int],
    ) -> str:
        priority_section = "None provided."
        if priority_links:
            lines = []
            for idx, link in enumerate(priority_links, 1):
                lines.append(
                    f"{idx}. {link.get('title') or link.get('url')} → {link.get('url')}"
                )
            priority_section = "\n".join(lines)

        icse_hint = ""
        if board.upper() == "ICSE":
            icse_hint = (
                "\nIf the priority links are insufficient, prefer crawling "
                "https://cisceboard.org/publications.html and https://www.selfstudys.com/ "
                "before consulting other sources."
            )

        pdf_hint = (
            "If a page exposes downloadable PDFs, capture the direct download URL and set contains_pdf=true."
        )

        output_schema = """
Return ONLY strict minified JSON using this schema:
{
  "results": [
    {
      "title": "human friendly title",
      "url": "https://example.com/resource",
      "snippet": "2-3 sentence summary highlighting why this link is relevant",
      "source": "priority|official|other",
      "contains_pdf": true|false
    }
  ]
}
"""

        if task == "question_papers" and year is not None:
            task_instructions = (
                f"Locate an official or high-trust source where learners can download the {year} "
                f"{board} Grade {grade} {subject} question paper (PDF if available). "
                "Include at most one authoritative link per request."
            )
        else:
            task_instructions = (
                f"Collect authoritative syllabus references for {board} Grade {grade} {subject}. "
                "At least one result must come from an official board or well-known publisher."
            )

        return f"""
You operate a real browser via Browserbase MCP. Follow these rules:
- Visit the following user-priority links first (in order): 
{priority_section}
- Query to search when additional context is needed: "{query}".
- Keep tabs focused on the requested board/grade/subject (no unrelated browsing).
- {pdf_hint}
- Provide ample detail in snippets (minimum 2 sentences) so downstream LLMs can reason without revisiting the site.
{icse_hint}

Task:
{task_instructions}

{output_schema}
"""

    def _extract_json_payload(self, text: str) -> Optional[Dict[str, Any]]:
        if not text:
            return None

        content = text.strip()
        if "```json" in content:
            start = content.find("```json") + 7
            end = content.find("```", start)
            if end > start:
                content = content[start:end].strip()
        elif "```" in content:
            start = content.find("```") + 3
            end = content.find("```", start)
            if end > start:
                content = content[start:end].strip()

        for opening, closing in (("{", "}"), ("[", "]")):
            start_idx = content.find(opening)
            if start_idx == -1:
                continue
            balance = 0
            for idx in range(start_idx, len(content)):
                if content[idx] == opening:
                    balance += 1
                    if balance == 1 and opening == "[":
                        start_idx = idx
                elif content[idx] == closing:
                    balance -= 1
                    if balance == 0:
                        snippet = content[start_idx : idx + 1]
                        try:
                            data = json.loads(snippet)
                            if isinstance(data, dict):
                                return data
                            if isinstance(data, list):
                                return {"results": data}
                        except json.JSONDecodeError:
                            continue
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            logger.debug(
                "Unable to parse Browserbase MCP response as JSON. Raw text begins with: %s",
                content[:200],
            )
        return None


browserbase_search_service = BrowserbaseSearchService()

