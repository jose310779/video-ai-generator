import { useState, useEffect } from 'react'
import axios from 'axios'
import './App.css'

function App() {
  const [prompt, setPrompt] = useState('')
  const [negativePrompt, setNegativePrompt] = useState('')
  const [loading, setLoading] = useState(false)
  const [taskId, setTaskId] = useState(null)
  const [videoPath, setVideoPath] = useState(null)
  const [status, setStatus] = useState('')
  const [error, setError] = useState('')
  const [history, setHistory] = useState([])
  const [showGallery, setShowGallery] = useState(false)

  useEffect(() => {
    const saved = localStorage.getItem('videoHistory')
    if (saved) {
      setHistory(JSON.parse(saved))
    }
  }, [])

  const saveToHistory = (newVideo) => {
    const updated = [newVideo, ...history].slice(0, 10)
    setHistory(updated)
    localStorage.setItem('videoHistory', JSON.stringify(updated))
  }

  const handleGenerateVideo = async (e) => {
    e.preventDefault()
    setError('')

    if (!prompt.trim()) {
      setError('Por favor describe el video que quieres generar')
      return
    }

    setLoading(true)
    setShowGallery(false)

    try {
      const formData = new FormData()
      formData.append('prompt', prompt)
      formData.append('negative_prompt', negativePrompt)

      const response = await axios.post('/api/generate-video', formData)
      const newTaskId = response.data.task_id

      setTaskId(newTaskId)
      setStatus('🔄 Generando video...')

      const interval = setInterval(async () => {
        try {
          const statusRes = await axios.get(`/api/status/${newTaskId}`)

          if (statusRes.data.stage === 'complete') {
            clearInterval(interval)
            setStatus('✅ ¡Video generado!')
            const videoUrl = `/api/video/${newTaskId}`
            setVideoPath(videoUrl)

            saveToHistory({
              id: newTaskId,
              prompt: prompt,
              videoPath: videoUrl,
              timestamp: new Date().toLocaleString()
            })

            setLoading(false)
          } else {
            const progress = Math.round(statusRes.data.progress || 0)
            const stages = {
              'loading_model': '📦 Cargando modelo',
              'generating_frames': '🎨 Generando frames',
              'creating_video': '🎬 Creando video'
            }
            setStatus(`${stages[statusRes.data.stage] || '⏳'} (${progress}%)`)
          }
        } catch (err) {
          console.error('Error polling status:', err)
        }
      }, 2000)
    } catch (err) {
      setError(err.response?.data?.detail || 'Error generating video')
      setLoading(false)
    }
  }

  const handleDownload = () => {
    if (videoPath) {
      const link = document.createElement('a')
      link.href = videoPath
      link.download = `video_${taskId}.mp4`
      link.click()
    }
  }

  const handleShare = async () => {
    if (navigator.share && videoPath) {
      try {
        await navigator.share({
          title: 'Mi Video Generado con IA',
          text: prompt,
          url: window.location.href
        })
      } catch (err) {
        console.log('Share cancelled')
      }
    }
  }

  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <h1>🎬 Mi App de Videos</h1>
          <p>Crea videos con IA</p>
          <div className="header-buttons">
            <button className="header-btn" onClick={() => setShowGallery(!showGallery)}>
              📸 Galería ({history.length})
            </button>
            <button className="header-btn" onClick={() => window.scrollTo(0, 500)}>
              📝 Crear
            </button>
          </div>
        </div>
      </header>

      <main className="container">
        <div className="form-section">
          <form onSubmit={handleGenerateVideo} className="video-form">
            {error && <div className="error-message">{error}</div>}

            <div className="form-group">
              <label>¿Qué video quieres crear?</label>
              <textarea
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Ej: Un gato jugando en la nieve, estilo cinematográfico"
                rows="3"
              />
            </div>

            <div className="form-group">
              <label>¿Qué quieres evitar? (opcional)</label>
              <textarea
                value={negativePrompt}
                onChange={(e) => setNegativePrompt(e.target.value)}
                placeholder="Ej: feo, borroso, distorsión"
                rows="2"
              />
            </div>

            <button type="submit" disabled={loading} className="btn-primary">
              {loading ? '⏳ Generando...' : '🚀 Generar Ahora'}
            </button>
          </form>
        </div>

        {status && (
          <div className="status-section">
            <div className="progress-bar">
              <div className="progress-fill"></div>
            </div>
            <p className="status-text">{status}</p>
          </div>
        )}

        {videoPath && (
          <div className="video-section">
            <h2>✅ ¡Video Generado!</h2>
            <video controls className="video-player">
              <source src={videoPath} type="video/mp4" />
            </video>

            <div className="video-actions">
              <button onClick={handleDownload} className="btn-secondary">
                ⬇️ Descargar
              </button>
              <button onClick={handleShare} className="btn-secondary">
                📤 Compartir
              </button>
              <button onClick={() => setShowGallery(!showGallery)} className="btn-secondary">
                📸 Ver Galería
              </button>
            </div>
          </div>
        )}

        {showGallery && history.length > 0 && (
          <div className="gallery-section">
            <h2>📸 Galería</h2>
            <div className="gallery-grid">
              {history.map((item, idx) => (
                <div key={idx} className="gallery-item">
                  <video src={item.videoPath} controls />
                  <p>{item.prompt.substring(0, 50)}...</p>
                  <small>{item.timestamp}</small>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>

      <footer className="footer">
        <p>🤖 Powered by Stable Diffusion | 💬 Completely Free | 🔒 Open Source</p>
      </footer>
    </div>
  )
}

export default App
