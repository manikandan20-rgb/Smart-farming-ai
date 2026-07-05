import logging
from typing import Optional, Dict, Any
from backend.app.agents.base import BaseAgent
from backend.app.rag.vector_store import LocalVectorStore

logger = logging.getLogger("schemes_agent")

class GovernmentSchemeAgent(BaseAgent):
    def __init__(self, vector_store: LocalVectorStore):
        system_instruction = (
            "You are the Government Scheme Agent for Smart Farming. "
            "Your role is to guide farmers on relevant agricultural schemes, subsidies, and loans based on their profile. "
            "Use the matching schemes retrieved from the knowledge base (provided in the context) to recommend "
            "the most beneficial programs. Explain the scheme details, benefits, eligibility, and the step-by-step application process."
        )
        super().__init__(name="Government Scheme Agent", system_instruction=system_instruction)
        self.vector_store = vector_store

    def execute(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> str:
        # Search for relevant schemes from RAG vector store
        logger.info(f"Querying vector store for schemes: '{prompt}'")
        matches = self.vector_store.search(prompt, limit=3)
        
        # Format matching schemes into a context string
        schemes_context = ""
        if matches:
            for idx, match in enumerate(matches):
                schemes_context += (
                    f"\n--- MATCHED SCHEME {idx+1} ---\n"
                    f"Title: {match.get('title')}\n"
                    f"Description: {match.get('description')}\n"
                    f"Benefits: {match.get('benefits')}\n"
                    f"Eligibility: {match.get('eligibility')}\n"
                )
        else:
            schemes_context = "No specific matching government schemes found in the knowledge base."
            
        merged_context = context.copy() if context else {}
        merged_context["retrieved_schemes"] = schemes_context
        
        return super().execute(prompt, merged_context)
