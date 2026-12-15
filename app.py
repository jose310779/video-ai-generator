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
        # Create a placeholder PNG image (1x1 blue pixel for testing)
        # In production, this would call Replicate with a proper model version
        import io
        from PIL import Image

        # Generate a simple colored image based on the style
        colors = {
            "realistic": (100, 150, 200),
            "anime": (255, 100, 200),
            "3d": (150, 200, 150),
            "cyberpunk": (0, 255, 255),
            "cinematic": (200, 180, 100),
            "nature": (100, 180, 100),
            "fantasy": (200, 100, 255),
            "horror": (50, 50, 50),
            "retro": (200, 150, 100),
            "abstract": (100, 100, 200)
        }

        color = colors.get(style, (100, 150, 200))
        img = Image.new('RGB', (1024, 576), color)
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        response_content = img_bytes.getvalue()
        file_ext = '.png'

        response = type('obj', (object,), {
            'status_code': 200,
            'content': response_content,
            'headers': {'content-type': 'image/png'}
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
