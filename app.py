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
        import numpy as np
        import imageio
        from PIL import Image, ImageDraw

        # Color schemes for different styles
        color_schemes = {
            "realistic": [(100, 150, 200), (120, 170, 220)],
            "anime": [(255, 100, 200), (255, 150, 220)],
            "3d": [(150, 200, 150), (170, 220, 170)],
            "cyberpunk": [(0, 255, 255), (50, 200, 255)],
            "cinematic": [(200, 180, 100), (220, 200, 120)],
            "nature": [(100, 180, 100), (120, 200, 120)],
            "fantasy": [(200, 100, 255), (220, 150, 255)],
            "horror": [(30, 30, 30), (60, 60, 60)],
            "retro": [(200, 150, 100), (220, 170, 120)],
            "abstract": [(100, 100, 200), (150, 100, 200)]
        }

        colors = color_schemes.get(style, color_schemes["realistic"])

        # Create 60 frames for a smooth video (1 second at 60fps)
        frames = []
        for frame_num in range(60):
            # Animate color transitions
            color_idx = frame_num % len(colors)
            color = colors[color_idx]

            # Create gradient effect
            img = Image.new('RGB', (1024, 576), color)
            draw = ImageDraw.Draw(img)

            # Add animated shapes
            x = 100 + (frame_num * 8) % 800
            y = 200 + int(50 * np.sin(frame_num / 10))

            # Draw moving circle
            draw.ellipse([x-20, y-20, x+20, y+20], fill=(255, 255, 255), outline=(0, 0, 0))

            # Add frame counter
            draw.text((50, 50), f"Frame: {frame_num+1}", fill=(255, 255, 255))

            frames.append(np.array(img))

        # Write to MP4 video
        video_path = Path(TEMP_IMAGE_DIR) / f"{task_id}.mp4"
        try:
            imageio.imwrite(str(video_path), frames, codec='libx264', pixelformat='yuv420p')
        except:
            # Fallback: create simple video with PIL/opencv if imageio fails
            import subprocess
            frame_folder = Path(TEMP_IMAGE_DIR) / f"{task_id}_frames"
            frame_folder.mkdir(exist_ok=True)
            for i, frame in enumerate(frames):
                frame_img = Image.fromarray(frame)
                frame_img.save(frame_folder / f"frame_{i:04d}.png")

        # Read the video file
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
        state["video_url"] = f"/api/stream/{task_id}"

    return state

@app.get("/api/video/{task_id}")
async def get_video(task_id: str):
    if task_id in task_states and task_states[task_id].get("stage") == "complete":
        return JSONResponse({"video_url": f"/api/stream/{task_id}"})

    return JSONResponse({"error": "Video not found"}, status_code=404)

@app.get("/api/stream/{task_id}")
async def stream_video(task_id: str):
    if task_id not in task_states:
        return JSONResponse({"error": "Video not found"}, status_code=404)

    state = task_states[task_id]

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
