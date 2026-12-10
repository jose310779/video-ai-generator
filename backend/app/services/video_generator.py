import torch
import os
from pathlib import Path
from diffusers import StableDiffusionPipeline, DDIMScheduler
import cv2
import numpy as np
from PIL import Image

class VideoGenerator:
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model_id = "runwayml/stable-diffusion-v1-5"
        self.pipe = None
        self.status = {}

        # Create output directory
        Path("output").mkdir(exist_ok=True)

    def has_gpu(self):
        return torch.cuda.is_available()

    def _load_model(self):
        """Load Stable Diffusion model (lazy loading)"""
        if self.pipe is None:
            print(f"Loading model on {self.device}...")
            self.pipe = StableDiffusionPipeline.from_pretrained(
                self.model_id,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                safety_checker=None
            )
            self.pipe = self.pipe.to(self.device)
            self.pipe.scheduler = DDIMScheduler.from_config(self.pipe.scheduler.config)
            self.pipe.enable_attention_slicing()
            print("Model loaded!")

    async def generate_video(self, prompt: str, negative_prompt: str, num_frames: int, task_id: str):
        """Generate video from text prompt"""
        self.status[task_id] = {"stage": "loading_model", "progress": 0}

        self._load_model()

        self.status[task_id] = {"stage": "generating_frames", "progress": 10}

        # Generate frames
        frames = []
        for i in range(num_frames):
            self.status[task_id]["progress"] = 10 + (i / num_frames * 70)

            # Generate image
            image = self.pipe(
                prompt=prompt,
                negative_prompt=negative_prompt,
                num_inference_steps=20,
                guidance_scale=7.5,
            ).images[0]

            frames.append(np.array(image))

        self.status[task_id] = {"stage": "creating_video", "progress": 85}

        # Create video from frames
        video_path = f"output/{task_id}.mp4"
        self._create_video(frames, video_path)

        self.status[task_id] = {"stage": "complete", "progress": 100, "path": video_path}

        return video_path

    def _create_video(self, frames, output_path, fps=8):
        """Create video from frames"""
        frame_height, frame_width = frames[0].shape[:2]

        # Use OpenCV to create video
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (frame_width, frame_height))

        for frame in frames:
            # Convert RGB to BGR for OpenCV
            frame_bgr = cv2.cvtColor(frame.astype(np.uint8), cv2.COLOR_RGB2BGR)
            out.write(frame_bgr)

        out.release()
        print(f"Video saved: {output_path}")

    def get_status(self, task_id: str):
        """Get generation status"""
        return self.status.get(task_id, {"status": "not_found"})
