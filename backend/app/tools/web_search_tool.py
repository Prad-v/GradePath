"""
Web Search Tool for ADK Agents
Provides web search capability for syllabus retrieval using DuckDuckGo.
"""
import logging
from typing import List, Dict, Optional
from app.config import settings

logger = logging.getLogger(__name__)

# Try to import DuckDuckGo search
try:
    from duckduckgo_search import DDGS
    DDG_AVAILABLE = True
except ImportError:
    logger.warning("DuckDuckGo search not available. Install with: pip install duckduckgo-search")
    DDG_AVAILABLE = False
    DDGS = None

# Try to import ADK tool base
try:
    from google.adk.tools import Tool
    ADK_TOOLS_AVAILABLE = True
except ImportError:
    # Fallback: create a simple tool class
    ADK_TOOLS_AVAILABLE = False
    class Tool:
        def __init__(self, name, description, func):
            self.name = name
            self.description = description
            self.func = func


class WebSearchTool:
    """
    ADK-compatible web search tool for searching syllabus information.
    """

    def __init__(self):
        self.ddg = None
        if DDG_AVAILABLE:
            try:
                self.ddg = DDGS()
            except Exception as e:
                logger.error(f"Error initializing DuckDuckGo search: {str(e)}")

    def search_syllabus(
        self, board: str, grade: int, subject: str, max_results: int = 5
    ) -> List[Dict[str, str]]:
        """
        Search for syllabus information based on board, grade, and subject.
        
        Args:
            board: Curriculum board (CBSE, ICSE, IGCSE)
            grade: Grade level (1-12)
            subject: Subject name
            max_results: Maximum number of search results to return
        
        Returns:
            List of search results with title, snippet, and URL
        """
        if not self.ddg:
            logger.warning("DuckDuckGo search not available")
            return []

        try:
            # Build search query
            query = f"{board} grade {grade} {subject} syllabus curriculum"
            
            logger.info(f"Searching web for: {query}")
            
            # Perform search
            results = []
            search_results = self.ddg.text(
                query,
                max_results=max_results,
                region="in-en",  # India region, English
            )
            
            for result in search_results:
                results.append({
                    "title": result.get("title", ""),
                    "snippet": result.get("body", ""),
                    "url": result.get("href", ""),
                })
            
            logger.info(f"Found {len(results)} search results")
            return results
            
        except Exception as e:
            logger.error(f"Error performing web search: {str(e)}")
            return []

    def search_question_papers(
        self,
        board: str,
        grade: int,
        subject: str,
        year: int,
        max_results: int = 3,
    ) -> List[Dict[str, str]]:
        """
        Search for previous year question papers.
        """
        if not self.ddg:
            logger.warning("DuckDuckGo search not available")
            return []

        try:
            query = (
                f"{board} grade {grade} {subject} question paper {year} pdf download"
            )
            logger.info(f"Searching web for question papers: {query}")

            results = []
            search_results = self.ddg.text(
                query,
                max_results=max_results,
                region="in-en",
            )

            for result in search_results:
                results.append(
                    {
                        "title": result.get("title", ""),
                        "snippet": result.get("body", ""),
                        "url": result.get("href", ""),
                        "source": result.get("source", ""),
                    }
                )

            return results
        except Exception as e:
            logger.error(f"Error performing question paper search: {str(e)}")
            return []

    def get_adk_tool(self) -> Optional[Tool]:
        """
        Create an ADK-compatible tool instance.
        
        Returns:
            ADK Tool instance or None if ADK tools not available
        """
        if not ADK_TOOLS_AVAILABLE:
            logger.warning("ADK tools not available")
            return None

        def search_function(board: str, grade: int, subject: str, max_results: int = 5) -> str:
            """
            Search for syllabus information.
            
            Args:
                board: Curriculum board
                grade: Grade level
                subject: Subject name
                max_results: Maximum results
            
            Returns:
                JSON string of search results
            """
            results = self.search_syllabus(board, grade, subject, max_results)
            import json
            return json.dumps(results, indent=2)

        tool = Tool(
            name="web_search_syllabus",
            description="Search the web for syllabus information based on board, grade, and subject. "
                       "Returns structured search results with titles, snippets, and URLs.",
            func=search_function,
        )
        
        return tool

