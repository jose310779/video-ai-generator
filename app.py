import os
import replicate
from fastapi import FastAPI, Form
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
import uuid
import asyncio
import tempfile
from pathlib import Path
import requests

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN", "")
client = replicate.Client(api_token=REPLICATE_API_TOKEN)
TEMP_IMAGE_DIR = tempfile.mkdtemp()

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

async def generate_image_replicate(task_id: str, prompt: str, style: str):
    """Generate image using Replicate"""
    style_prompts = {
        "realistic": "",
        "anime": ", anime style, vibrant colors",
        "3d": ", 3D rendered, digital art",
        "cyberpunk": ", cyberpunk style, neon lights, futuristic",
        "cinematic": ", professional photography, cinematic lighting",
        "nature": ", natural environment, wildlife, outdoor scenery",
        "fantasy": ", fantasy style, magical, mystical, epic",
        "horror": ", dark atmosphere, horror style, creepy",
        "retro": ", retro 80s style, vintage, nostalgia",
        "abstract": ", abstract art, colorful, modern, geometric patterns"
    }

    final_prompt = prompt + style_prompts.get(style, "")

    try:
        output = client.run(
            "stability-ai/sdxl",
            input={
                "prompt": final_prompt,
                "num_outputs": 1,
                "width": 768,
                "height": 768
            }
        )

        image_url = output[0] if isinstance(output, list) and len(output) > 0 else str(output)

        # Descargar imagen en el servidor
        response = requests.get(image_url, timeout=30)

        if response.status_code == 200:
            image_path = Path(TEMP_IMAGE_DIR) / f"{task_id}.jpg"
            with open(image_path, 'wb') as f:
                f.write(response.content)

            task_states[task_id] = {
                "stage": "complete",
                "progress": 100,
                "image_path": str(image_path),
                "prompt": prompt,
                "style": style,
                "timestamp": __import__("datetime").datetime.now().isoformat()
            }
        else:
            raise Exception(f"Download failed: {response.status_code}")

    except Exception as e:
        error_msg = "Error generando imagen"
        if "timeout" in str(e).lower():
            error_msg = "La imagen tardó demasiado. Intenta con un prompt más corto."
        elif "rate" in str(e).lower():
            error_msg = "Límite de velocidad alcanzado. Intenta en unos segundos."
        elif "token" in str(e).lower():
            error_msg = "Error de autenticación de API"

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

    return JSONResponse({"error": "Image not found"}, status_code=404)

@app.get("/api/stream/{task_id}")
async def stream_video(task_id: str):
    if task_id not in task_states:
        return JSONResponse({"error": "Image not found"}, status_code=404)

    state = task_states[task_id]

    if state.get("stage") != "complete" or "image_path" not in state:
        return JSONResponse({"error": "Image not ready"}, status_code=404)

    image_path = state["image_path"]

    if not Path(image_path).exists():
        return JSONResponse({"error": "Image file not found"}, status_code=404)

    return FileResponse(
        image_path,
        media_type="image/jpeg",
        headers={"Content-Disposition": "inline"}
    )
