import logging
from app.models.revision import RevisionCardRequest, RevisionCardResponse
from app.config import settings
from app.utils.adk_setup import create_adk_agent, is_adk_available
import json

logger = logging.getLogger(__name__)


class RevisionAgent:
    """
    Agent responsible for generating revision tips and tricks.
    Uses Google ADK with OpenAI model to create quick revision notes, fast methods, and common mistakes.
    """

    def __init__(self):
        self.model = None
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
        """
        try:
            if not self.model:
                raise RuntimeError(
                    "ADK model not available. Cannot generate revision card. "
                    "Please ensure ADK is installed and enabled."
                )

            from google.adk.models.llm_request import LlmRequest
            
            # Build prompt
            prompt = self._build_revision_prompt(request)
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

    def _build_revision_prompt(self, request: RevisionCardRequest) -> str:
        """Build prompt for ADK agent to generate revision tips."""
        return f"""
        Generate revision tips and tricks for:
        - Board: {request.board}
        - Grade: {request.grade}
        - Subject: {request.subject}
        - Concept ID: {request.concept_id}

        Return a JSON object with this structure:
        {{
            "key_ideas": [
                "Key idea 1",
                "Key idea 2"
            ],
            "fast_methods": [
                "Fast method or shortcut 1",
                "Fast method or shortcut 2"
            ],
            "common_mistakes": [
                "Common mistake to avoid 1",
                "Common mistake to avoid 2"
            ]
        }}

        Ensure tips are correct, curriculum-aligned, and appropriate for grade {request.grade}.
        Avoid unrealistic "always works" tricks.
        Return ONLY valid JSON, no additional text.
        """
