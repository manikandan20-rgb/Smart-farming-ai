import os
import uvicorn
from pathlib import Path

if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent
    env_file = base_dir / ".env"
    
    # Ensure .env file exists
    if not env_file.exists():
        print("Creating default .env file...")
        with open(env_file, "w", encoding="utf-8") as f:
            f.write("# Smart Farming Multi-Agent AI System Environment Variables\n")
            f.write("GEMINI_API_KEY=\n")
            f.write("MONGODB_URI=\n")
            f.write("MONGODB_DB_NAME=smart_farming\n")
            
    # Print welcome messages
    print("=" * 60)
    print("      SMART FARMING MULTI-AGENT AI SYSTEM API SERVER      ")
    print("=" * 60)
    print("Starting server at http://127.0.0.1:8000 ...")
    print("Press Ctrl+C to stop.")
    print("-" * 60)
    
    # Start web server
    uvicorn.run(
        "backend.app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )
