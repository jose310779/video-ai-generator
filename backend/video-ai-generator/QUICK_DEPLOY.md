# ⚡ Quick Deploy to Hugging Face Spaces (5 minutos)

## Paso 1: Preparar el proyecto

```bash
cd video-ai-generator

# Build React frontend
cd frontend
npm run build
cd ..

# Verifica que existe frontend/dist
ls frontend/dist/
```

## Paso 2: Crear Space en Hugging Face

1. Abre [huggingface.co/spaces](https://huggingface.co/spaces)
2. Click "Create new Space"
3. Llena:
   - **Owner:** Tu username
   - **Space name:** `video-ai-generator`
   - **Space type:** `Docker`
   - **Visibility:** `Public`
4. Click "Create Space"

## Paso 3: Push del código

```bash
# Clonar el Space vacío
git clone https://huggingface.co/spaces/TU_USERNAME/video-ai-generator
cd video-ai-generator

# Copiar archivos del proyecto
cp -r ../video-ai-generator/{app.py,Dockerfile,.dockerignore,requirements-deploy.txt,frontend} .
mv requirements-deploy.txt requirements.txt

# Push a HF
git add .
git commit -m "🚀 Initial deployment"
git push
```

## Paso 4: ¡Listo! 🎉

Espera 2-3 minutos. Luego visita:
```
https://huggingface.co/spaces/TU_USERNAME/video-ai-generator
```

---

## 🔧 Troubleshooting

### "Build failed"
- Verifica que `frontend/dist/` existe
- Revisa los logs en "Logs" tab del Space

### "Port already in use"
- HF Spaces usa puerto 7860 automáticamente
- El app.py lee de `$PORT` env var

### App no carga
- Verifica `Dockerfile`
- Revisa que `requirements.txt` está correcto
- Check `app.py` tiene `@app.get("/")`

---

## 📊 Resultado Final

✅ App corriendo en Hugging Face Spaces
✅ URL pública compartible
✅ 100% gratis
✅ Uptime 24/7

---

## 🚀 Próximos pasos

Después del deploy:

1. **Agregar Stable Diffusion real:**
   - Instalar torch en requirements.txt
   - Usar `main.py` en lugar de `app.py`
   - Nota: Requerirá más recursos (HF Spaces Pro)

2. **Custom dominio:**
   - Configurar en Space settings

3. **Agregar Eleven Labs audio:**
   - Integrar API de tu cuenta existente

---

**¿Necesitas ayuda?** 
- Deja un comentario en este Space
- Abre un issue en GitHub
