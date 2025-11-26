"""
ADK Model Provider Setup
Creates and configures Google ADK agents with OpenAI models via LiteLLM wrapper.
"""
import logging
import os
from typing import Optional
from app.config import settings

logger = logging.getLogger(__name__)

# Try to import ADK components
try:
    from google.adk.agents import LlmAgent
    from google.adk.models.lite_llm import LiteLlm
    ADK_AVAILABLE = True
except ImportError:
    logger.warning("Google ADK not available. Install with: pip install google-adk")
    ADK_AVAILABLE = False
    # Create placeholder classes for type hints
    LlmAgent = None
    LiteLlm = None


def create_openai_model(model_name: Optional[str] = None) -> Optional[LiteLlm]:
    """
    Create a LiteLLM wrapper for OpenAI model.
    
    Args:
        model_name: OpenAI model name (e.g., "gpt-4", "gpt-3.5-turbo")
                   Defaults to settings.openai_model
    
    Returns:
        LiteLlm instance configured with OpenAI, or None if ADK unavailable
    """
    if not ADK_AVAILABLE:
        logger.error("ADK not available. Cannot create OpenAI model wrapper.")
        return None
    
    model = model_name or settings.openai_model
    
    try:
        # Set OpenAI API key for LiteLLM
        os.environ["OPENAI_API_KEY"] = settings.openai_api_key
        
        # Create LiteLLM wrapper with OpenAI model
        openai_model = LiteLlm(
            model=f"openai/{model}",
            temperature=settings.openai_temperature,
        )
        
        logger.info(f"Created LiteLLM wrapper for OpenAI model: {model}")
        return openai_model
    except Exception as e:
        logger.error(f"Error creating OpenAI model wrapper: {str(e)}")
        return None


def create_adk_agent(
    name: str,
    instruction: str,
    model_name: Optional[str] = None,
    tools: Optional[list] = None,
) -> Optional[LlmAgent]:
    """
    Create an ADK LlmAgent with OpenAI model.
    
    Args:
        name: Agent name/identifier
        instruction: System instruction/prompt for the agent
        model_name: OpenAI model name (defaults to settings.openai_model)
        tools: Optional list of ADK tools for the agent
    
    Returns:
        LlmAgent instance, or None if ADK unavailable
    """
    if not ADK_AVAILABLE:
        logger.error("ADK not available. Cannot create agent.")
        return None
    
    model = create_openai_model(model_name)
    if not model:
        return None
    
    try:
        # Convert tools to list if needed
        tool_list = []
        if tools:
            for tool in tools:
                if hasattr(tool, 'get_adk_tool'):
                    # If tool has get_adk_tool method, use it
                    adk_tool = tool.get_adk_tool()
                    if adk_tool:
                        tool_list.append(adk_tool)
                elif tool is not None:
                    # Direct tool object
                    tool_list.append(tool)
        
        agent = LlmAgent(
            name=name,
            model=model,
            instruction=instruction,
            tools=tool_list,
        )
        
        logger.info(f"Created ADK agent: {name} with {len(tool_list)} tools")
        return agent
    except Exception as e:
        logger.error(f"Error creating ADK agent {name}: {str(e)}")
        return None


def is_adk_available() -> bool:
    """Check if Google ADK is available."""
    return ADK_AVAILABLE

