"""
Mock Backend - Para testing sin GPU/dependencias pesadas
Simula la generación de videos sin descargar modelos
"""

from fastapi import FastAPI, Form
from fastapi.middleware.cors import CORSMiddleware
import os
import uuid
import time
import asyncio
from pathlib import Path

app = FastAPI(title="Video AI Generator (Mock)", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Crear output directory
Path("output").mkdir(exist_ok=True)

# Simulación de estado
task_states = {}

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "mode": "MOCK (sin GPU)",
        "message": "Backend funcionando en modo mock para testing"
    }

@app.post("/api/generate-video")
async def generate_video(
    prompt: str = Form(...),
    negative_prompt: str = Form(default=""),
    num_frames: int = Form(default=16),
):
    """Generate video from text prompt (MOCK)"""
    task_id = str(uuid.uuid4())

    task_states[task_id] = {
        "stage": "generating",
        "progress": 0,
        "prompt": prompt,
        "start_time": time.time()
    }

    return {
        "task_id": task_id,
        "status": "generating",
        "prompt": prompt,
        "message": "Video simulado - En modo MOCK, el video es sólo para testing"
    }

@app.get("/api/status/{task_id}")
async def get_status(task_id: str):
    """Get generation status"""
    if task_id not in task_states:
        return {"status": "not_found", "task_id": task_id}

    state = task_states[task_id]

    # Simular progreso
    if state["progress"] < 100:
        elapsed = time.time() - state["start_time"]
        progress = min(100, int((elapsed / 5) * 100))
        state["progress"] = progress

        if progress < 30:
            state["stage"] = "loading_model"
        elif progress < 70:
            state["stage"] = "generating_frames"
        elif progress < 95:
            state["stage"] = "creating_video"
        else:
            state["stage"] = "complete"

    return state

@app.get("/api/video/{task_id}")
async def get_video(task_id: str):
    """Get generated video"""
    return {
        "task_id": task_id,
        "message": "En modo MOCK, retornamos un video placeholder",
        "url": f"https://via.placeholder.com/640x480?text=Video"
    }

if __name__ == "__main__":
    import uvicorn
    print("🎬 Backend MOCK iniciado")
    print("⚠️  Modo: Testing sin GPU (sin descargar modelos)")
    print("✅ http://localhost:8000")
    print("📊 http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
