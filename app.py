import os
import requests
from fastapi import FastAPI, Form
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uuid
import asyncio
import tempfile
from pathlib import Path

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

HF_API_TOKEN = os.getenv("HF_API_TOKEN", "")
TEMP_VIDEO_DIR = tempfile.mkdtemp()

task_states = {}

# Servir archivos estáticos
static_path = Path(__file__).parent
if (static_path / "index.html").exists():
    @app.get("/")
    async def root():
        return FileResponse(static_path / "index.html")
else:
    # Fallback si no encuentra index.html
    @app.get("/")
    async def root():
        return {"status": "App running. index.html not found in static path"}

@app.get("/health")
async def health():
    return {"status": "ok"}

async def generate_video_hf(task_id: str, prompt: str, style: str):
    """Generate video using Hugging Face API"""
    style_prompts = {
        "realistic": "",
        "anime": ", anime style, vibrant colors",
        "3d": ", 3D rendered, digital art",
        "cyberpunk": ", cyberpunk style, neon lights, futuristic",
        "cinematic": ", cinematic lighting, professional shot",
        "nature": ", natural environment, wildlife, outdoor scenery",
        "fantasy": ", fantasy style, magical, mystical, epic",
        "horror": ", dark atmosphere, horror style, creepy",
        "retro": ", retro 80s style, vintage, nostalgia",
        "abstract": ", abstract art, colorful, modern, geometric patterns"
    }

    final_prompt = prompt + style_prompts.get(style, "")

    try:
        # Usar Hugging Face Inference API con modelo ZeroScope
        url = "https://api-inference.huggingface.co/models/cerspense/zeroscope_v2_576w"
        headers = {}
        if HF_API_TOKEN:
            headers["Authorization"] = f"Bearer {HF_API_TOKEN}"

        payload = {"inputs": final_prompt}

        response = requests.post(url, headers=headers, json=payload, timeout=120)

        if response.status_code == 200:
            # Guardar video temporalmente
            video_data = response.content
            video_path = Path(TEMP_VIDEO_DIR) / f"{task_id}.mp4"

            with open(video_path, 'wb') as f:
                f.write(video_data)

            task_states[task_id] = {
                "stage": "complete",
                "progress": 100,
                "video_path": str(video_path),
                "prompt": prompt,
                "style": style,
                "timestamp": __import__("datetime").datetime.now().isoformat()
            }
        else:
            raise Exception(f"HF API error: {response.status_code}")

    except Exception as e:
        error_msg = "Error generando video"
        if "timeout" in str(e).lower():
            error_msg = "El video tardó demasiado. Intenta con un prompt más corto."
        elif "rate" in str(e).lower():
            error_msg = "Límite de velocidad alcanzado. Intenta en unos segundos."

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

    # Generar video en background
    asyncio.create_task(generate_video_hf(task_id, prompt, style))

    return {"task_id": task_id, "status": "generating"}

@app.get("/api/status/{task_id}")
async def get_status(task_id: str):
    if task_id not in task_states:
        return {"status": "not_found"}

    state = dict(task_states[task_id])
    # Limpiar campos internos
    state.pop("video_path", None)
    # Devolver URL del stream si está completo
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

    if state.get("stage") != "complete" or "video_path" not in state:
        return JSONResponse({"error": "Video not ready"}, status_code=404)

    video_path = state["video_path"]

    if not Path(video_path).exists():
        return JSONResponse({"error": "Video file not found"}, status_code=404)

    return FileResponse(
        video_path,
        media_type="video/mp4",
        headers={"Content-Disposition": "inline"}
    )
