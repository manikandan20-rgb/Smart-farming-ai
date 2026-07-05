import sqlite3
import json
import time
from typing import List, Dict, Any, Optional
from backend.app.config import SQLITE_PATH, MONGODB_URI, DB_NAME

# Setup local SQLite database
def init_db():
    conn = sqlite3.connect(SQLITE_PATH)
    cursor = conn.cursor()
    
    # Create conversations table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS conversations (
        id TEXT PRIMARY KEY,
        title TEXT,
        created_at REAL
    )
    """)
    
    # Create messages table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        conversation_id TEXT,
        role TEXT,
        content TEXT,
        agent_logs TEXT, -- JSON string containing orchestrator logs
        created_at REAL,
        FOREIGN KEY (conversation_id) REFERENCES conversations (id)
    )
    """)
    
    # Create soil_analysis table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS soil_analysis (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nitrogen REAL,
        phosphorus REAL,
        potassium REAL,
        ph REAL,
        moisture REAL,
        health_score REAL,
        deficiencies TEXT,
        recommendations TEXT,
        created_at REAL
    )
    """)
    
    conn.commit()
    conn.close()

# Initialize DB on import
init_db()

class Database:
    @staticmethod
    def get_connection():
        return sqlite3.connect(SQLITE_PATH)

    @classmethod
    def create_conversation(cls, conversation_id: str, title: str = "New Query") -> Dict[str, Any]:
        conn = cls.get_connection()
        cursor = conn.cursor()
        created_at = time.time()
        try:
            cursor.execute(
                "INSERT INTO conversations (id, title, created_at) VALUES (?, ?, ?)",
                (conversation_id, title, created_at)
            )
            conn.commit()
        except sqlite3.IntegrityError:
            # Already exists
            pass
        finally:
            conn.close()
        return {"id": conversation_id, "title": title, "created_at": created_at}

    @classmethod
    def get_conversations(cls) -> List[Dict[str, Any]]:
        conn = cls.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, title, created_at FROM conversations ORDER BY created_at DESC")
        rows = cursor.fetchall()
        conn.close()
        return [{"id": r[0], "title": r[1], "created_at": r[2]} for r in rows]

    @classmethod
    def save_message(cls, conversation_id: str, role: str, content: str, agent_logs: Optional[List[Dict[str, Any]]] = None) -> None:
        conn = cls.get_connection()
        cursor = conn.cursor()
        created_at = time.time()
        logs_str = json.dumps(agent_logs) if agent_logs else "[]"
        
        # Ensure conversation exists
        cls.create_conversation(conversation_id, title=content[:40] + "..." if len(content) > 40 else content)
        
        cursor.execute(
            "INSERT INTO messages (conversation_id, role, content, agent_logs, created_at) VALUES (?, ?, ?, ?, ?)",
            (conversation_id, role, content, logs_str, created_at)
        )
        conn.commit()
        conn.close()

    @classmethod
    def get_messages(cls, conversation_id: str) -> List[Dict[str, Any]]:
        conn = cls.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT role, content, agent_logs, created_at FROM messages WHERE conversation_id = ? ORDER BY id ASC",
            (conversation_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        
        messages = []
        for r in rows:
            try:
                logs = json.loads(r[2]) if r[2] else []
            except json.JSONDecodeError:
                logs = []
            messages.append({
                "role": r[0],
                "content": r[1],
                "agent_logs": logs,
                "created_at": r[3]
            })
        return messages

    @classmethod
    def save_soil_analysis(cls, n: float, p: float, k: float, ph: float, moisture: float, 
                           score: float, deficiencies: List[str], recommendations: List[str]) -> Dict[str, Any]:
        conn = cls.get_connection()
        cursor = conn.cursor()
        created_at = time.time()
        cursor.execute(
            """INSERT INTO soil_analysis 
               (nitrogen, phosphorus, potassium, ph, moisture, health_score, deficiencies, recommendations, created_at) 
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (n, p, k, ph, moisture, score, json.dumps(deficiencies), json.dumps(recommendations), created_at)
        )
        conn.commit()
        record_id = cursor.lastrowid
        conn.close()
        return {
            "id": record_id,
            "nitrogen": n,
            "phosphorus": p,
            "potassium": k,
            "ph": ph,
            "moisture": moisture,
            "health_score": score,
            "deficiencies": deficiencies,
            "recommendations": recommendations,
            "created_at": created_at
        }

    @classmethod
    def get_soil_analyses(cls) -> List[Dict[str, Any]]:
        conn = cls.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, nitrogen, phosphorus, potassium, ph, moisture, health_score, deficiencies, recommendations, created_at FROM soil_analysis ORDER BY created_at DESC")
        rows = cursor.fetchall()
        conn.close()
        
        records = []
        for r in rows:
            try:
                deficiencies = json.loads(r[7])
            except:
                deficiencies = []
            try:
                recommendations = json.loads(r[8])
            except:
                recommendations = []
                
            records.append({
                "id": r[0],
                "nitrogen": r[1],
                "phosphorus": r[2],
                "potassium": r[3],
                "ph": r[4],
                "moisture": r[5],
                "health_score": r[6],
                "deficiencies": deficiencies,
                "recommendations": recommendations,
                "created_at": r[9]
            })
        return records
