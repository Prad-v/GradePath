import logging
from app.models.content import (
    ConceptContentRequest,
    ConceptContentResponse,
    Example,
    WorksheetQuestion,
)
from app.config import settings
from app.utils.adk_setup import create_adk_agent, is_adk_available
import json
import uuid

logger = logging.getLogger(__name__)


class ContentAgent:
    """
    Agent responsible for generating detailed educational content.
    Uses Google ADK with OpenAI model to create explanations, examples, real-life applications, and worksheets.
    """

    def __init__(self):
        self.model = None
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
        """
        try:
            if not self.model:
                raise RuntimeError(
                    "ADK model not available. Cannot generate content. "
                    "Please ensure ADK is installed and enabled."
                )

            from google.adk.models.llm_request import LlmRequest
            import traceback
            
            # Build prompt
            prompt = self._build_content_prompt(request)
            full_prompt = f"{self.instruction}\n\n{prompt}"
            
            # Create LlmRequest
            llm_request = LlmRequest(
                contents=[
                    {"role": "user", "parts": [{"text": full_prompt}]}
                ],
                config={"tools": []}
            )
            
            # Generate content using model directly
            response_content = ""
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
                content_data = json.loads(content)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON. Content (first 1000 chars): {content[:1000]}")
                raise ValueError(f"Failed to parse content response: {str(e)}")

            # Parse response
            examples = [
                Example(
                    problem=ex.get("problem", ""),
                    solution=ex.get("solution", []),
                    explanation=ex.get("explanation"),
                )
                for ex in content_data.get("examples", [])
            ]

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

    def _build_content_prompt(self, request: ConceptContentRequest) -> str:
        """Build prompt for ADK agent to generate content."""
        return f"""
        Generate educational content for:
        - Board: {request.board}
        - Grade: {request.grade}
        - Subject: {request.subject}
        - Concept ID: {request.concept_id}

        Return a JSON object with this structure:
        {{
            "explanation": "Age-appropriate, kid-friendly explanation (1-3 screens of text)",
            "examples": [
                {{
                    "problem": "Example problem statement",
                    "solution": ["Step 1", "Step 2", "Step 3"],
                    "explanation": "Why this solution works"
                }}
            ],
            "real_life_uses": [
                "Real-life application 1",
                "Real-life application 2"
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

        Generate at least 10 worksheet questions with a mix of difficulties and types.
        Make content appropriate for grade {request.grade} students.
        Return ONLY valid JSON, no additional text.
        """
