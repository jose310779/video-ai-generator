#!/bin/bash

echo "🎬 Video AI Generator - Setup"
echo "==============================="

# Backend setup
echo "📦 Configurando Backend..."
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Download model
echo "⏳ Descargando modelo Stable Diffusion (esto toma ~5 minutos)..."
python -c "from diffusers import StableDiffusionPipeline; StableDiffusionPipeline.from_pretrained('runwayml/stable-diffusion-v1-5')"

cd ..

# Frontend setup
echo "⚛️  Configurando Frontend..."
cd frontend

npm install

cd ..

echo "✅ Setup completo!"
echo ""
echo "Para iniciar:"
echo "1. Terminal 1 - Backend:"
echo "   cd backend && source venv/bin/activate && python main.py"
echo ""
echo "2. Terminal 2 - Frontend:"
echo "   cd frontend && npm run dev"
echo ""
echo "Luego abre: http://localhost:3000"
