# Smart Farming Multi-Agent AI System

An AI-powered agricultural intelligence platform that coordinates multiple specialized AI agents using Gemini to help farmers make data-driven, optimal farming decisions.

---

## 🚀 Key Features

* **Agent Orchestrator**: Dynamically routes user queries to the appropriate agent nodes using Gemini-based intent detection.
* **9 Specialized AI Agents**:
  1. **Crop Recommendation Agent**: Recommends crops based on geography, soil, and season.
  2. **Soil Analysis Agent**: Interprets NPK, pH, and moisture parameters.
  3. **Weather Intelligence Agent**: Fetches current forecast metrics from the free Open-Meteo API.
  4. **Disease Detection Agent**: Diagnoses crop leaf diseases using text inputs or photo uploads.
  5. **Irrigation Planning Agent**: Calculates custom watering cycles, pausing for rainy forecasts.
  6. **Fertilizer Recommendation Agent**: Recommends NPK ratios, warning against application in heavy rain.
  7. **Market Intelligence Agent**: Forecasts commodity wholesale prices for Indian mandis.
  8. **Government Schemes Agent**: Recommends grants, subsidies, and loans using a local RAG semantic search.
  9. **Report Generation Agent**: Summarizes multiple agents' findings into a single structured recommendation.
* **RAG (Retrieval-Augmented Generation)**: Uses a local Python-native vector store loaded with government agricultural schemes, querying it using Gemini embeddings.
* **Modern Web Interface**: A dark-mode glassmorphic dashboard built using Tailwind CSS and vanilla Javascript, complete with interactive calculators and an accordion workflow trace.

---

## 🛠️ Tech Stack

* **Frontend**: HTML5, Vanilla JavaScript, CSS (Tailwind CDN, FontAwesome, Outfit Font)
* **Backend**: FastAPI, Uvicorn, Python
* **AI Engine**: Google GenAI SDK (Gemini 2.5 Flash / text-embedding-004)
* **Database**: SQLite (Zero-configuration storage for logs and history)

---

## 📂 Project Structure

```text
├── backend/
│   └── app/
│       ├── agents/             # Agent Modules
│       │   ├── base.py
│       │   ├── crop_recommender.py
│       │   ├── disease_detector.py
│       │   ├── fertilizer_recommender.py
│       │   ├── government_schemes.py
│       │   ├── irrigation_planner.py
│       │   ├── market_intelligence.py
│       │   ├── orchestrator.py  # Coordinating Router
│       │   ├── report_generator.py
│       │   ├── soil_analyzer.py
│       │   └── weather_intelligence.py
│       ├── rag/
│       │   └── vector_store.py # Local Vector Store
│       ├── config.py
│       ├── database.py
│       └── main.py             # FastAPI App Entrypoint
├── data/                       # Local DB and seeded schemes JSON
├── frontend/                   # UI Assets
│   ├── app.js
│   ├── index.html
│   └── style.css
├── .gitignore
├── requirements.txt
├── run.py                      # Startup script
└── test_setup.py               # Core diagnostics suite
```

---

## ⚙️ Setup and Running Instructions

### 1. Clone the Repository
```bash
git clone https://github.com/manikandan20-rgb/Smart-farming-ai.git
cd Smart-farming-ai
```

### 2. Create Virtual Environment and Install Dependencies
```bash
python -m venv .venv
# On Windows
.venv\Scripts\activate
# On macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Start the Server
```bash
python run.py
```
Open **`http://127.0.0.1:8000`** in your browser.

### 4. Setup your Gemini API Key
In the running dashboard interface, click on the **Gemini AI status badge** in the top-right corner, paste your key, and click **Save**. It will configure a local `.env` file on the server and index the schemes vector store.
