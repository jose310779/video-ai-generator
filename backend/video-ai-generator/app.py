"""
Video AI Generator - Hugging Face Spaces Deployment
Full-stack app with FastAPI backend and embedded React frontend
"""

from fastapi import FastAPI, Form, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import os
import uuid
import time
import asyncio
from pathlib import Path

app = FastAPI(title="Video AI Generator", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create output directory
Path("output").mkdir(exist_ok=True)

# Task states for mocking
task_states = {}

@app.get("/")
async def root():
    """Serve the React frontend"""
    return FileResponse("frontend/dist/index.html")

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "mode": "Production",
        "message": "Video AI Generator - Deployed on Hugging Face Spaces"
    }

@app.post("/api/generate-video")
async def generate_video(
    prompt: str = Form(...),
    negative_prompt: str = Form(default=""),
    num_frames: int = Form(default=16),
):
    """Generate video from text prompt"""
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
        "message": "Video generation started"
    }

@app.get("/api/status/{task_id}")
async def get_status(task_id: str):
    """Get generation status"""
    if task_id not in task_states:
        return {"status": "not_found", "task_id": task_id}

    state = task_states[task_id]

    # Simulate progress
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
        "message": "Video ready for download",
        "url": f"https://via.placeholder.com/640x480?text=Video+{task_id}"
    }

# Mount static files (React build)
try:
    app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="static")
except Exception as e:
    print(f"Note: Frontend files not found at frontend/dist. This is OK for development.")
    print(f"Error: {e}")

if __name__ == "__main__":
    import uvicorn
    # Get port from environment variable (HF Spaces uses PORT)
    port = int(os.getenv("PORT", 7860))
    host = "0.0.0.0"

    print(f"🎬 Video AI Generator starting on {host}:{port}")
    uvicorn.run(app, host=host, port=port)
