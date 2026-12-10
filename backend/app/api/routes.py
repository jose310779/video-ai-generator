from fastapi import APIRouter, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import FileResponse
import os
import uuid
from app.services.video_generator import VideoGenerator

router = APIRouter(prefix="/api", tags=["video"])
video_gen = VideoGenerator()

@router.post("/generate-video")
async def generate_video(
    prompt: str = Form(...),
    negative_prompt: str = Form(default=""),
    num_frames: int = Form(default=16),
    background_tasks: BackgroundTasks = None
):
    """Generate video from text prompt"""
    task_id = str(uuid.uuid4())

    # Generate video (this will be async)
    video_path = await video_gen.generate_video(
        prompt=prompt,
        negative_prompt=negative_prompt,
        num_frames=num_frames,
        task_id=task_id
    )

    return {
        "task_id": task_id,
        "status": "generating",
        "prompt": prompt,
        "video_path": video_path
    }

@router.get("/video/{task_id}")
async def get_video(task_id: str):
    """Download generated video"""
    video_path = f"output/{task_id}.mp4"
    if os.path.exists(video_path):
        return FileResponse(
            path=video_path,
            media_type="video/mp4",
            filename=f"video_{task_id}.mp4"
        )
    return {"error": "Video not found"}

@router.get("/status/{task_id}")
async def get_status(task_id: str):
    """Get generation status"""
    return video_gen.get_status(task_id)
