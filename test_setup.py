import sys
import sqlite3
import json
from pathlib import Path

def test_imports():
    print("Testing package imports...")
    try:
        import fastapi
        import uvicorn
        import google.genai
        import requests
        import numpy
        print("[OK] All packages imported successfully.")
        return True
    except ImportError as e:
        print(f"[FAIL] Import failed: {e}")
        return False

def test_database():
    print("\nTesting local SQLite database operations...")
    try:
        from backend.app.database import Database
        # Create test conversation
        conv_id = "test_conv_123"
        Database.create_conversation(conv_id, "Test Topic")
        
        # Save messages
        Database.save_message(conv_id, "user", "Hello server")
        Database.save_message(
            conv_id, 
            "assistant", 
            "Hello farmer", 
            [{"agent": "TestAgent", "status": "success", "message": "Test pass"}]
        )
        
        # Read messages back
        messages = Database.get_messages(conv_id)
        assert len(messages) == 2
        assert messages[0]["content"] == "Hello server"
        assert messages[1]["agent_logs"][0]["agent"] == "TestAgent"
        
        # Test Soil Analysis storage
        Database.save_soil_analysis(
            n=50.0, p=25.0, k=150.0, ph=6.5, moisture=40.0,
            score=8.5, deficiencies=["None"], recommendations=["Good soil"]
        )
        records = Database.get_soil_analyses()
        assert len(records) > 0
        assert records[0]["nitrogen"] == 50.0
        
        print("[OK] SQLite Database initialized and operational.")
        return True
    except Exception as e:
        print(f"[FAIL] Database test failed: {e}")
        return False

def test_vector_store():
    print("\nTesting RAG vector database and local indexing...")
    try:
        from backend.app.rag.vector_store import LocalVectorStore
        vs = LocalVectorStore()
        
        # Check initial seeding
        assert len(vs.documents) > 0
        print(f"[OK] Indexed {len(vs.documents)} schemes in database.")
        
        # Test search search
        results = vs.search("KCC crop credit loan")
        assert len(results) > 0
        print(f"[OK] RAG search success. Top match: '{results[0]['title']}'")
        return True
    except Exception as e:
        print(f"[FAIL] Vector store test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("         AGRISMART AI CORE SYSTEM DIAGNOSTICS         ")
    print("=" * 50)
    
    success = True
    success &= test_imports()
    success &= test_database()
    success &= test_vector_store()
    
    print("\n" + "=" * 50)
    if success:
        print("SUCCESS: System core is 100% functional!")
        sys.exit(0)
    else:
        print("FAILED: Please fix configuration issues.")
        sys.exit(1)
