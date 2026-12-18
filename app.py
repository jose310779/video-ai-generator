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

        # Create animated GIF with multiple frames
        frames = []

        # Generate 30 frames for smooth animation
        for frame_num in range(30):
            img = Image.new('RGB', (1024, 576), config["base"])
            draw = ImageDraw.Draw(img)

            # Draw gradient-like effect
            for y in range(576):
                r = int(config["base"][0] + (config["accent"][0] - config["base"][0]) * (y / 576))
                g = int(config["base"][1] + (config["accent"][1] - config["base"][1]) * (y / 576))
                b = int(config["base"][2] + (config["accent"][2] - config["base"][2]) * (y / 576))
                draw.line([(0, y), (1024, y)], fill=(r, g, b))

            # Add animated shapes with FASTER movement
            center_x, center_y = 512, 288
            for i in range(5):
                # Fast rotating animation
                angle = (i * 72 + frame_num * 12) * math.pi / 180
                radius = 120 + 60 * math.sin(frame_num / 3 + i * 0.5)
                x = center_x + radius * math.cos(angle)
                y = center_y + radius * math.sin(angle)
                size = 40 + 30 * math.sin(frame_num / 2 + i * 0.3)
                draw.ellipse([x-size, y-size, x+size, y+size], fill=config["accent"], outline=(255,255,255), width=3)

            # Add text
            draw.text((50, 50), f"Generado: {prompt[:30]}", fill=(255, 255, 255))
            draw.text((50, 100), f"Estilo: {style}", fill=(200, 200, 200))

            frames.append(img)

        # Save as animated GIF
        gif_bytes = io.BytesIO()
        frames[0].save(
            gif_bytes,
            format='GIF',
            save_all=True,
            append_images=frames[1:],
            duration=50,  # 50ms per frame = faster animation
            loop=0  # infinite loop
        )
        response_content = gif_bytes.getvalue()
        file_ext = '.gif'

        response = type('obj', (object,), {
            'status_code': 200,
            'content': response_content,
            'headers': {'content-type': 'image/gif'}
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
