"""
Mock Backend - Para testing sin GPU/dependencias pesadas
Simula la generación de videos sin descargar modelos
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi import UploadFile, File, Form
import os
import uuid
import json
from pathlib import Path
import asyncio
import time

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

    # Simulamos la generación
    task_states[task_id] = {
        "stage": "generating",
        "progress": 0,
        "prompt": prompt,
        "start_time": time.time()
    }

    # Simular generación de 5 segundos
    for i in range(50):
        await asyncio.sleep(0.1)
        progress = int((i / 50) * 100)
        task_states[task_id]["progress"] = progress

        if progress < 30:
            task_states[task_id]["stage"] = "loading_model"
        elif progress < 70:
            task_states[task_id]["stage"] = "generating_frames"
        else:
            task_states[task_id]["stage"] = "creating_video"

    # Simular video completado
    task_states[task_id]["stage"] = "complete"
    task_states[task_id]["progress"] = 100
    task_states[task_id]["path"] = f"output/{task_id}.mp4"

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

    return task_states[task_id]

@app.get("/api/video/{task_id}")
async def get_video(task_id: str):
    """Get generated video"""
    # En modo mock, retornamos un placeholder
    return {
        "task_id": task_id,
        "message": "En modo MOCK, retornamos un video placeholder",
        "url": f"https://via.placeholder.com/640x480?text=Video+{task_id}"
    }

if __name__ == "__main__":
    import uvicorn
    print("🎬 Backend MOCK iniciado")
    print("⚠️  Modo: Testing sin GPU (sin descargar modelos)")
    print("✅ http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
