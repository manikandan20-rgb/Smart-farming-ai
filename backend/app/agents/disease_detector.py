import logging
from typing import Optional, Dict, Any
from backend.app.agents.base import BaseAgent

logger = logging.getLogger("disease_detector")

class DiseaseDetectionAgent(BaseAgent):
    def __init__(self):
        system_instruction = (
            "You are the Crop Disease Detection Agent. "
            "Your task is to analyze details of crop symptoms and plant leaf images to identify potential plant diseases. "
            "Structure your output exactly as follows:\n\n"
            "1. DIAGNOSIS: Likely disease name(s) and scientific name if applicable.\n"
            "2. SEVERITY LEVEL: Categorize as Mild, Moderate, or Severe based on symptoms.\n"
            "3. ACTIONABLE TREATMENT PLAN: Split into:\n"
            "   - Organic/Biological Treatments (safe, eco-friendly first steps)\n"
            "   - Chemical Treatments (fungicides/pesticides with precise instructions if severity is high)\n"
            "4. PREVENTION TIPS: Actions to prevent re-infection in future cycles (crop rotation, watering adjustments, etc.).\n"
            "5. DISCLAIMER: Remind the farmer that this is an AI suggestion and they should consult a local extension agent if unsure."
        )
        super().__init__(name="Disease Detection Agent", system_instruction=system_instruction)

    def analyze_disease(self, symptoms: str, image_bytes: Optional[bytes] = None, mime_type: Optional[str] = None) -> str:
        """Helper to run either textual or multimodal image disease detection."""
        if image_bytes and mime_type:
            logger.info("Running multimodal disease detection...")
            prompt = f"Identify the disease affecting this plant showing these symptoms: {symptoms}" if symptoms else "Identify the disease affecting this plant based on the image."
            return self.execute_multimodal(prompt, image_bytes, mime_type)
        else:
            logger.info("Running text-based disease detection...")
            return self.execute(symptoms)
