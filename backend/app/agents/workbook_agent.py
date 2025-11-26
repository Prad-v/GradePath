import logging
from app.models.workbook import WorkbookRequest, WorkbookResponse, WorkbookQuestion
from app.config import settings
from app.utils.adk_setup import create_adk_agent, is_adk_available
import json
import uuid

logger = logging.getLogger(__name__)


class WorkbookAgent:
    """
    Agent responsible for generating structured workbooks.
    Uses Google ADK with OpenAI model to create questions organized by difficulty levels (Basic, Medium, Expert).
    """

    def __init__(self):
        self.model = None
        if is_adk_available() and settings.adk_enabled:
            from app.utils.adk_setup import create_openai_model
            
            self.model = create_openai_model()
            self.instruction = """You are a workbook generation expert specializing in creating structured practice questions 
            for students in grades 1-12.
            Your task is to generate workbooks with questions organized by difficulty levels (basic, medium, expert) 
            in JSON format.
            Always ensure questions are appropriate for the specified grade level and curriculum board.
            Vary numbers, context, and wording to avoid repetition. Return ONLY valid JSON, no additional text."""
        else:
            logger.warning("ADK not available or disabled. WorkbookAgent will raise errors.")

    async def generate_workbook(self, request: WorkbookRequest) -> WorkbookResponse:
        """
        Generate workbook with questions for the specified difficulty level.
        """
        try:
            if not self.model:
                raise RuntimeError(
                    "ADK model not available. Cannot generate workbook. "
                    "Please ensure ADK is installed and enabled."
                )

            from google.adk.models.llm_request import LlmRequest
            
            # Build prompt
            prompt = self._build_workbook_prompt(request)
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
                workbook_data = json.loads(content)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON. Content (first 1000 chars): {content[:1000]}")
                raise ValueError(f"Failed to parse workbook response: {str(e)}")

            questions = [
                WorkbookQuestion(
                    id=str(uuid.uuid4()),
                    concept_id=q.get("concept_id", ""),
                    chapter_id=q.get("chapter_id", ""),
                    text=q.get("text", ""),
                    difficulty=q.get("difficulty", request.difficulty),
                    expected_time=q.get("expected_time", 10),
                )
                for q in workbook_data.get("questions", [])
            ]

            return WorkbookResponse(
                id=str(uuid.uuid4()),
                board=request.board,
                grade=request.grade,
                subject=request.subject,
                difficulty_level=request.difficulty,
                chapters=workbook_data.get("chapters", []),
                questions=questions,
            )
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing JSON response: {str(e)}")
            raise ValueError(f"Failed to parse workbook response: {str(e)}")
        except Exception as e:
            logger.error(f"Error generating workbook: {str(e)}")
            raise RuntimeError(f"Failed to generate workbook: {str(e)}")

    def _build_workbook_prompt(self, request: WorkbookRequest) -> str:
        """Build prompt for ADK agent to generate workbook."""
        difficulty_guidance = {
            "basic": "Foundational questions directly applying definitions and formulas",
            "medium": "Multi-step problems and moderate word problems",
            "expert": "Challenging, exam-level questions with multi-concept integration",
        }

        return f"""
        Generate a workbook for:
        - Board: {request.board}
        - Grade: {request.grade}
        - Subject: {request.subject}
        - Difficulty: {request.difficulty}
        - Chapter Filter: {request.chapter_id or "All chapters"}

        Difficulty guidance: {difficulty_guidance.get(request.difficulty, "")}

        Return a JSON object with this structure:
        {{
            "chapters": ["chapter_id_1", "chapter_id_2"],
            "questions": [
                {{
                    "concept_id": "concept_id",
                    "chapter_id": "chapter_id",
                    "text": "Question text",
                    "difficulty": "{request.difficulty}",
                    "expected_time": 10
                }}
            ]
        }}

        Generate 15-20 questions appropriate for {request.difficulty} level, grade {request.grade}.
        Vary numbers, context, and wording to avoid repetition.
        Return ONLY valid JSON, no additional text.
        """
