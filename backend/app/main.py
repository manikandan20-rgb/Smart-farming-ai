import os
import uuid
import logging
from typing import Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backend.app.config import GEMINI_API_KEY, save_api_key
from backend.app.database import Database
from backend.app.agents.orchestrator import AgentOrchestrator

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("main_server")

app = FastAPI(
    title="Smart Farming Multi-Agent AI System API",
    description="Backend API for managing soil, crops, weather, and government schemes.",
    version="1.0.0"
)

# CORS middleware for testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Orchestrator
orchestrator = AgentOrchestrator()

# Settings API schemas
class SettingsUpdate(BaseModel):
    gemini_api_key: str

@app.get("/api/settings")
def get_settings():
    return {
        "has_key": bool(GEMINI_API_KEY),
        "key_preview": f"...{GEMINI_API_KEY[-4:]}" if GEMINI_API_KEY else ""
    }

@app.post("/api/settings")
def update_settings(settings: SettingsUpdate):
    try:
        save_api_key(settings.gemini_api_key)
        # Re-initialize orchestrator to pick up new key
        global orchestrator
        orchestrator = AgentOrchestrator()
        return {"status": "success", "message": "API key updated successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save settings: {str(e)}")

# Conversations API
@app.get("/api/conversations")
def get_conversations():
    try:
        return Database.get_conversations()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/conversations/{conversation_id}")
def get_messages(conversation_id: str):
    try:
        messages = Database.get_messages(conversation_id)
        return {"conversation_id": conversation_id, "messages": messages}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Main Chat API
@app.post("/api/chat")
async def chat_endpoint(
    query: str = Form(...),
    conversation_id: str = Form(...),
    location: Optional[str] = Form(None),
    nitrogen: Optional[float] = Form(None),
    phosphorus: Optional[float] = Form(None),
    potassium: Optional[float] = Form(None),
    ph: Optional[float] = Form(None),
    moisture: Optional[float] = Form(None),
    image: Optional[UploadFile] = File(None)
):
    try:
        # Construct optional context dictionary
        context = {}
        if location:
            context["location"] = location
        if nitrogen is not None:
            context["soil_nitrogen"] = nitrogen
        if phosphorus is not None:
            context["soil_phosphorus"] = phosphorus
        if potassium is not None:
            context["soil_potassium"] = potassium
        if ph is not None:
            context["soil_ph"] = ph
        if moisture is not None:
            context["soil_moisture"] = moisture

        # Read image bytes if provided
        image_bytes = None
        mime_type = None
        if image:
            image_bytes = await image.read()
            mime_type = image.content_type
            logger.info(f"Received image: {image.filename} ({mime_type})")

        # Save user message to database
        Database.save_message(conversation_id, "user", query)

        # Run multi-agent orchestrator
        result = orchestrator.process_query(
            query=query,
            conversation_id=conversation_id,
            context=context,
            image_bytes=image_bytes,
            mime_type=mime_type
        )

        # Save assistant message and orchestrator logs to database
        Database.save_message(
            conversation_id=conversation_id,
            role="assistant",
            content=result["response"],
            agent_logs=result["agent_logs"]
        )

        return result
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Soil Analysis API
class SoilInput(BaseModel):
    nitrogen: float
    phosphorus: float
    potassium: float
    ph: float
    moisture: float

@app.post("/api/soil-analysis")
def analyze_soil(soil_data: SoilInput):
    try:
        # Run direct analysis query to Soil Analysis agent
        prompt = (
            f"Perform a soil analysis for these values:\n"
            f"- Nitrogen: {soil_data.nitrogen} mg/kg\n"
            f"- Phosphorus: {soil_data.phosphorus} mg/kg\n"
            f"- Potassium: {soil_data.potassium} mg/kg\n"
            f"- pH: {soil_data.ph}\n"
            f"- Moisture: {soil_data.moisture}%"
        )
        
        # Get response from the Soil Agent directly
        soil_agent = orchestrator.agents["soil"]
        result_text = soil_agent.execute(prompt)
        
        # Parse some basic details to save in history
        # We will parse the rating and recommendations from the AI response
        health_score = 7.0 # Default
        score_match = re.search(r"(\d+(\.\d+)?)\s*/\s*10", result_text)
        if score_match:
            health_score = float(score_match.group(1))
            
        deficiencies = []
        if "nitrogen" in result_text.lower() and ("deficient" in result_text.lower() or "low" in result_text.lower()):
            deficiencies.append("Nitrogen (N) is low")
        if "phosphorus" in result_text.lower() and ("deficient" in result_text.lower() or "low" in result_text.lower()):
            deficiencies.append("Phosphorus (P) is low")
        if "potassium" in result_text.lower() and ("deficient" in result_text.lower() or "low" in result_text.lower()):
            deficiencies.append("Potassium (K) is low")
            
        recommendations = [result_text]
        
        saved_record = Database.save_soil_analysis(
            n=soil_data.nitrogen,
            p=soil_data.phosphorus,
            k=soil_data.potassium,
            ph=soil_data.ph,
            moisture=soil_data.moisture,
            score=health_score,
            deficiencies=deficiencies,
            recommendations=recommendations
        )
        return saved_record
    except Exception as e:
        logger.error(f"Soil analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/soil-analyses")
def get_soil_analyses():
    try:
        return Database.get_soil_analyses()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Market Prices API
@app.get("/api/market-prices")
def get_market_prices():
    # Mock realistic mandi price feed in India for the ticker
    return [
        {"crop": "Tomato", "mandi": "Azadpur, Delhi", "price": "₹2,600 / quintal", "trend": "rising", "change": "+5%"},
        {"crop": "Rice (Basmati)", "mandi": "Karnal, Haryana", "price": "₹3,400 / quintal", "trend": "stable", "change": "0%"},
        {"crop": "Wheat", "mandi": "Khanna, Punjab", "price": "₹2,275 / quintal", "trend": "rising", "change": "+1.2%"},
        {"crop": "Potato", "mandi": "Agra, Uttar Pradesh", "price": "₹1,400 / quintal", "trend": "falling", "change": "-3.5%"},
        {"crop": "Onion", "mandi": "Lasalgaon, Maharashtra", "price": "₹1,800 / quintal", "trend": "rising", "change": "+12%"},
        {"crop": "Cotton", "mandi": "Adoni, Andhra Pradesh", "price": "₹6,800 / quintal", "trend": "stable", "change": "0%"},
    ]

# Schemes direct search API
@app.get("/api/schemes")
def search_schemes(q: str):
    try:
        results = orchestrator.vector_store.search(q, limit=3)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Ensure frontend directory exists
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend")
os.makedirs(frontend_dir, exist_ok=True)

# Mount frontend files at /
app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
