import logging
import asyncio
from typing import Optional
from sqlalchemy.orm import Session
from app.models.syllabus import SyllabusRequest, SyllabusResponse, Chapter, Concept
from app.config import settings
from app.utils.adk_setup import create_adk_agent, is_adk_available
from app.services.cache_service import cache_service
from app.services.syllabus_storage import syllabus_storage
from app.services.content_cache import content_cache
from app.models.db_models import AgentType
from app.tools.web_search_tool import WebSearchTool
import json

logger = logging.getLogger(__name__)


class SyllabusAgent:
    """
    Agent responsible for fetching and normalizing syllabus data.
    Uses Google ADK with OpenAI model and web search to synthesize syllabus information.
    Implements caching and supports uploaded syllabus files.
    """

    def __init__(self, db: Optional[Session] = None):
        self.agent = None
        self.model = None
        self.db = db
        self.web_search_tool = WebSearchTool(db=db)
        
        if is_adk_available() and settings.adk_enabled:
            from app.utils.adk_setup import create_openai_model
            from google.adk.models.llm_request import LlmRequest
            
            self.model = create_openai_model()
            self.instruction = """You are a syllabus expert specializing in educational curricula.
            You have access to web search tools to find official syllabus information.
            Your task is to search for and generate structured syllabus data in JSON format based on board, grade, and subject.
            Use web search to find official or reputable syllabus sources, then synthesize the information.
            Always return valid JSON with the exact structure requested.
            Ensure syllabus content is appropriate for the specified grade level."""
        else:
            logger.warning("ADK not available or disabled. SyllabusAgent will raise errors.")

    async def fetch_syllabus(
        self, request: SyllabusRequest, force_llm: bool = False
    ) -> SyllabusResponse:
        """
        Fetch and normalize syllabus for the given criteria.
        Flow: Check database cache → Check file cache → Check uploaded → Web search + LLM → Save to database
        """
        # Step 1: Check database cache first (if db available)
        if self.db and not force_llm:
            cached_data = content_cache.get_cached_content(
                self.db,
                AgentType.SYLLABUS,
                request.board,
                request.grade,
                request.subject,
            )
            if cached_data:
                logger.info(f"Database cache hit for {request.board} Grade {request.grade} {request.subject}")
                try:
                    return SyllabusResponse(**cached_data)
                except Exception as exc:
                    logger.warning(f"Failed to deserialize database cached syllabus: {exc}")
        
        # Step 2: Check file cache (fallback)
        if not force_llm:
            cached_syllabus = cache_service.get(request.board, request.grade, request.subject)
            if cached_syllabus:
                logger.info(f"File cache hit for {request.board} Grade {request.grade} {request.subject}")
                try:
                    if isinstance(cached_syllabus, SyllabusResponse):
                        return cached_syllabus
                    if isinstance(cached_syllabus, str):
                        cached_syllabus = json.loads(cached_syllabus)
                    return SyllabusResponse(**cached_syllabus)
                except Exception as exc:
                    logger.warning(f"Failed to deserialize cached syllabus: {exc}")

        # Step 2: Check for uploaded syllabus
        uploaded_syllabus = syllabus_storage.get_uploaded_syllabus(
            request.board, request.grade, request.subject
        )
        if uploaded_syllabus:
            logger.info(f"Using uploaded syllabus for {request.board} Grade {request.grade} {request.subject}")
            # Cache the uploaded syllabus
            cache_service.set(request.board, request.grade, request.subject, uploaded_syllabus)
            return uploaded_syllabus

        # Step 3: Use web search + LLM to generate syllabus
        if not self.model:
            raise RuntimeError(
                "ADK model not available. Cannot fetch syllabus. "
                "Please ensure ADK is installed and enabled, or upload a syllabus file."
            )

        try:
            from google.adk.models.llm_request import LlmRequest
            import traceback
            
            # Perform web search first to get context (not async)
            try:
                search_results = self.web_search_tool.search_syllabus(
                    request.board, request.grade, request.subject, max_results=5
                )
            except Exception as e:
                logger.warning(f"Web search failed, continuing without search results: {str(e)}")
                search_results = []
            
            # Build enhanced prompt with search results
            prompt = self._build_syllabus_prompt(request, search_results)
            
            # Create LlmRequest with system instruction and user prompt
            try:
                logger.debug(f"Creating LlmRequest with instruction length: {len(self.instruction)}, prompt length: {len(prompt)}")
                # Create request with config to avoid NoneType errors
                # ADK uses 'contents' not 'messages', and 'parts' for content
                full_prompt = f"{self.instruction}\n\n{prompt}"
                llm_request = LlmRequest(
                    contents=[
                        {"role": "user", "parts": [{"text": full_prompt}]}
                    ],
                    config={"tools": []}  # Initialize tools as empty list to avoid NoneType errors
                )
                # Ensure config.tools is set (in case it's still None)
                if llm_request.config and llm_request.config.tools is None:
                    llm_request.config.tools = []
                logger.debug(f"LlmRequest created successfully: {type(llm_request)}, contents count: {len(llm_request.contents)}, config: {llm_request.config}")
            except Exception as e:
                logger.error(f"Error creating LlmRequest: {str(e)}\n{traceback.format_exc()}")
                raise RuntimeError(f"Failed to create LLM request: {str(e)}")
            
            # Generate content using model directly with timeout
            response_content = ""
            try:
                async def _generate():
                    nonlocal response_content
                    logger.debug(f"Calling model.generate_content_async with model: {type(self.model)}")
                    async for response in self.model.generate_content_async(llm_request, stream=False):
                        # Log response structure for debugging
                        logger.debug(f"Response type: {type(response)}, dir: {[x for x in dir(response) if not x.startswith('_')][:10]}")
                        
                        # Extract text from LlmResponse - ADK responses have different structures
                        text_extracted = False
                        
                        # Try direct text attribute
                        if hasattr(response, 'text') and response.text:
                            response_content += response.text
                            text_extracted = True
                            logger.debug("Extracted from response.text")
                        
                        # Try content attribute
                        if not text_extracted and hasattr(response, 'content'):
                            content = response.content
                            if isinstance(content, str):
                                response_content += content
                                text_extracted = True
                                logger.debug("Extracted from response.content (str)")
                            elif hasattr(content, 'parts'):
                                # ADK Content object with parts
                                for part in content.parts:
                                    if hasattr(part, 'text') and part.text:
                                        response_content += part.text
                                        text_extracted = True
                                logger.debug("Extracted from response.content.parts")
                        
                        # Try parts directly on response
                        if not text_extracted and hasattr(response, 'parts'):
                            for part in response.parts:
                                if hasattr(part, 'text') and part.text:
                                    response_content += part.text
                                    text_extracted = True
                            logger.debug("Extracted from response.parts")
                        
                        # Try choices (OpenAI-style)
                        if not text_extracted and hasattr(response, 'choices') and response.choices:
                            for choice in response.choices:
                                if hasattr(choice, 'message') and hasattr(choice.message, 'content'):
                                    response_content += choice.message.content
                                    text_extracted = True
                            logger.debug("Extracted from response.choices")
                        
                        # Fallback: convert to string
                        if not text_extracted:
                            logger.warning(f"Could not extract text from response, using str(): {type(response)}")
                            response_content += str(response)
                
                # Apply timeout to the generation
                await asyncio.wait_for(_generate(), timeout=settings.adk_agent_timeout)
            except asyncio.TimeoutError:
                logger.error(f"LLM request timed out after {settings.adk_agent_timeout} seconds")
                raise RuntimeError(f"Syllabus generation timed out after {settings.adk_agent_timeout} seconds. Please try again.")
            except Exception as e:
                logger.error(f"Error in generate_content_async: {str(e)}\n{traceback.format_exc()}")
                raise
            
            content = response_content.strip()
            
            # Log the raw response for debugging
            logger.debug(f"Raw response from ADK (first 500 chars): {content[:500]}")
            
            # If content is empty, log warning
            if not content:
                logger.warning("Empty response from ADK model")
                raise RuntimeError("Received empty response from ADK model")
            
            # Try to extract JSON from response (might be wrapped in markdown code blocks)
            content_clean = content
            if "```json" in content:
                # Extract JSON from markdown code block
                start = content.find("```json") + 7
                end = content.find("```", start)
                if end > start:
                    content_clean = content[start:end].strip()
            elif "```" in content:
                # Extract from generic code block
                start = content.find("```") + 3
                end = content.find("```", start)
                if end > start:
                    content_clean = content[start:end].strip()
            
            # Parse JSON from response
            try:
                syllabus_data = json.loads(content_clean)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON. Content (first 1000 chars): {content_clean[:1000]}")
                logger.error(f"JSON decode error: {str(e)}")
                raise ValueError(f"Failed to parse syllabus response: {str(e)}")

            # Parse and structure the response
            chapters = []
            for ch_data in syllabus_data.get("chapters", []):
                concepts = [
                    Concept(
                        id=concept.get("id", ""),
                        title=concept.get("title", ""),
                        brief_description=concept.get("brief_description", ""),
                    )
                    for concept in ch_data.get("concepts", [])
                ]
                chapters.append(
                    Chapter(
                        id=ch_data.get("id", ""),
                        name=ch_data.get("name", ""),
                        order=ch_data.get("order", 0),
                        concepts=concepts,
                    )
                )

            syllabus_response = SyllabusResponse(
                board=request.board,
                grade=request.grade,
                subject=request.subject,
                chapters=chapters,
            )

            # Step 4: Save to database cache (if available)
            if self.db:
                content_cache.save_cached_content(
                    self.db,
                    AgentType.SYLLABUS,
                    syllabus_response,
                    request.board,
                    request.grade,
                    request.subject,
                )
            
            # Also save to file cache (fallback)
            cache_service.set(request.board, request.grade, request.subject, syllabus_response)
            
            logger.info(f"Generated and cached syllabus for {request.board} Grade {request.grade} {request.subject}")
            return syllabus_response

        except json.JSONDecodeError as e:
            logger.error(f"Error parsing JSON response: {str(e)}")
            raise ValueError(f"Failed to parse syllabus response: {str(e)}")
        except Exception as e:
            logger.error(f"Error fetching syllabus: {str(e)}")
            raise RuntimeError(f"Failed to fetch syllabus: {str(e)}")

    def _build_syllabus_prompt(
        self, request: SyllabusRequest, search_results: list = None
    ) -> str:
        """Build prompt for ADK agent to generate syllabus."""
        search_context = ""
        if search_results:
            search_context = "\n\nWeb search results for reference:\n"
            for i, result in enumerate(search_results[:3], 1):
                search_context += f"{i}. {result.get('title', '')}\n"
                search_context += f"   {result.get('snippet', '')[:200]}...\n"
                search_context += f"   URL: {result.get('url', '')}\n\n"

        return f"""
        Generate a structured syllabus for:
        - Board: {request.board}
        - Grade: {request.grade}
        - Subject: {request.subject}
        {search_context}
        Return a JSON object with this structure:
        {{
            "chapters": [
                {{
                    "id": "chapter_1",
                    "name": "Chapter Name",
                    "order": 1,
                    "concepts": [
                        {{
                            "id": "concept_1",
                            "title": "Concept Title",
                            "brief_description": "Brief description of the concept"
                        }}
                    ]
                }}
            ]
        }}

        Include 5-8 chapters with 3-5 concepts each, appropriate for grade {request.grade} {request.subject}.
        Use the web search results as reference, but synthesize the information in your own words.
        Return ONLY valid JSON, no additional text.
        """
