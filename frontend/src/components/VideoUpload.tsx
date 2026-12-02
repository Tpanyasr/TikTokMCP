
import { useState } from 'react'

export default function VideoUpload() {
  const [file, setFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [message, setMessage] = useState('')
  const [publishId, setPublishId] = useState('')

  async function handleUpload() {
    if (!file || uploading) return

    setUploading(true)
    setMessage('Uploading video...')
    setPublishId('')

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch('/api/tiktok/upload', {
        method: 'POST',
        body: formData,
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Upload failed')
      }

      setPublishId(data.publish_id)
      setMessage('Video transferred! Check processing status.')
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : 'Upload failed'
      )
    } finally {
      setUploading(false)
    }
  }

  async function checkStatus() {
    try {
      const response = await fetch(
        `/api/tiktok/upload/${encodeURIComponent(publishId)}`
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Status request failed')
      }

      setMessage(
        `TikTok status: ${data.status || 'Unknown'}`
      )
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : 'Status request failed'
      )
    }
  }

  return (
    <section>
      <h2>Upload Video</h2>

      <input
        type="file"
        accept="video/mp4"
        disabled={uploading}
        onChange={(event) => {
          setFile(event.target.files?.[0] || null)
          setPublishId('')
          setMessage('')
        }}
      />

      {file && (
        <p>
          {file.name} — {(file.size / 1_000_000).toFixed(2)} MB
        </p>
      )}

      <button
        onClick={handleUpload}
        disabled={!file || uploading}
      >
        {uploading ? 'Uploading...' : 'Upload to TikTok'}
      </button>

      {message && <p>{message}</p>}

      {publishId && (
        <div>
          <p>Publish ID: {publishId}</p>
          <button onClick={checkStatus}>
            Check Upload Status
          </button>
        </div>
      )}
    </section>
  )
}
