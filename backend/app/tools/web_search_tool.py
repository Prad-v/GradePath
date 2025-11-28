"""
Web Search Tool for ADK Agents
Provides Browserbase MCP-powered web search for syllabus and question paper retrieval.
Still supports user-provided priority links that are parsed and prioritized.
"""
import logging
from typing import List, Dict, Optional, Any
from sqlalchemy.orm import Session
from app.models.db_models import AgentType
from app.services.web_parser import web_parser
from app.services.browserbase_search import browserbase_search_service

logger = logging.getLogger(__name__)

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
    Prioritizes ICSE sources (cisceboard.org, selfstudys.com) when board is ICSE.
    """

    # Priority sources for ICSE board
    ICSE_PRIORITY_SOURCES = [
        "cisceboard.org",
        "selfstudys.com",
    ]

    def __init__(self, db: Optional[Session] = None):
        self.db = db
        self.browserbase_search = browserbase_search_service
    
    def load_priority_links(
        self, 
        agent_type: AgentType, 
        board: Optional[str] = None,
        grade: Optional[int] = None,
        subject: Optional[str] = None
    ) -> List[str]:
        """
        Load user-provided priority links from database for an agent type.
        Filters by board/grade/subject if provided, with fallback to global links.
        
        Args:
            agent_type: Type of agent (syllabus, question_papers, etc.)
            board: Optional board name to filter by
            grade: Optional grade level to filter by
            subject: Optional subject name to filter by
            
        Returns:
            List of priority URLs ordered by priority_order (specific links first, then global)
        """
        if not self.db:
            return []
        
        try:
            from app.models.db_models import AgentPriorityLink
            from sqlalchemy import or_, and_
            
            # Build query for specific links (matching board/grade/subject)
            specific_filters = [AgentPriorityLink.agent_type == agent_type]
            if board:
                specific_filters.append(
                    or_(
                        AgentPriorityLink.board == board,
                        AgentPriorityLink.board.is_(None)
                    )
                )
            else:
                specific_filters.append(AgentPriorityLink.board.is_(None))
            
            if grade:
                specific_filters.append(
                    or_(
                        AgentPriorityLink.grade == grade,
                        AgentPriorityLink.grade.is_(None)
                    )
                )
            else:
                specific_filters.append(AgentPriorityLink.grade.is_(None))
            
            if subject:
                specific_filters.append(
                    or_(
                        AgentPriorityLink.subject == subject,
                        AgentPriorityLink.subject.is_(None)
                    )
                )
            else:
                specific_filters.append(AgentPriorityLink.subject.is_(None))
            
            # Get specific links (exact match)
            specific_links = self.db.query(AgentPriorityLink).filter(
                and_(
                    AgentPriorityLink.agent_type == agent_type,
                    AgentPriorityLink.board == board if board else AgentPriorityLink.board.is_(None),
                    AgentPriorityLink.grade == grade if grade else AgentPriorityLink.grade.is_(None),
                    AgentPriorityLink.subject == subject if subject else AgentPriorityLink.subject.is_(None),
                )
            ).order_by(AgentPriorityLink.priority_order).all()
            
            # Get global links (all null)
            global_links = self.db.query(AgentPriorityLink).filter(
                and_(
                    AgentPriorityLink.agent_type == agent_type,
                    AgentPriorityLink.board.is_(None),
                    AgentPriorityLink.grade.is_(None),
                    AgentPriorityLink.subject.is_(None),
                )
            ).order_by(AgentPriorityLink.priority_order).all()
            
            # Combine: specific first, then global
            all_links = specific_links + global_links
            urls = [link.url for link in all_links]
            
            if urls:
                logger.info(f"Loaded {len(urls)} priority links for {agent_type} (board={board}, grade={grade}, subject={subject})")
            return urls
        except Exception as e:
            logger.error(f"Error loading priority links: {str(e)}")
            return []
    
    def parse_priority_links(
        self, agent_type: AgentType, board: str, grade: int, subject: str
    ) -> List[Dict[str, Any]]:
        """
        Parse user-provided priority links and return their FULL content (not truncated).
        
        Args:
            agent_type: Type of agent
            board: Curriculum board
            grade: Grade level
            subject: Subject name
            
        Returns:
            List of parsed content dictionaries with full text (not truncated)
        """
        priority_urls = self.load_priority_links(agent_type, board, grade, subject)
        if not priority_urls:
            return []
        
        logger.info(f"Parsing {len(priority_urls)} priority links for {agent_type}")
        parsed_results = web_parser.parse_priority_links(priority_urls, board, grade, subject)
        
        # Return full parsed content (not truncated snippets)
        full_content_results = []
        for parsed in parsed_results:
            if not parsed.get("error"):
                full_content_results.append({
                    "title": parsed.get("title", ""),
                    "text": parsed.get("text", ""),  # Full text, not truncated
                    "url": parsed.get("url", ""),
                    "source": "priority_link",
                })
                logger.info(f"Parsed priority link: {parsed.get('url')} ({len(parsed.get('text', ''))} chars)")
        
        return full_content_results
    
    def get_full_priority_content(
        self, agent_type: AgentType, board: str, grade: int, subject: str
    ) -> str:
        """
        Get aggregated full text content from all matching priority links.
        Useful for including in LLM prompts.
        
        Args:
            agent_type: Type of agent
            board: Curriculum board
            grade: Grade level
            subject: Subject name
            
        Returns:
            Aggregated text content from all priority links
        """
        parsed_links = self.parse_priority_links(agent_type, board, grade, subject)
        if not parsed_links:
            return ""
        
        aggregated_content = []
        for link in parsed_links:
            title = link.get("title", "")
            url = link.get("url", "")
            text = link.get("text", "")
            if text:
                aggregated_content.append(f"Source: {title} ({url})\n{text}\n")
        
        return "\n---\n".join(aggregated_content)
    
    def _prioritize_results(
        self, results: List[Dict[str, str]], board: str, user_priority_results: List[Dict[str, str]] = None
    ) -> List[Dict[str, str]]:
        """
        Prioritize search results with order: user links → ICSE defaults → other results.
        
        Args:
            results: List of search results from web search
            board: Curriculum board (CBSE, ICSE, IGCSE)
            user_priority_results: Results from parsed user-provided priority links
        
        Returns:
            Reordered list with prioritized sources first
        """
        # Start with user priority links (highest priority)
        prioritized = user_priority_results or []
        
        # Separate remaining results into ICSE priority and others
        icse_priority_results = []
        other_results = []
        
        for result in results:
            # Skip if already in user priority results
            if user_priority_results:
                if any(r.get("url") == result.get("url") for r in user_priority_results):
                    continue
            
            url = result.get("url", "").lower()
            is_icse_priority = (
                board.upper() == "ICSE" and
                any(priority_source.lower() in url for priority_source in self.ICSE_PRIORITY_SOURCES)
            )
            
            if is_icse_priority:
                icse_priority_results.append(result)
            else:
                other_results.append(result)
        
        # Combine: user links → ICSE defaults → others
        prioritized = prioritized + icse_priority_results + other_results
        
        if user_priority_results:
            logger.info(f"Prioritized {len(user_priority_results)} user-provided link(s)")
        if icse_priority_results:
            logger.info(
                f"Prioritized {len(icse_priority_results)} ICSE source(s) "
                f"({', '.join(self.ICSE_PRIORITY_SOURCES)})"
            )
        
        return prioritized

    def search_syllabus(
        self, board: str, grade: int, subject: str, max_results: int = 5
    ) -> List[Dict[str, str]]:
        """
        Search for syllabus information based on board, grade, and subject.
        Includes parsing of user-provided priority links.
        
        Args:
            board: Curriculum board (CBSE, ICSE, IGCSE)
            grade: Grade level (1-12)
            subject: Subject name
            max_results: Maximum number of search results to return
        
        Returns:
            List of search results with title, snippet, and URL (prioritized)
        """
        # Parse user-provided priority links first
        user_priority_results = []
        if self.db:
            try:
                user_priority_results = self.parse_priority_links(
                    AgentType.SYLLABUS, board, grade, subject
                )
            except Exception as e:
                logger.warning(f"Error parsing priority links: {str(e)}")
        
        results: List[Dict[str, Any]] = []
        if self.browserbase_search.enabled:
            query = f"{board} grade {grade} {subject} syllabus curriculum"
            try:
                results = self.browserbase_search.search_syllabus(
                    board=board,
                    grade=grade,
                    subject=subject,
                    query=query,
                    priority_links=user_priority_results,
                    max_results=max_results,
                )
            except Exception as exc:  # pragma: no cover - defensive log
                logger.warning(
                    "Browserbase syllabus search failed (%s). Falling back to priority links only.",
                    exc,
                )
        else:
            logger.warning(
                "Browserbase MCP search disabled or not configured. Returning priority links only."
            )

        prioritized_results = self._prioritize_results(
            results, board, user_priority_results
        )
        logger.info(
            "Returning %s syllabus search results for %s (includes priority links).",
            len(prioritized_results),
            board,
        )
        return prioritized_results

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
        Includes parsing of user-provided priority links.
        """
        # Parse user-provided priority links first
        user_priority_results = []
        if self.db:
            try:
                user_priority_results = self.parse_priority_links(
                    AgentType.QUESTION_PAPERS, board, grade, subject
                )
            except Exception as e:
                logger.warning(f"Error parsing priority links: {str(e)}")
        
        results: List[Dict[str, Any]] = []
        if self.browserbase_search.enabled:
            query = (
                f"{board} grade {grade} {subject} question paper {year} pdf download"
            )
            try:
                results = self.browserbase_search.search_question_papers(
                    board=board,
                    grade=grade,
                    subject=subject,
                    year=year,
                    query=query,
                    priority_links=user_priority_results,
                    max_results=max_results,
                )
            except Exception as exc:  # pragma: no cover
                logger.warning(
                    "Browserbase question-paper search failed (%s). Using priority links only.",
                    exc,
                )
        else:
            logger.warning(
                "Browserbase MCP search disabled or misconfigured. Returning question-paper priority links."
            )

        prioritized_results = self._prioritize_results(
            results, board, user_priority_results
        )
        logger.info(
            "Returning %s question paper search results for %s (includes priority links).",
            len(prioritized_results),
            board,
        )
        return prioritized_results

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

