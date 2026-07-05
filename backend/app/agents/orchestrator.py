import json
import re
import logging
from typing import Dict, Any, List, Optional
from google import genai
from google.genai import types
from backend.app.config import GEMINI_API_KEY
from backend.app.rag.vector_store import LocalVectorStore
from backend.app.agents.crop_recommender import CropRecommendationAgent
from backend.app.agents.soil_analyzer import SoilAnalysisAgent
from backend.app.agents.weather_intelligence import WeatherIntelligenceAgent
from backend.app.agents.disease_detector import DiseaseDetectionAgent
from backend.app.agents.irrigation_planner import IrrigationPlanningAgent
from backend.app.agents.fertilizer_recommender import FertilizerRecommenderAgent
from backend.app.agents.market_intelligence import MarketIntelligenceAgent
from backend.app.agents.government_schemes import GovernmentSchemeAgent
from backend.app.agents.report_generator import ReportGeneratorAgent

logger = logging.getLogger("orchestrator")

class AgentOrchestrator:
    def __init__(self):
        # Initialize RAG vector store and all agents
        self.vector_store = LocalVectorStore()
        
        self.agents = {
            "crop": CropRecommendationAgent(),
            "soil": SoilAnalysisAgent(),
            "weather": WeatherIntelligenceAgent(),
            "disease": DiseaseDetectionAgent(),
            "irrigation": IrrigationPlanningAgent(),
            "fertilizer": FertilizerRecommenderAgent(),
            "market": MarketIntelligenceAgent(),
            "schemes": GovernmentSchemeAgent(self.vector_store),
            "report": ReportGeneratorAgent()
        }

    def _detect_intents_gemini(self, query: str) -> List[str]:
        """Calls Gemini to predict which agents are relevant to the user query."""
        if not GEMINI_API_KEY:
            return self._detect_intents_keywords(query)

        system_prompt = (
            "You are the routing orchestrator for a Smart Farming Multi-Agent AI system.\n"
            "Analyze the farmer's query and decide which of the following agents are needed to answer it.\n"
            "Available agents:\n"
            "- crop: suggest crops, seasons, locations, sowing times\n"
            "- soil: analyze soil health score, moisture, pH, N, P, K levels\n"
            "- weather: forecast temperature, upcoming rain probability, wind, weather warnings\n"
            "- disease: identify plant symptoms, leaf spots, mold, pest damage, disease treatments\n"
            "- irrigation: water schedule, how much to water, water conservation advice\n"
            "- fertilizer: chemical/organic fertilizer types, dosage, application rules\n"
            "- market: commodity prices, crop sales advice, mandi prices\n"
            "- schemes: government subsidies, PM-Kisan, crop insurance, loans\n\n"
            "Return ONLY a valid JSON list of strings representing the selected agents. Example:\n"
            "[\"weather\", \"irrigation\"]\n"
            "Do not include any other markdown formatting outside of JSON, do not include backticks."
        )

        try:
            client = genai.Client(api_key=GEMINI_API_KEY)
            config = types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.1
            )
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=f"Farmer query: '{query}'",
                config=config
            )
            
            cleaned_text = response.text.strip()
            # Remove markdown JSON fences if Gemini included them
            if cleaned_text.startswith("```"):
                cleaned_text = re.sub(r"^```(?:json)?\n", "", cleaned_text)
                cleaned_text = re.sub(r"\n```$", "", cleaned_text)
                cleaned_text = cleaned_text.strip()
                
            intents = json.loads(cleaned_text)
            if isinstance(intents, list):
                # Filter valid agents
                valid_intents = [i for i in intents if i in self.agents and i != "report"]
                if valid_intents:
                    return valid_intents
        except Exception as e:
            logger.error(f"Failed Gemini intent detection: {e}")
            
        return self._detect_intents_keywords(query)

    def _detect_intents_keywords(self, query: str) -> List[str]:
        """Fallbacks to simple keyword checking if Gemini fails or is offline."""
        logger.info("Using keyword-based routing fallback")
        intents = []
        q = query.lower()
        
        # Simple mappings
        if any(w in q for w in ["crop", "plant", "grow", "seed", "sow", "season", "what to grow"]):
            intents.append("crop")
        if any(w in q for w in ["soil", "ph", "nitrogen", "phosphorus", "potassium", "npk", "moisture", "dry", "wet"]):
            intents.append("soil")
        if any(w in q for w in ["weather", "rain", "temperature", "temp", "hot", "cold", "humidity", "wind"]):
            intents.append("weather")
        if any(w in q for w in ["disease", "spot", "leaf", "rot", "bug", "insect", "pest", "yellow", "brown", "fungus", "blight", "rust"]):
            intents.append("disease")
        if any(w in q for w in ["water", "irrigate", "irrigation", "sprinkle", "drip", "wet"]):
            intents.append("irrigation")
        if any(w in q for w in ["fertilizer", "manure", "compost", "urea", "dap", "nutrients"]):
            intents.append("fertilizer")
        if any(w in q for w in ["price", "market", "mandi", "sell", "cost", "rupee", "rate", "quintal", "value"]):
            intents.append("market")
        if any(w in q for w in ["scheme", "subsidy", "insurance", "loan", "pm-kisan", "pmfby", "government", "claim"]):
            intents.append("schemes")
            
        # Ensure at least weather and crop/soil are active if nothing matches
        if not intents:
            intents = ["crop", "weather"]
            
        return list(set(intents))

    def process_query(self, query: str, conversation_id: str, 
                      context: Optional[Dict[str, Any]] = None,
                      image_bytes: Optional[bytes] = None, 
                      mime_type: Optional[str] = None) -> Dict[str, Any]:
        """Orchestrates agent execution based on user query and context."""
        logger.info(f"Orchestrating query: '{query}'")
        logs = []
        shared_context = context.copy() if context else {}
        agent_outputs = {}

        # Log start
        logs.append({
            "agent": "Orchestrator",
            "status": "info",
            "message": "Analyzing farmer query and identifying active tasks..."
        })

        # Step 1: Detect Intents
        active_agents = self._detect_intents_gemini(query)
        # If an image is provided, we must include the disease agent
        if image_bytes and "disease" not in active_agents:
            active_agents.append("disease")

        agent_names_str = ", ".join([self.agents[a].name for a in active_agents])
        logs.append({
            "agent": "Orchestrator",
            "status": "routing",
            "message": f"Activated specialized agents: {agent_names_str}."
        })

        # Step 2: Execute Agents Sequentially
        # Order of execution can matter (e.g. weather details feed into irrigation)
        execution_order = ["weather", "soil", "disease", "crop", "irrigation", "fertilizer", "market", "schemes"]
        sorted_active_agents = [a for a in execution_order if a in active_agents]

        for agent_key in sorted_active_agents:
            agent = self.agents[agent_key]
            logs.append({
                "agent": agent.name,
                "status": "running",
                "message": f"Executing {agent.name}..."
            })
            
            try:
                if agent_key == "disease" and image_bytes:
                    output = agent.analyze_disease(query, image_bytes, mime_type)
                elif agent_key == "weather":
                    output = agent.execute(query, shared_context)
                    # Expose parsed weather information for subsequent agents
                    # Attempt to extract parsed weather results from agent response string
                    shared_context["weather_summary"] = output
                elif agent_key == "soil":
                    output = agent.execute(query, shared_context)
                    shared_context["soil_summary"] = output
                else:
                    output = agent.execute(query, shared_context)
                    
                agent_outputs[agent_key] = output
                
                # Truncate summary for display in logs
                summary = output[:150] + "..." if len(output) > 150 else output
                logs.append({
                    "agent": agent.name,
                    "status": "success",
                    "message": f"Successfully completed. Summary: {summary}"
                })
            except Exception as e:
                logger.error(f"Error executing agent {agent_key}: {e}")
                logs.append({
                    "agent": agent.name,
                    "status": "error",
                    "message": f"Failed execution: {str(e)}"
                })

        # Step 3: Compile Report using Report Agent
        logs.append({
            "agent": "Report Agent",
            "status": "running",
            "message": "Compiling final recommendations and resolving conflicts..."
        })
        
        report_prompt = f"Merge these individual agent outputs into a unified report responding to: '{query}'\n\n"
        for key, text in agent_outputs.items():
            report_prompt += f"=== {self.agents[key].name} Response ===\n{text}\n\n"

        try:
            final_report = self.agents["report"].execute(report_prompt, shared_context)
            logs.append({
                "agent": "Report Agent",
                "status": "success",
                "message": "Final report synthesized successfully."
            })
        except Exception as e:
            logger.error(f"Report synthesis failed: {e}")
            final_report = "\n\n".join([f"### {self.agents[key].name}\n{val}" for key, val in agent_outputs.items()])
            logs.append({
                "agent": "Report Agent",
                "status": "error",
                "message": "Fallback report compiled due to synthesis error."
            })

        # Add orchestrator finished status
        logs.append({
            "agent": "Orchestrator",
            "status": "finished",
            "message": "Execution complete. Displaying recommendations to farmer."
        })

        return {
            "conversation_id": conversation_id,
            "response": final_report,
            "agent_logs": logs,
            "active_agents": active_agents
        }
