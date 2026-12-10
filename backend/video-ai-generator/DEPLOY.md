# 🚀 Deploy to Hugging Face Spaces

## Option 1: Manual Deploy (Recommended for first time)

### 1. Create a Space on Hugging Face

1. Go to [huggingface.co/spaces](https://huggingface.co/spaces)
2. Click "Create new Space"
3. Fill in:
   - **Space name:** `video-ai-generator`
   - **Space type:** `Docker`
   - **Visibility:** `Public` (or Private)
4. Click "Create Space"

### 2. Clone the Space locally

```bash
git clone https://huggingface.co/spaces/YOUR_USERNAME/video-ai-generator
cd video-ai-generator
```

### 3. Copy project files

Copy these files from the main project:
```
app.py
requirements-deploy.txt (rename to requirements.txt)
frontend/dist/  (the built React app)
```

### 4. Create Dockerfile

Create `Dockerfile`:
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
```

### 5. Push to Hugging Face

```bash
git add .
git commit -m "Initial deployment"
git push
```

**Done!** Your Space will deploy automatically. Access it at:
```
https://huggingface.co/spaces/YOUR_USERNAME/video-ai-generator
```

---

## Option 2: Deploy with Docker

If you have Docker:

```bash
docker build -t video-ai-generator .
docker run -p 7860:7860 video-ai-generator
```

Then access at: `http://localhost:7860`

---

## Option 3: Deploy to Other Platforms

### Railway.app (Free tier available)
```bash
railway init
railway up
```

### Render (Free tier)
- Connect your GitHub repo
- Auto-deploys on push

### Vercel (Frontend only)
```bash
cd frontend
npm run build
vercel --prod
```

---

## 📊 Build Frontend Before Deploy

Make sure to build the React app:

```bash
cd frontend
npm run build
```

This creates `frontend/dist/` which is served by FastAPI.

---

## 🔐 Environment Variables

For production with real AI models, set:

```bash
DEVICE=cuda  # Use GPU if available
MODEL_ID=runwayml/stable-diffusion-v1-5
```

---

## ✅ Verification

After deploy, verify:

1. Visit your Space URL
2. Try generating a video
3. Check the status at `/health`

---

## 💬 Need Help?

- **Hugging Face Spaces Docs:** [hf.co/docs/hub/spaces](https://huggingface.co/docs/hub/spaces)
- **FastAPI Docs:** [fastapi.tiangolo.com](https://fastapi.tiangolo.com)
- **Our GitHub:** Add issues/discussions there
