import logging
import asyncio
from typing import Optional
from sqlalchemy.orm import Session
from app.models.revision import RevisionCardRequest, RevisionCardResponse
from app.config import settings
from app.utils.adk_setup import create_adk_agent, is_adk_available
from app.tools.web_search_tool import WebSearchTool
from app.models.db_models import AgentType
import json

logger = logging.getLogger(__name__)


class RevisionAgent:
    """
    Agent responsible for generating revision tips and tricks.
    Uses Google ADK with OpenAI model to create quick revision notes, fast methods, and common mistakes.
    Utilizes priority links to aggregate comprehensive revision tips from multiple sources.
    """

    def __init__(self, db: Optional[Session] = None):
        self.model = None
        self.db = db
        self.web_search_tool = WebSearchTool(db=db)
        
        if is_adk_available() and settings.adk_enabled:
            from app.utils.adk_setup import create_openai_model
            
            self.model = create_openai_model()
            self.instruction = """You are a revision expert specializing in creating helpful, accurate revision tips 
            and tricks for students in grades 1-12.
            Your task is to generate revision cards with key ideas, fast methods, and common mistakes in JSON format.
            Always ensure tips are correct, curriculum-aligned, and appropriate for the specified grade level.
            Avoid unrealistic "always works" tricks. Return ONLY valid JSON, no additional text."""
        else:
            logger.warning("ADK not available or disabled. RevisionAgent will raise errors.")

    async def generate_revision_card(
        self, request: RevisionCardRequest
    ) -> RevisionCardResponse:
        """
        Generate revision card with tips and tricks.
        Uses priority links to aggregate comprehensive revision tips.
        """
        try:
            if not self.model:
                raise RuntimeError(
                    "ADK model not available. Cannot generate revision card. "
                    "Please ensure ADK is installed and enabled."
                )

            # Fetch full parsed content from priority links
            priority_content = ""
            if self.db:
                try:
                    priority_content = self.web_search_tool.get_full_priority_content(
                        AgentType.REVISION, request.board, request.grade, request.subject
                    )
                    if priority_content:
                        logger.info(f"Loaded priority link content ({len(priority_content)} chars) for revision generation")
                except Exception as e:
                    logger.warning(f"Error loading priority links: {str(e)}")

            from google.adk.models.llm_request import LlmRequest
            
            # Build prompt with priority content
            prompt = self._build_revision_prompt(request, priority_content)
            full_prompt = f"{self.instruction}\n\n{prompt}"
            
            # Create LlmRequest
            llm_request = LlmRequest(
                contents=[
                    {"role": "user", "parts": [{"text": full_prompt}]}
                ],
                config={"tools": []}
            )
            
            # Generate content using model directly with timeout
            response_content = ""
            try:
                async def _generate():
                    nonlocal response_content
                    async for response in self.model.generate_content_async(llm_request, stream=False):
                        # Extract text from LlmResponse
                        if hasattr(response, 'text') and response.text:
                            response_content += response.text
                        elif hasattr(response, 'content'):
                            content = response.content
                            if isinstance(content, str):
                                response_content += content
                            elif hasattr(content, 'parts'):
                                for part in content.parts:
                                    if hasattr(part, 'text') and part.text:
                                        response_content += part.text
                        elif hasattr(response, 'parts'):
                            for part in response.parts:
                                if hasattr(part, 'text') and part.text:
                                    response_content += part.text
                        elif isinstance(response, str):
                            response_content += response
                        else:
                            response_content += str(response)
                
                # Apply timeout to the generation
                await asyncio.wait_for(_generate(), timeout=settings.adk_agent_timeout)
            except asyncio.TimeoutError:
                logger.error(f"LLM request timed out after {settings.adk_agent_timeout} seconds")
                raise RuntimeError(f"Revision card generation timed out after {settings.adk_agent_timeout} seconds. Please try again.")
            
            content = response_content.strip()
            
            # Try to extract JSON from markdown code blocks if present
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
            
            # Parse JSON from response
            try:
                revision_data = json.loads(content)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON. Content (first 1000 chars): {content[:1000]}")
                raise ValueError(f"Failed to parse revision card response: {str(e)}")

            return RevisionCardResponse(
                concept_id=request.concept_id,
                key_ideas=revision_data.get("key_ideas", []),
                fast_methods=revision_data.get("fast_methods", []),
                common_mistakes=revision_data.get("common_mistakes", []),
            )
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing JSON response: {str(e)}")
            raise ValueError(f"Failed to parse revision card response: {str(e)}")
        except Exception as e:
            logger.error(f"Error generating revision card: {str(e)}")
            raise RuntimeError(f"Failed to generate revision card: {str(e)}")

    def _build_revision_prompt(self, request: RevisionCardRequest, priority_content: str = "") -> str:
        """Build prompt for ADK agent to generate revision tips with priority link information."""
        priority_section = ""
        if priority_content:
            priority_section = f"""
        
        PRIORITY LINK SOURCES (Use this detailed information extensively):
        {priority_content}
        
        IMPORTANT: You MUST use the information from the priority link sources above to create very elaborate and detailed revision tips.
        Aggregate key ideas, fast methods, and common mistakes from all the priority link sources.
        Ensure your revision tips are comprehensive and cover all important concepts mentioned in the priority links.
        """
        
        return f"""
        Generate ELABORATE and COMPREHENSIVE revision tips and tricks for:
        - Board: {request.board}
        - Grade: {request.grade}
        - Subject: {request.subject}
        - Concept ID: {request.concept_id}
        {priority_section}
        
        Return a JSON object with this structure:
        {{
            "key_ideas": [
                "Key idea 1 with detailed explanation",
                "Key idea 2 with detailed explanation"
            ],
            "fast_methods": [
                "Fast method or shortcut 1 with step-by-step explanation",
                "Fast method or shortcut 2 with step-by-step explanation"
            ],
            "common_mistakes": [
                "Common mistake to avoid 1 with explanation of why it's wrong and how to avoid it",
                "Common mistake to avoid 2 with explanation of why it's wrong and how to avoid it"
            ]
        }}

        REQUIREMENTS:
        1. Generate at least 10-15 key ideas, 8-10 fast methods, and 8-10 common mistakes
        2. Make each tip ELABORATE with detailed explanations
        3. Use information from priority link sources extensively
        4. Ensure tips are correct, curriculum-aligned, and appropriate for grade {request.grade}
        5. Avoid unrealistic "always works" tricks
        6. Aggregate concepts from all priority link sources
        
        Return ONLY valid JSON, no additional text.
        """
