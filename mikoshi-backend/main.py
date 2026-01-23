from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
from models import Base, engine, SessionLocal, MemoryStream, Engram
import os
import shutil
import uuid
import json
import asyncio
import time
from typing import List
from datetime import datetime
from pydantic import BaseModel

# Services
from services.ingest import process_upload, process_text_entry
from services.rag import retrieve_context, construct_prompt
from services.llm import llm_service

app = FastAPI(title="Mikoshi Backend")

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Dependency ---
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class ChatRequest(BaseModel):
    message: str
    system_prompt: str = None # Optional override

class TextIngestRequest(BaseModel):
    content: str
    filename: str = "interview_session.txt"

class MemoryResponse(BaseModel):
    id: int
    content: str
    timestamp: datetime

# In-memory store for training progress
# Format: { engram_id: { "status": "processing"|"completed"|"failed", "progress": 0-100, "message": "..." } }
training_status = {}

@app.on_event("startup")
def startup():
    # Initialize DB tables
    try:
        # Enable pgvector extension
        with engine.connect() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            connection.commit()
            
        Base.metadata.create_all(bind=engine)
        print("Database tables created.")
    except Exception as e:
        print(f"Error creating database tables: {e}")
        
    # Ensure directories exist
    os.makedirs("uploads", exist_ok=True)
    os.makedirs("engrams", exist_ok=True)
    
    # Preload LLM (Optional: might slow down startup)
    # llm_service.load_model() 

@app.get("/")
def read_root():
    return {"message": "Mikoshi Backend is running (Real Mode)"}

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    try:
        result = await process_upload(file, db)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/ingest_text")
async def ingest_text(request: TextIngestRequest, db: Session = Depends(get_db)):
    try:
        result = await process_text_entry(request.content, request.filename, db)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def run_training_task(engram_id: str, output_path: str):
    # This runs in background (Sync function runs in threadpool)
    db = SessionLocal()
    print(f"[{engram_id}] Gathering training data...")
    training_status[engram_id] = {"status": "processing", "progress": 0, "message": "Gathering data..."}
    
    try:
        memories = db.query(MemoryStream).all()
        training_data = []
        
        # Format data for training
        for mem in memories:
            # Simple instruction tuning format
            text = f"User: stored memory.\nAssistant: {mem.content}"
            training_data.append({"text": text})
        
        if training_data:
            def progress_callback(percent, message):
                training_status[engram_id] = {
                    "status": "processing",
                    "progress": int(percent),
                    "message": message
                }

            llm_service.fine_tune(training_data, output_dir=output_path, progress_callback=progress_callback)
            
            training_status[engram_id] = {"status": "processing", "progress": 99, "message": "Analyzing personality..."}
            
            # Generate description
            raw_memories = [m.content for m in memories]
            description = llm_service.generate_description(raw_memories)
            
            # Zip the result
            shutil.make_archive(output_path, 'zip', output_path)
            print(f"[{engram_id}] Engram compiled to {output_path}.zip")
            
            # Save Engram to DB
            new_engram = Engram(
                id=engram_id,
                name=f"Engram {engram_id[:8]}",
                description=description,
                file_path=f"{output_path}.zip"
            )
            db.add(new_engram)
            db.commit()
            
            training_status[engram_id] = {"status": "completed", "progress": 100, "message": "Ready!"}
        else:
            print("No training data found.")
            training_status[engram_id] = {"status": "failed", "progress": 0, "message": "No data found"}
            
    except Exception as e:
        print(f"[{engram_id}] Training failed: {e}")
        training_status[engram_id] = {"status": "failed", "progress": 0, "message": str(e)}
    finally:
        db.close()

