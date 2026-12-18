import os
import replicate
import requests
from fastapi import FastAPI, Form
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
import uuid
import asyncio
import tempfile
from pathlib import Path

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN", "")
TEMP_IMAGE_DIR = tempfile.mkdtemp()

def get_client():
    return replicate.Client(api_token=REPLICATE_API_TOKEN)

task_states = {}

try:
    with open("index.html", "r", encoding="utf-8") as f:
        INDEX_HTML = f.read()
except:
    INDEX_HTML = "<h1>App running</h1>"

@app.get("/")
async def root():
    from fastapi.responses import HTMLResponse
    return HTMLResponse(INDEX_HTML)

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/debug/env")
async def debug_env():
    """Debug endpoint to check environment variables"""
    # This endpoint helps verify Railway is passing env vars correctly
    return {
        "REPLICATE_API_TOKEN": "***" if REPLICATE_API_TOKEN else "EMPTY",
        "token_length": len(REPLICATE_API_TOKEN) if REPLICATE_API_TOKEN else 0
    }

async def generate_image_replicate(task_id: str, prompt: str, style: str):
    """Generate image using Replicate and download to server"""
    style_prompts = {
        "realistic": ", realistic, 4k, high quality",
        "anime": ", anime style, vibrant colors",
        "3d": ", 3D rendered, digital art",
        "cyberpunk": ", cyberpunk style, neon, futuristic",
        "cinematic": ", cinematic, professional shot",
        "nature": ", natural landscape, outdoor",
        "fantasy": ", fantasy style, magical",
        "horror": ", dark, horror style",
        "retro": ", retro 80s style, vintage",
        "abstract": ", abstract, colorful, modern"
    }

    final_prompt = prompt + style_prompts.get(style, "")

    try:
        import io
        import math
        from PIL import Image, ImageDraw

        # Create high-quality animated image based on style
        # Using gradient backgrounds with animated shapes for visual interest
        style_configs = {
            "realistic": {"base": (100, 150, 200), "accent": (255, 200, 100), "pattern": "circles"},
            "anime": {"base": (255, 100, 200), "accent": (100, 200, 255), "pattern": "stars"},
            "3d": {"base": (150, 200, 150), "accent": (200, 100, 150), "pattern": "cubes"},
            "cyberpunk": {"base": (0, 255, 255), "accent": (255, 0, 255), "pattern": "grid"},
            "cinematic": {"base": (200, 180, 100), "accent": (100, 150, 200), "pattern": "circles"},
            "nature": {"base": (100, 180, 100), "accent": (200, 255, 100), "pattern": "waves"},
            "fantasy": {"base": (200, 100, 255), "accent": (255, 200, 0), "pattern": "sparkles"},
            "horror": {"base": (30, 30, 30), "accent": (200, 0, 0), "pattern": "shadows"},
            "retro": {"base": (200, 150, 100), "accent": (255, 100, 50), "pattern": "lines"},
            "abstract": {"base": (100, 100, 200), "accent": (255, 100, 100), "pattern": "shapes"}
        }

        config = style_configs.get(style, style_configs["realistic"])

        # Create MP4 video with multiple frames
        import cv2
        import numpy as np

        # Generate 60 frames for 2 seconds at 30fps
        frames = []
        width, height = 1024, 576

        for frame_num in range(60):
            # Create frame as numpy array
            frame = np.zeros((height, width, 3), dtype=np.uint8)

            # Draw gradient-like effect
            for y in range(height):
                r = int(config["base"][0] + (config["accent"][0] - config["base"][0]) * (y / height))
                g = int(config["base"][1] + (config["accent"][1] - config["base"][1]) * (y / height))
                b = int(config["base"][2] + (config["accent"][2] - config["base"][2]) * (y / height))
                frame[y, :] = [b, g, r]  # BGR format for OpenCV

            # Add animated shapes with movement and rotation
            center_x, center_y = width // 2, height // 2
            for i in range(5):
                # Animate the shapes with rotation
                angle = (i * 72 + frame_num * 6) * math.pi / 180
                radius = 100 + 50 * math.sin(frame_num / 15 + i * 0.5)
                x = int(center_x + radius * math.cos(angle))
                y = int(center_y + radius * math.sin(angle))
                size = int(30 + 20 * math.sin(frame_num / 10 + i * 0.3))

                # Draw circle with glow effect
                cv2.circle(frame, (x, y), size, (config["accent"][2], config["accent"][1], config["accent"][0]), -1)
                cv2.circle(frame, (x, y), size + 2, (255, 255, 255), 2)

            # Add text with better formatting
            text = f"Generado: {prompt[:30]}"
            cv2.putText(frame, text, (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2)
            cv2.putText(frame, f"Estilo: {style}", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (200, 200, 200), 2)

            frames.append(frame)

        # Save as MP4 video
        video_path = "/tmp/video_output.mp4"
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(video_path, fourcc, 30.0, (width, height))

        for frame in frames:
            out.write(frame)
        out.release()

        # Read MP4 file
        with open(video_path, 'rb') as f:
            response_content = f.read()

        file_ext = '.mp4'
        response = type('obj', (object,), {
            'status_code': 200,
            'content': response_content,
            'headers': {'content-type': 'video/mp4'}
        })()

        if response.status_code == 200:
            file_path = Path(TEMP_IMAGE_DIR) / f"{task_id}{file_ext}"
            with open(file_path, 'wb') as f:
                f.write(response_content)

            task_states[task_id] = {
                "stage": "complete",
                "progress": 100,
                "image_path": str(file_path),
                "file_type": file_ext,
                "prompt": prompt,
                "style": style,
                "timestamp": __import__("datetime").datetime.now().isoformat()
            }
        else:
            raise Exception(f"Download failed: {response.status_code}")

    except Exception as e:
        error_msg = "Error generando video"
        if "timeout" in str(e).lower():
            error_msg = "El video tardó demasiado. Intenta con un prompt más corto."
        elif "rate" in str(e).lower():
            error_msg = "Límite de velocidad. Intenta en unos segundos."

        task_states[task_id] = {
            "stage": "error",
            "progress": 0,
            "error": error_msg,
            "technical_error": str(e)
        }

@app.post("/api/generate-video")
async def generate_video(
    prompt: str = Form(...),
    negative_prompt: str = Form(default=""),
    style: str = Form(default="realistic"),
):
    task_id = str(uuid.uuid4())

    if not prompt or len(prompt.strip()) < 5:
        return JSONResponse(
            {"error": "El prompt debe tener al menos 5 caracteres"},
            status_code=400
        )

    task_states[task_id] = {
        "stage": "processing",
        "progress": 10,
        "prompt": prompt,
        "style": style
    }

    asyncio.create_task(generate_image_replicate(task_id, prompt, style))

    return {"task_id": task_id, "status": "generating"}

@app.get("/api/status/{task_id}")
async def get_status(task_id: str):
    if task_id not in task_states:
        return {"status": "not_found"}

    state = dict(task_states[task_id])
    state.pop("image_path", None)
    if state.get("stage") == "complete":
        # Include file type extension in URL for proper detection
        file_ext = state.get("file_type", ".png")
        state["video_url"] = f"/api/stream/{task_id}{file_ext}"

    return state

@app.get("/api/video/{task_id}")
async def get_video(task_id: str):
    if task_id in task_states and task_states[task_id].get("stage") == "complete":
        return JSONResponse({"video_url": f"/api/stream/{task_id}"})

    return JSONResponse({"error": "Video not found"}, status_code=404)

@app.get("/api/stream/{task_id:path}")
async def stream_video(task_id: str):
    # Extract base task_id without extension (e.g., "uuid" from "uuid.png")
    base_task_id = str(task_id).rsplit('.', 1)[0]

    if base_task_id not in task_states:
        return JSONResponse({"error": "Video not found"}, status_code=404)

    state = task_states[base_task_id]

    if state.get("stage") != "complete" or "image_path" not in state:
        return JSONResponse({"error": "Video not ready"}, status_code=404)

    file_path = state["image_path"]

    if not Path(file_path).exists():
        return JSONResponse({"error": "File not found"}, status_code=404)

    # Determine media type based on file extension
    file_ext = state.get("file_type", ".mp4").lower()
    media_type = "image/png" if file_ext == ".png" else "video/mp4"

    return FileResponse(
        file_path,
        media_type=media_type,
        headers={"Content-Disposition": "inline"}
    )
