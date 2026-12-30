import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Optional

import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

APP_TITLE = "Local AI-Powered CRUD API"
DB_PATH = os.getenv("DATABASE_PATH", "project.db")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

app = FastAPI(title=APP_TITLE, version="1.0.0",
              description="CRUD notes API with local Ollama AI Q&A.")

@contextmanager
def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()

def initialize_database():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS qa_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

@app.on_event("startup")
def startup():
    initialize_database()

class NoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    content: str = Field(..., min_length=1)

class NoteUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=120)
    content: Optional[str] = Field(None, min_length=1)

class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)

def utc_now():
    return datetime.now(timezone.utc).isoformat()

@app.get("/")
def home():
    return {"message": "Local AI CRUD API is running", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/notes", status_code=201)
def create_note(note: NoteCreate):
    with get_db() as db:
        cursor = db.execute(
            "INSERT INTO notes (title, content, created_at) VALUES (?, ?, ?)",
            (note.title, note.content, utc_now())
        )
        row = db.execute("SELECT * FROM notes WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict(row)

@app.get("/notes")
def list_notes():
    with get_db() as db:
        rows = db.execute("SELECT * FROM notes ORDER BY id DESC").fetchall()
        return [dict(row) for row in rows]

@app.get("/notes/{note_id}")
def get_note(note_id: int):
    with get_db() as db:
        row = db.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Note not found")
        return dict(row)

@app.put("/notes/{note_id}")
def update_note(note_id: int, note: NoteUpdate):
    changes = note.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="Provide title or content to update")
    with get_db() as db:
        existing = db.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        if existing is None:
            raise HTTPException(status_code=404, detail="Note not found")
        title = changes.get("title", existing["title"])
        content = changes.get("content", existing["content"])
        db.execute("UPDATE notes SET title = ?, content = ? WHERE id = ?",
                   (title, content, note_id))
        updated = db.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        return dict(updated)

@app.delete("/notes/{note_id}")
def delete_note(note_id: int):
    with get_db() as db:
        cursor = db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Note not found")
        return {"message": "Note deleted", "id": note_id}

@app.post("/ai/ask")
def ask_ai(request: AskRequest):
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={"model": OLLAMA_MODEL, "prompt": request.question, "stream": False},
            timeout=180
        )
        response.raise_for_status()
        answer = response.json().get("response", "").strip()
        if not answer:
            raise HTTPException(status_code=502, detail="Ollama returned an empty answer")
    except requests.exceptions.ConnectionError:
        raise HTTPException(
            status_code=503,
            detail="Cannot connect to Ollama. Start Ollama and make sure the model is installed."
        )
    except requests.exceptions.Timeout:
        raise HTTPException(status_code=504, detail="Ollama request timed out")
    except requests.exceptions.HTTPError as exc:
        detail = "Ollama request failed"
        try:
            detail = response.json().get("error", detail)
        except Exception:
            pass
        raise HTTPException(status_code=502, detail=detail) from exc

    with get_db() as db:
        cursor = db.execute(
            "INSERT INTO qa_history (question, answer, created_at) VALUES (?, ?, ?)",
            (request.question, answer, utc_now())
        )
        row = db.execute("SELECT * FROM qa_history WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict(row)

@app.get("/ai/history")
def get_ai_history():
    with get_db() as db:
        rows = db.execute("SELECT * FROM qa_history ORDER BY id DESC").fetchall()
        return [dict(row) for row in rows]

@app.delete("/ai/history/{history_id}")
def delete_ai_history(history_id: int):
    with get_db() as db:
        cursor = db.execute("DELETE FROM qa_history WHERE id = ?", (history_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="History item not found")
        return {"message": "Q&A history deleted", "id": history_id}
