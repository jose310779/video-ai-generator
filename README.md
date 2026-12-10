# 🎬 Video AI Generator

Genera videos increíbles usando IA - **100% GRATIS**, sin suscripciones, sin límites.

## ✨ Características

- 🎥 Generación de videos desde texto (Text-to-Video)
- 🎨 Basado en Stable Diffusion
- 🚀 Interfaz web moderna y fácil de usar
- ⚡ Rápido (si tienes GPU)
- 🔒 Totalmente privado - todo corre en tu máquina
- 💰 Completamente gratis

## 📋 Requisitos

### Hardware
- **CPU**: Intel/AMD moderno (Core i5+ / Ryzen 5+)
- **RAM**: 8GB mínimo (16GB recomendado)
- **GPU**: NVIDIA con CUDA (opcional pero muy recomendado)
  - RTX 3060 → 2-3 minutos por video
  - RTX 3080 → 30 segundos por video
  - CPU únicamente → 20-30 minutos por video

### Software
- Python 3.9+
- Node.js 18+
- Git

## 🚀 Instalación Rápida

### 1. Clonar y navegar
```bash
cd video-ai-generator
```

### 2. Backend Setup

```bash
cd backend

# Crear entorno virtual
python -m venv venv

# Activar entorno
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt

# Descargar modelo (primera vez, ~4GB)
python -c "from diffusers import StableDiffusionPipeline; StableDiffusionPipeline.from_pretrained('runwayml/stable-diffusion-v1-5')"

# Iniciar servidor
python main.py
```

El backend estará en `http://localhost:8000`

### 3. Frontend Setup

```bash
cd ../frontend

# Instalar dependencias
npm install

# Iniciar dev server
npm run dev
```

Abre `http://localhost:3000` en tu navegador.

## 💡 Cómo usar

1. **Describe tu video**: Escribe qué quieres que genere
2. **Ajusta parámetros**: Número de frames, detalles negativas
3. **Genera**: Click en "Generar Video"
4. **Espera**: Depende de tu hardware (2-30 minutos)
5. **Descarga**: Tu video está listo

### Ejemplos de prompts

✅ **Buenos:**
- "Un gato naranja saltando sobre nubes, estilo Pixar 3D"
- "Atardecer tropical con palmeras, cámara lenta, 4K"
- "Nave espacial futurista volando sobre planetas"

❌ **Evitar:**
- Prompts demasiado complejos
- Referencias a personas reales o marcas
- Descripciones muy vagas

## 📊 Comparación con alternativas

| Característica | Nuestro Generador | Runway | Pika | Together |
|---|---|---|---|---|
| Costo | 🟢 Gratis | 🔴 $12-55/mes | 🔴 $10-50/mes | 🔴 Pago |
| Privacidad | 🟢 Local | 🟡 Cloud | 🟡 Cloud | 🔴 Cloud |
| Duración video | 🟢 Ilimitada | 🟡 Limitada | 🟡 Limitada | 🟡 Limitada |
| Velocidad GPU | 🟡 Buena | 🟢 Excelente | 🟢 Excelente | 🟢 Excelente |
| Facilidad | 🟡 Media | 🟢 Fácil | 🟢 Fácil | 🟡 Media |

## 🔧 Troubleshooting

### "CUDA out of memory"
```bash
# Reduce frames o usa CPU
# En video_generator.py, cambia:
self.device = "cpu"
```

### "Modelo muy lento"
- Instala CUDA si tienes GPU NVIDIA
- Reduce número de frames
- Usa prompts más simples

### "Port ya en uso"
```bash
# Backend en otro puerto:
python main.py --port 8001

# Frontend en otro puerto:
npm run dev -- --port 3001
```

## 🎯 Próximas mejoras

- [ ] Modelos más rápidos (SVD, OpenSora)
- [ ] Video upscaling
- [ ] Efectos y transiciones
- [ ] Integración con Eleven Labs para audio
- [ ] Generación por imágenes
- [ ] API deployment

## 📝 Licencia

MIT License - Úsalo libremente

## 🤝 Contribuir

¿Encontraste un bug? ¿Tienes una idea? Abre un issue.

## 💬 Comunidad

- Telegram: (coming soon)
- Discord: (coming soon)

---

**Hecho con ❤️ para creadores que aman la IA**
