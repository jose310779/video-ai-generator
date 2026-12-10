from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from app.api import routes
from app.services.video_generator import VideoGenerator

app = FastAPI(title="Video AI Generator", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize video generator
video_gen = VideoGenerator()

# Include routes
app.include_router(routes.router)

# Health check
@app.get("/health")
async def health():
    return {"status": "ok", "gpu_available": video_gen.has_gpu()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
