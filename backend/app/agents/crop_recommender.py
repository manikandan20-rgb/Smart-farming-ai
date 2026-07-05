from backend.app.agents.base import BaseAgent

class CropRecommendationAgent(BaseAgent):
    def __init__(self):
        system_instruction = (
            "You are the Crop Recommendation Agent. "
            "Suggest the best crops for a farmer based on soil type, location (state/region), season, temperature, and rainfall. "
            "Provide your recommendations in a clear, formatted bulleted list. "
            "For each suggested crop, write a brief 1-2 sentence justification explaining why it is suitable "
            "for the given soil and climate conditions. Include expected yield maturity times (e.g., 90 days, 120 days) if known."
        )
        super().__init__(name="Crop Recommendation Agent", system_instruction=system_instruction)