@app.get("/api/train/events/{engram_id}")
async def train_events(engram_id: str):
    async def event_generator():
        while True:
            if engram_id in training_status:
                data = training_status[engram_id]
                yield f"data: {json.dumps(data)}\n\n"
                
                if data["status"] in ["completed", "failed"]:
                    break
            else:
                # Assuming if not found immediately, it might be starting
                yield f"data: {json.dumps({'status': 'pending', 'progress': 0, 'message': 'Initializing...'})}\n\n"
            
            await asyncio.sleep(1)

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.post("/api/train")
async def train(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    engram_id = str(uuid.uuid4())
    output_path = f"engrams/{engram_id}"
    
    # Check for data
    count = db.query(MemoryStream).count()
    if count == 0:
         raise HTTPException(status_code=400, detail="No memories to train on. Upload data first.")

    # Initialize status
    training_status[engram_id] = {"status": "pending", "progress": 0, "message": "Queued"}

    background_tasks.add_task(run_training_task, engram_id, output_path)
    return {"message": "Training started", "engram_id": engram_id, "status": "processing"}

@app.get("/api/engrams")
def get_engrams(db: Session = Depends(get_db)):
    engrams = db.query(Engram).order_by(Engram.created_at.desc()).all()
    return [
        {
            "id": e.id,
            "name": e.name,
            "description": e.description,
            "created_at": e.created_at,
            "file_path": e.file_path
        }
        for e in engrams
    ]

@app.delete("/api/engrams/{engram_id}")
def delete_engram(engram_id: str, db: Session = Depends(get_db)):
    engram = db.query(Engram).filter(Engram.id == engram_id).first()
    if not engram:
        raise HTTPException(status_code=404, detail="Engram not found")
    
    # Delete file
    if engram.file_path and os.path.exists(engram.file_path):
        os.remove(engram.file_path)
    
    db.delete(engram)
    db.commit()
    return {"message": "Engram deleted"}

@app.get("/api/memories", response_model=List[MemoryResponse])
def get_memories(db: Session = Depends(get_db)):
    try:
        results = db.query(MemoryStream.id, MemoryStream.content, MemoryStream.timestamp).order_by(MemoryStream.timestamp.desc()).all()
        
        # Explicitly convert rows to dicts
        memories = []
        for row in results:
            memories.append({
                "id": row.id,
                "content": row.content,
                "timestamp": row.timestamp
            })
        return memories
    except Exception as e:
        print(f"Error fetching memories: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/memories/{memory_id}")
def delete_memory(memory_id: int, db: Session = Depends(get_db)):
    mem = db.query(MemoryStream).filter(MemoryStream.id == memory_id).first()
    if not mem:
        raise HTTPException(status_code=404, detail="Memory not found")
    
    db.delete(mem)
    db.commit()
    return {"message": "Memory deleted"}

@app.post("/api/chat")
async def chat(request: ChatRequest, db: Session = Depends(get_db)):
    try:
        # Check if this is a direct chat or RAG
        if request.system_prompt:
            # Direct chat (e.g. for interview mode)
            prompt = f"{request.system_prompt}\n\nUser: {request.message}\nAssistant:"
            response_text = llm_service.generate_response(prompt)
            return {"response": response_text, "context": []}

        # 1. Retrieve Context (RAG)
        context_items = retrieve_context(request.message, db)
        
        # 2. Construct Prompt
        prompt = construct_prompt(request.message, context_items)
        
        # 3. Generate Response
        response_text = llm_service.generate_response(prompt)
        
        return {
            "response": response_text, 
            "context": [c.content for c in context_items]
        }
    except Exception as e:
         print(f"Chat error: {e}")
         raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/export/{engram_id}")
async def export_engram(engram_id: str):
    file_path = f"engrams/{engram_id}.zip"
    if not os.path.exists(file_path):
        # Check if folder exists but zip doesn't (race condition or failed zip)
        if os.path.exists(f"engrams/{engram_id}"):
             shutil.make_archive(f"engrams/{engram_id}", 'zip', f"engrams/{engram_id}")
        else:
            raise HTTPException(status_code=404, detail="Engram not found")
            
    return FileResponse(file_path, media_type='application/zip', filename=f"{engram_id}.zip")

@app.get("/api/export")
async def export_latest_engram():
    # Helper to get the most recent engram
    files = [f for f in os.listdir("engrams") if f.endswith(".zip")]
    if not files:
        raise HTTPException(status_code=404, detail="No engrams found")
    
    # Sort by modification time
    latest_file = max(files, key=lambda f: os.path.getmtime(os.path.join("engrams", f)))
    file_path = os.path.join("engrams", latest_file)
    return FileResponse(file_path, media_type='application/zip', filename=latest_file)
