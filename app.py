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
        import json
        import time

        # Style prompts for video generation
        style_prompts = {
            "realistic": "realistic, 4k, high quality, cinematic",
            "anime": "anime style, vibrant colors, animated",
            "3d": "3D rendered, digital art, smooth motion",
            "cyberpunk": "cyberpunk style, neon, futuristic, digital",
            "cinematic": "cinematic, professional shot, dramatic lighting",
            "nature": "natural landscape, outdoor, beautiful scenery",
            "fantasy": "fantasy style, magical, epic, fantasy world",
            "horror": "dark, horror style, scary, eerie atmosphere",
            "retro": "retro 80s style, vintage, nostalgic",
            "abstract": "abstract, colorful, modern, artistic"
        }

        style_suffix = style_prompts.get(style, "realistic, high quality")
        final_prompt = f"{prompt}. {style_suffix}"

        # Call Replicate API to generate video
        # Using HunyuanVideo which is a text-to-video model
        api_url = "https://api.replicate.com/v1/predictions"
        headers = {
            "Authorization": f"Token {REPLICATE_API_TOKEN}",
            "Content-Type": "application/json"
        }

        # Submit video generation request
        payload = {
            "version": "885f2a74a8c934beb5f8e88edcd1f5a2b9b53301d7f62c8d2ee5af33ca2de5fd",  # HunyuanVideo
            "input": {
                "prompt": final_prompt,
                "num_frames": 60,
                "width": 1024,
                "height": 576
            }
        }

        response = requests.post(api_url, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        prediction = response.json()
        prediction_id = prediction["id"]

        # Poll for completion (max 2 minutes)
        max_wait = 120
        start_time = time.time()

        while time.time() - start_time < max_wait:
            status_response = requests.get(
                f"https://api.replicate.com/v1/predictions/{prediction_id}",
                headers=headers,
                timeout=10
            )
            status_response.raise_for_status()
            status_data = status_response.json()

            if status_data["status"] == "succeeded":
                video_url = status_data.get("output")
                if video_url:
                    if isinstance(video_url, list) and len(video_url) > 0:
                        video_url = video_url[0]

                    # Download video
                    video_response = requests.get(video_url, timeout=120)
                    video_response.raise_for_status()
                    response_content = video_response.content
                    file_ext = '.mp4'
                    break
                else:
                    raise Exception("No video output received")
            elif status_data["status"] == "failed":
                error_msg = status_data.get("error", "Video generation failed")
                raise Exception(f"Video generation failed: {error_msg}")

            await asyncio.sleep(2)
        else:
            raise Exception("Video generation timed out")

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
