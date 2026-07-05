import logging
from typing import Optional, List, Dict, Any
from google import genai
from google.genai import types
from google.genai.errors import APIError
from backend.app.config import GEMINI_API_KEY

logger = logging.getLogger("base_agent")

class BaseAgent:
    def __init__(self, name: str, system_instruction: str, model: str = "gemini-2.5-flash"):
        self.name = name
        self.system_instruction = system_instruction
        self.model = model

    def get_client(self) -> Optional[genai.Client]:
        """Initializes and returns the Gemini client if API key is set."""
        if not GEMINI_API_KEY:
            logger.warning(f"[{self.name}] GEMINI_API_KEY is not configured.")
            return None
        try:
            return genai.Client(api_key=GEMINI_API_KEY)
        except Exception as e:
            logger.error(f"[{self.name}] Failed to initialize Gemini Client: {e}")
            return None

    def execute(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Executes a text query against the agent with context."""
        client = self.get_client()
        if not client:
            return self._fallback_response(prompt, context)

        # Build combined context prompt if provided
        final_prompt = prompt
        if context:
            context_str = "\n".join([f"- {k}: {v}" for k, v in context.items()])
            final_prompt = f"Context Information:\n{context_str}\n\nUser Query:\n{prompt}"

        try:
            config = types.GenerateContentConfig(
                system_instruction=self.system_instruction,
                temperature=0.2,
            )
            response = client.models.generate_content(
                model=self.model,
                contents=final_prompt,
                config=config
            )
            return response.text if response.text else "No response generated."
        except APIError as e:
            logger.error(f"[{self.name}] Gemini API Error: {e}")
            return f"Error running agent {self.name}: {e.message}"
        except Exception as e:
            logger.error(f"[{self.name}] Unexpected error: {e}")
            return f"Error executing {self.name}: {str(e)}"

    def execute_multimodal(self, prompt: str, image_bytes: bytes, mime_type: str) -> str:
        """Executes a multimodal query with an image (e.g. for Disease Detection)."""
        client = self.get_client()
        if not client:
            return "Gemini API key is required to analyze images. Please add your API key in settings."

        try:
            config = types.GenerateContentConfig(
                system_instruction=self.system_instruction,
                temperature=0.2,
            )
            
            # Prepare image part using types.Part
            image_part = types.Part.from_bytes(
                data=image_bytes,
                mime_type=mime_type
            )
            
            response = client.models.generate_content(
                model=self.model,
                contents=[prompt, image_part],
                config=config
            )
            return response.text if response.text else "No response generated."
        except APIError as e:
            logger.error(f"[{self.name}] Gemini API Error: {e}")
            return f"Error running multimodal agent {self.name}: {e.message}"
        except Exception as e:
            logger.error(f"[{self.name}] Unexpected error: {e}")
            return f"Error executing multimodal {self.name}: {str(e)}"

    def _fallback_response(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Generates a structured mock response if Gemini API key is missing."""
        return (
            f"⚠️ [{self.name}] running in Mock/Offline mode (No Gemini API Key configured).\n"
            f"Please set your GEMINI_API_KEY in the settings page to enable full AI agent generation.\n"
            f"Received Prompt: '{prompt}'\n"
            f"Context: {context if context else 'None'}"
        )
