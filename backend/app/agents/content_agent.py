import logging
import asyncio
from typing import Optional
from sqlalchemy.orm import Session
from app.models.content import (
    ConceptContentRequest,
    ConceptContentResponse,
    Example,
    WorksheetQuestion,
)
from app.config import settings
from app.utils.adk_setup import create_adk_agent, is_adk_available
from app.tools.web_search_tool import WebSearchTool
from app.models.db_models import AgentType
import json
import uuid

logger = logging.getLogger(__name__)


class ContentAgent:
    """
    Agent responsible for generating detailed educational content.
    Uses Google ADK with OpenAI model to create explanations, examples, real-life applications, and worksheets.
    Utilizes priority links to aggregate comprehensive content from multiple sources.
    """

    def __init__(self, db: Optional[Session] = None):
        self.model = None
        self.db = db
        self.web_search_tool = WebSearchTool(db=db)
        
        if is_adk_available() and settings.adk_enabled:
            from app.utils.adk_setup import create_openai_model
            
            self.model = create_openai_model()
            self.instruction = """You are an educational content expert specializing in creating age-appropriate, 
            kid-friendly educational materials for grades 1-12.
            Your task is to generate comprehensive educational content including explanations, examples, 
            real-life applications, and practice worksheets in JSON format.
            Always ensure content is appropriate for the specified grade level and curriculum board.
            Return ONLY valid JSON, no additional text."""
        else:
            logger.warning("ADK not available or disabled. ContentAgent will raise errors.")

    async def generate_content(
        self, request: ConceptContentRequest
    ) -> ConceptContentResponse:
        """
        Generate comprehensive content for a concept.
        Uses priority links to aggregate content from multiple sources.
        Implements batch generation for large responses.
        """
        try:
            if not self.model:
                raise RuntimeError(
                    "ADK model not available. Cannot generate content. "
                    "Please ensure ADK is installed and enabled."
                )

            # Fetch full parsed content from priority links
            priority_content = ""
            if self.db:
                try:
                    priority_content = self.web_search_tool.get_full_priority_content(
                        AgentType.CONTENT, request.board, request.grade, request.subject
                    )
                    if priority_content:
                        logger.info(f"Loaded priority link content ({len(priority_content)} chars) for content generation")
                except Exception as e:
                    logger.warning(f"Error loading priority links: {str(e)}")

            # Build prompt with priority content
            prompt = self._build_content_prompt(request, priority_content)
            full_prompt = f"{self.instruction}\n\n{prompt}"
            
            # Check if we need batch generation (rough estimate: >100k chars might be too large)
            # For now, we'll generate in one batch but structure the prompt to handle it
            # If needed, we can split into multiple batches later
            
            # Generate content using batch approach
            content_data = await self._generate_content_batch(full_prompt)
            
            # Parse response into structured format
            examples = [
                Example(
                    problem=ex.get("problem", ""),
                    solution=ex.get("solution", []),
                    explanation=ex.get("explanation"),
                )
                for ex in content_data.get("examples", [])
            ]
            
            basic_examples = [
                Example(
                    problem=ex.get("problem", ""),
                    solution=ex.get("solution", []),
                    explanation=ex.get("explanation"),
                )
                for ex in content_data.get("basic_examples", [])
            ]
            
            intermediate_examples = [
                Example(
                    problem=ex.get("problem", ""),
                    solution=ex.get("solution", []),
                    explanation=ex.get("explanation"),
                )
                for ex in content_data.get("intermediate_examples", [])
            ]
            
            advanced_examples = [
                Example(
                    problem=ex.get("problem", ""),
                    solution=ex.get("solution", []),
                    explanation=ex.get("explanation"),
                )
                for ex in content_data.get("advanced_examples", [])
            ]
            
            # Combine all examples for backward compatibility
            all_examples = examples + basic_examples + intermediate_examples + advanced_examples
            if not examples and all_examples:
                examples = all_examples

            worksheets = [
                WorksheetQuestion(
                    id=str(uuid.uuid4()),
                    text=q.get("text", ""),
                    difficulty=q.get("difficulty", "basic"),
                    type=q.get("type", "MCQ"),
                    expected_time=q.get("expected_time", 5),
                    answer_hint=q.get("answer_hint"),
                )
                for q in content_data.get("worksheets", [])
            ]

            return ConceptContentResponse(
                concept_id=request.concept_id,
                explanation=content_data.get("explanation", ""),
                examples=examples,
                basic_examples=basic_examples if basic_examples else None,
                intermediate_examples=intermediate_examples if intermediate_examples else None,
                advanced_examples=advanced_examples if advanced_examples else None,
                real_life_uses=content_data.get("real_life_uses", []),
                worksheets=worksheets,
                estimated_time=content_data.get("estimated_time", 30),
            )
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing JSON response: {str(e)}")
            raise ValueError(f"Failed to parse content response: {str(e)}")
        except Exception as e:
            logger.error(f"Error generating content: {str(e)}")
            raise RuntimeError(f"Failed to generate content: {str(e)}")
    
    async def _generate_content_batch(self, full_prompt: str) -> dict:
        """
        Generate content using batch approach if needed.
        For now, generates in one batch but can be extended to split into multiple batches.
        """
        from google.adk.models.llm_request import LlmRequest
        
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
            raise RuntimeError(f"Content generation timed out after {settings.adk_agent_timeout} seconds. Please try again.")
        
        content = response_content.strip()
        
        # Try to extract JSON from markdown code blocks if present
        if "```json" in content:
            start = content.find("```json") + 7
            end = content.find("```", start)
            if end > start:
                content = content[start:end].strip()
        elif "```" in content:
            # Check if it's a mermaid or other code block, skip it and look for JSON
            first_block_start = content.find("```")
            first_block_end = content.find("```", first_block_start + 3)
            if first_block_end > first_block_start:
                # Check if this is a mermaid block
                block_content = content[first_block_start:first_block_end + 3]
                if "mermaid" in block_content.lower():
                    # Skip mermaid block and look for JSON after it
                    remaining = content[first_block_end + 3:].strip()
                    if "```json" in remaining:
                        start = remaining.find("```json") + 7
                        end = remaining.find("```", start)
                        if end > start:
                            content = remaining[start:end].strip()
                    elif remaining.startswith("{"):
                        # JSON might start right after mermaid block
                        content = remaining
                    else:
                        # Try to find JSON object in remaining content
                        json_start = remaining.find("{")
                        if json_start >= 0:
                            content = remaining[json_start:]
                            # Find matching closing brace
                            brace_count = 0
                            for i, char in enumerate(content):
                                if char == '{':
                                    brace_count += 1
                                elif char == '}':
                                    brace_count -= 1
                                    if brace_count == 0:
                                        content = content[:i+1]
                                        break
                else:
                    # Not mermaid, extract this block
                    content = content[first_block_start + 3:first_block_end].strip()
        
        # If content doesn't start with {, try to find JSON object in it
        if not content.startswith("{"):
            json_start = content.find("{")
            if json_start >= 0:
                content = content[json_start:]
                # Find matching closing brace
                brace_count = 0
                for i, char in enumerate(content):
                    if char == '{':
                        brace_count += 1
                    elif char == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            content = content[:i+1]
                            break
        
        # Parse JSON from response
        try:
            content_data = json.loads(content)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON. Content (first 1000 chars): {content[:1000]}")
            logger.error(f"Full response (first 2000 chars): {response_content[:2000]}")
            # Try to extract JSON more aggressively
            # Look for the first { and last } that form a complete JSON object
            json_start = response_content.find("{")
            if json_start >= 0:
                # Find the last } that closes the root object
                brace_count = 0
                json_end = -1
                for i in range(json_start, len(response_content)):
                    if response_content[i] == '{':
                        brace_count += 1
                    elif response_content[i] == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            json_end = i + 1
                            break
                
                if json_end > json_start:
                    try:
                        content_data = json.loads(response_content[json_start:json_end])
                        logger.info("Successfully extracted JSON from response after aggressive parsing")
                    except json.JSONDecodeError:
                        raise ValueError(f"Failed to parse content response: {str(e)}")
                else:
                    raise ValueError(f"Failed to parse content response: {str(e)}")
            else:
                raise ValueError(f"Failed to parse content response: No JSON found in response. {str(e)}")
        
        return content_data

    def _build_content_prompt(self, request: ConceptContentRequest, priority_content: str = "") -> str:
        """Build prompt for ADK agent to generate content with priority link information."""
        priority_section = ""
        if priority_content:
            priority_section = f"""
        
        PRIORITY LINK SOURCES (Use this detailed information extensively):
        {priority_content}
        
        IMPORTANT: You MUST use the information from the priority link sources above to create very elaborate and detailed content.
        Aggregate concepts, examples, and explanations from all the priority link sources.
        Ensure your content is comprehensive and covers all concepts mentioned in the priority links.
        """
        
        return f"""
        Generate VERY ELABORATE and COMPREHENSIVE educational content for:
        - Board: {request.board}
        - Grade: {request.grade}
        - Subject: {request.subject}
        - Concept ID: {request.concept_id}
        {priority_section}
        
        Return a JSON object with this structure:
        {{
            "explanation": "VERY ELABORATE, detailed explanation (minimum 5-10 screens of text). Include Mermaid diagrams using ```mermaid code blocks for visual representations. The explanation should be comprehensive, covering all aspects of the concept, with step-by-step breakdowns, visual aids, and detailed descriptions. Aggregate information from all priority link sources.",
            "examples": [
                {{
                    "problem": "Example problem statement",
                    "solution": ["Step 1", "Step 2", "Step 3"],
                    "explanation": "Why this solution works"
                }}
            ],
            "basic_examples": [
                {{
                    "problem": "Basic level example problem",
                    "solution": ["Step 1", "Step 2"],
                    "explanation": "Explanation for basic level"
                }}
            ],
            "intermediate_examples": [
                {{
                    "problem": "Intermediate level example problem",
                    "solution": ["Step 1", "Step 2", "Step 3"],
                    "explanation": "Explanation for intermediate level"
                }}
            ],
            "advanced_examples": [
                {{
                    "problem": "Advanced level example problem",
                    "solution": ["Step 1", "Step 2", "Step 3", "Step 4"],
                    "explanation": "Explanation for advanced level"
                }}
            ],
            "real_life_uses": [
                "Real-life application 1 with detailed explanation",
                "Real-life application 2 with detailed explanation"
            ],
            "worksheets": [
                {{
                    "text": "Question text",
                    "difficulty": "basic|medium|advanced",
                    "type": "MCQ|short_answer|numerical|reasoning",
                    "expected_time": 5,
                    "answer_hint": "Optional hint"
                }}
            ],
            "estimated_time": 30
        }}

        REQUIREMENTS:
        1. Generate MINIMUM 100 examples total:
           - At least 30 basic_examples (simple, foundational problems)
           - At least 40 intermediate_examples (moderate complexity)
           - At least 30 advanced_examples (challenging problems)
        2. Include Mermaid diagrams in the explanation STRING FIELD using ```mermaid code blocks for:
           - Concept visualization
           - Process flows
           - Relationships between concepts
           - Step-by-step procedures
           CRITICAL: Mermaid diagrams must be INSIDE the "explanation" field value as markdown text, NOT as separate code blocks outside the JSON.
           The explanation field should contain markdown with embedded ```mermaid code blocks.
        3. Make the explanation VERY ELABORATE and DETAILED:
           - Cover all aspects of the concept
           - Include multiple perspectives
           - Provide comprehensive step-by-step breakdowns
           - Aggregate information from all priority link sources
           - Include visual descriptions and analogies
        4. Generate at least 20 worksheet questions with a mix of difficulties and types
        5. Ensure all content is appropriate for grade {request.grade} students
        6. Use information from priority link sources extensively - don't just summarize, but elaborate and expand on the concepts
        
        CRITICAL FORMATTING REQUIREMENTS:
        - You MUST return ONLY a valid JSON object starting with {{ and ending with }}
        - Do NOT include any text, explanations, or code blocks BEFORE or AFTER the JSON
        - Do NOT return Mermaid diagrams as separate code blocks outside the JSON
        - Mermaid diagrams should be INSIDE the "explanation" field value as markdown
        - Your response must start with {{ and end with }} with no other characters
        - Example of correct format: {{"explanation": "Text with ```mermaid\\n...\\n```", "examples": [...]}}
        
        Return ONLY valid JSON, no additional text.
        """
