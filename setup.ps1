# Video AI Generator - Setup Windows

Write-Host "🎬 Video AI Generator - Setup" -ForegroundColor Cyan
Write-Host "===============================" -ForegroundColor Cyan

# Backend setup
Write-Host "📦 Configurando Backend..." -ForegroundColor Yellow
cd backend

# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Download model
Write-Host "⏳ Descargando modelo Stable Diffusion (esto toma ~5 minutos)..." -ForegroundColor Yellow
python -c "from diffusers import StableDiffusionPipeline; StableDiffusionPipeline.from_pretrained('runwayml/stable-diffusion-v1-5')"

cd ..

# Frontend setup
Write-Host "⚛️  Configurando Frontend..." -ForegroundColor Yellow
cd frontend

npm install

cd ..

Write-Host "✅ Setup completo!" -ForegroundColor Green
Write-Host ""
Write-Host "Para iniciar:" -ForegroundColor Cyan
Write-Host "1. Terminal 1 - Backend:" -ForegroundColor Yellow
Write-Host "   cd backend && venv\Scripts\Activate.ps1 && python main.py"
Write-Host ""
Write-Host "2. Terminal 2 - Frontend:" -ForegroundColor Yellow
Write-Host "   cd frontend && npm run dev"
Write-Host ""
Write-Host "Luego abre: http://localhost:3000" -ForegroundColor Green
