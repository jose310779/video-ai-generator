# ⚡ Quick Start - Iniciar en 5 minutos

## Windows

```powershell
# 1. Ir a la carpeta
cd video-ai-generator

# 2. Ejecutar setup (descarga ~4GB del modelo)
.\setup.ps1

# 3. En Terminal 1:
cd backend
venv\Scripts\Activate.ps1
python main.py

# 4. En Terminal 2:
cd frontend
npm run dev

# 5. Abre: http://localhost:3000
```

## Mac / Linux

```bash
# 1. Ir a la carpeta
cd video-ai-generator

# 2. Ejecutar setup (descarga ~4GB del modelo)
bash setup.sh

# 3. En Terminal 1:
cd backend
source venv/bin/activate
python main.py

# 4. En Terminal 2:
cd frontend
npm run dev

# 5. Abre: http://localhost:3000
```

## Sin GPU (muy lento, pero funciona)

Si no tienes GPU NVIDIA, edita `backend/app/services/video_generator.py` línea 15:

```python
# Cambiar esto:
self.device = "cuda" if torch.cuda.is_available() else "cpu"

# Por esto:
self.device = "cpu"
```

**Nota**: CPU tomará 15-30 minutos por video.

## Verificar GPU

```python
python -c "import torch; print('GPU:', torch.cuda.is_available())"
```

Si dice `True` → ¡Tienes GPU lista! 🚀
Si dice `False` → Usará CPU (lento pero funciona)

## Troubleshooting rápido

| Problema | Solución |
|---|---|
| `ModuleNotFoundError` | Asegúrate de activar venv |
| `CUDA out of memory` | Reduce frames a 8 o usa CPU |
| `Port 3000 en uso` | `npm run dev -- --port 3001` |
| `Port 8000 en uso` | `python main.py --port 8001` |
| Modelo no descarga | `pip install -U diffusers transformers` |

## ¿Primera vez?

1. El primer inicio descarga el modelo (~4GB) - **espera 5-10 min**
2. La primera generación es más lenta (compila CUDA si tienes GPU)
3. Los videos se guardan en `backend/output/`

**¡Listo! Genera tu primer video 🎬**
