import requests
import logging
from typing import Optional, Dict, Any
from backend.app.agents.base import BaseAgent

logger = logging.getLogger("weather_agent")

class WeatherIntelligenceAgent(BaseAgent):
    def __init__(self):
        system_instruction = (
            "You are the Weather Intelligence Agent for Smart Farming. "
            "Your job is to analyze weather conditions and explain their impact on farming activities "
            "(such as sowing, harvesting, watering, spraying pesticide, and applying fertilizer). "
            "Provide clear, practical recommendations based on the weather conditions provided in the context."
        )
        super().__init__(name="Weather Intelligence Agent", system_instruction=system_instruction)

    def fetch_live_weather(self, location_name: str) -> Optional[Dict[str, Any]]:
        """Fetches live weather from Open-Meteo API using geocoding."""
        if not location_name:
            return None
            
        try:
            # Step 1: Geocoding
            geocode_url = f"https://geocoding-api.open-meteo.com/v1/search?name={requests.utils.quote(location_name)}&count=1&language=en&format=json"
            geo_response = requests.get(geocode_url, timeout=5)
            geo_response.raise_for_status()
            geo_data = geo_response.json()
            
            if not geo_data.get("results"):
                logger.warning(f"Could not find coordinates for location: {location_name}")
                return None
                
            result = geo_data["results"][0]
            lat = result["latitude"]
            lon = result["longitude"]
            resolved_name = f"{result.get('name', '')}, {result.get('admin1', '')}, {result.get('country', '')}"
            
            # Step 2: Forecast data
            forecast_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,precipitation,rain,showers,snowfall,wind_speed_10m&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=auto"
            weather_response = requests.get(forecast_url, timeout=5)
            weather_response.raise_for_status()
            weather_data = weather_response.json()
            
            current = weather_data.get("current", {})
            daily = weather_data.get("daily", {})
            
            return {
                "resolved_location": resolved_name,
                "latitude": lat,
                "longitude": lon,
                "temperature": current.get("temperature_2m"),
                "humidity": current.get("relative_humidity_2m"),
                "wind_speed": current.get("wind_speed_10m"),
                "precipitation": current.get("precipitation", 0),
                "is_raining": current.get("rain", 0) > 0 or current.get("showers", 0) > 0,
                "temp_max_today": daily.get("temperature_2m_max", [current.get("temperature_2m")])[0],
                "temp_min_today": daily.get("temperature_2m_min", [current.get("temperature_2m")])[0],
                "rain_probability_today": daily.get("precipitation_probability_max", [0])[0]
            }
        except Exception as e:
            logger.error(f"Error fetching live weather: {e}")
            return None

    def execute(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> str:
        # Check if weather data exists in the context or if we should fetch it
        location = ""
        if context and "location" in context:
            location = context["location"]
        elif "in" in prompt.lower():
            # Try a simple keyword extraction for location from the query
            words = prompt.split()
            for i, word in enumerate(words):
                if word.lower() == "in" and i + 1 < len(words):
                    location = words[i+1].strip("?,.!")
                    break

        weather_info = None
        if location:
            weather_info = self.fetch_live_weather(location)

        # Merge fetched weather data into context
        merged_context = context.copy() if context else {}
        if weather_info:
            merged_context["weather_api_data"] = str(weather_info)
            logger.info(f"Successfully integrated live weather for {location}")
        else:
            # Fallback mock weather info to keep agent smart if network fails
            merged_context["weather_api_data"] = {
                "resolved_location": location or "Unknown Location",
                "temperature": 28.5,
                "humidity": 65,
                "wind_speed": 12.0,
                "precipitation": 0,
                "is_raining": False,
                "rain_probability_today": 15,
                "note": "Offline/mocked weather forecast due to connection failure or missing location."
            }

        return super().execute(prompt, merged_context)
