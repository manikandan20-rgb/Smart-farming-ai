import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")

# Workspace Data Directory
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# API Configurations
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Databases
SQLITE_PATH = DATA_DIR / "farming.db"
MONGODB_URI = os.getenv("MONGODB_URI", "")
DB_NAME = os.getenv("MONGODB_DB_NAME", "smart_farming")

# RAG configuration
VECTOR_STORE_PATH = DATA_DIR / "vector_store.json"
SCHEMES_DATA_PATH = DATA_DIR / "government_schemes.json"

def save_api_key(api_key: str):
    """Saves the API key back to the local .env file."""
    env_path = BASE_DIR / ".env"
    lines = []
    key_exists = False
    
    if env_path.exists():
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            
    new_lines = []
    for line in lines:
        if line.strip().startswith("GEMINI_API_KEY="):
            new_lines.append(f"GEMINI_API_KEY={api_key}\n")
            key_exists = True
        else:
            new_lines.append(line)
            
    if not key_exists:
        new_lines.append(f"\nGEMINI_API_KEY={api_key}\n")
        
    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)
        
    # Update current runtime config
    global GEMINI_API_KEY
    GEMINI_API_KEY = api_key
    os.environ["GEMINI_API_KEY"] = api_key
