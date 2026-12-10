import os
import replicate
from fastapi import FastAPI, Form
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import uuid
import httpx

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN", "")
client = replicate.Client(api_token=REPLICATE_API_TOKEN)

task_states = {}

@app.get("/")
async def root():
    return FileResponse("index.html")

@app.get("/health")
async def health():
    return {"status": "ok"}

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
        output = client.run(
            "wavelet-ai/fast-text-to-video",
            input={"prompt": final_prompt}
        )

        video_url = output if isinstance(output, str) else (output[0] if isinstance(output, list) else str(output))

        task_states[task_id] = {
            "stage": "complete",
            "progress": 100,
            "video_url": video_url,
            "prompt": prompt,
            "style": style,
            "timestamp": __import__("datetime").datetime.now().isoformat()
        }
    except Exception as e:
        error_msg = "Error generando video"
        if "rate" in str(e).lower():
            error_msg = "Límite de velocidad alcanzado. Intenta en unos segundos."
        elif "token" in str(e).lower():
            error_msg = "Error de autenticación de API"

        task_states[task_id] = {
            "stage": "error",
            "progress": 0,
            "error": error_msg,
            "technical_error": str(e)
        }

    return {"task_id": task_id, "status": "generating"}

@app.get("/api/status/{task_id}")
async def get_status(task_id: str):
    if task_id not in task_states:
        return {"status": "not_found"}

    state = dict(task_states[task_id])
    # Si hay video_url, devolver la URL del proxy en lugar de la URL original
    if "video_url" in state and state.get("stage") == "complete":
        state["video_url"] = f"/api/stream/{task_id}"

    return state

@app.get("/api/video/{task_id}")
async def get_video(task_id: str):
    if task_id in task_states and "video_url" in task_states[task_id]:
        video_url = task_states[task_id]["video_url"]
        return JSONResponse({"video_url": f"/api/stream/{task_id}"})

    return JSONResponse({"error": "Video not found"}, status_code=404)

@app.get("/api/stream/{task_id}")
async def stream_video(task_id: str):
    if task_id not in task_states or "video_url" not in task_states[task_id]:
        return JSONResponse({"error": "Video not found"}, status_code=404)

    video_url = task_states[task_id]["video_url"]

    async with httpx.AsyncClient() as client:
        response = await client.get(video_url)
        return StreamingResponse(
            iter([response.content]),
            media_type="video/mp4",
            headers={"Content-Disposition": "inline"}
        )
