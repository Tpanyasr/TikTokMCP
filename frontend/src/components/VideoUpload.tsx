
import { useEffect, useRef, useState } from 'react'

interface UploadRecord {
  publish_id: string
  status: string
  filename: string
  size: number
  sha256: string
  created_at: number
}

interface PreparedUpload {
  approval_id: string
  filename: string
  size: number
  sha256: string
}

export default function VideoUpload({ csrfToken }: { csrfToken: string }) {
  const [file, setFile] = useState<File | null>(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [preparing, setPreparing] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [approved, setApproved] = useState(false)
  const [prepared, setPrepared] = useState<PreparedUpload | null>(null)
  const [message, setMessage] = useState('')
  const [publishId, setPublishId] = useState('')
  const [uploads, setUploads] = useState<UploadRecord[]>([])
  const previewUrlRef = useRef('')

  useEffect(() => {
    return () => {
      if (previewUrlRef.current) {
        URL.revokeObjectURL(previewUrlRef.current)
      }
    }
  }, [])

  async function prepareUpload() {
    if (!file || preparing) return

    setPreparing(true)
    setMessage('Preparing upload...')
    setPrepared(null)
    setApproved(false)

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch('/api/tiktok/upload/prepare', {
        method: 'POST',
        headers: { 'X-CSRF-Token': csrfToken },
        body: formData,
      })
      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.detail || 'Could not prepare upload')
      }
      setPrepared(data)
      setMessage('Review the preview, then explicitly approve this exact file.')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Preparation failed')
    } finally {
      setPreparing(false)
    }
  }

  async function handleUpload() {
    if (!prepared || !approved || uploading) return

    setUploading(true)
    setMessage('Uploading video...')
    setPublishId('')

    try {
      const response = await fetch('/api/tiktok/upload', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRF-Token': csrfToken,
        },
        body: JSON.stringify({ approval_id: prepared.approval_id }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Upload failed')
      }

      setPublishId(data.publish_id)
      setMessage('Video transferred! Check processing status.')
      await refreshUploads()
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
      await refreshUploads()
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : 'Status request failed'
      )
    }
  }

  async function refreshUploads() {
    try {
      const response = await fetch('/api/tiktok/uploads')
      const data = await response.json()
      if (response.ok) {
        setUploads(data.uploads)
      }
    } catch {
      setMessage('Could not refresh upload history')
    }
  }

  useEffect(() => {
    refreshUploads()
  }, [])

  return (
    <section>
      <h2>Upload Video</h2>

      <input
        type="file"
        accept="video/mp4"
        disabled={preparing || uploading}
        onChange={(event) => {
          const nextFile = event.target.files?.[0] || null
          if (previewUrlRef.current) {
            URL.revokeObjectURL(previewUrlRef.current)
            previewUrlRef.current = ''
          }
          setFile(nextFile)
          if (nextFile) {
            previewUrlRef.current = URL.createObjectURL(nextFile)
            setPreviewUrl(previewUrlRef.current)
          } else {
            setPreviewUrl('')
          }
          setPublishId('')
          setMessage('')
          setPrepared(null)
          setApproved(false)
        }}
      />

      {file && (
        <>
          <p>
            {file.name} — {(file.size / 1_000_000).toFixed(2)} MB
          </p>
          {previewUrl && (
            <video
              src={previewUrl}
              controls
              width={320}
              style={{ maxWidth: '100%' }}
            />
          )}
        </>
      )}

      <button
        onClick={prepareUpload}
        disabled={!file || preparing || uploading}
      >
        {preparing ? 'Preparing...' : 'Prepare Upload'}
      </button>

      {prepared && (
        <div>
          <p>Prepared: {prepared.filename} ({prepared.sha256.slice(0, 12)}...)</p>
          <label>
            <input
              type="checkbox"
              checked={approved}
              onChange={(event) => setApproved(event.target.checked)}
              disabled={uploading}
            />{' '}
            I approve uploading this exact prepared video to TikTok inbox
          </label>
          <br />
          <button
            onClick={handleUpload}
            disabled={!approved || uploading}
          >
            {uploading ? 'Uploading...' : 'Upload Approved Video'}
          </button>
        </div>
      )}

      {message && <p>{message}</p>}

      {publishId && (
        <div>
          <p>Publish ID: {publishId}</p>
          <button onClick={checkStatus}>
            Check Upload Status
          </button>
        </div>
      )}

      {uploads.length > 0 && (
        <div>
          <h3>Uploads in this session</h3>
          <ul>
            {uploads.map((upload) => (
              <li key={upload.publish_id}>
                {upload.filename}: {upload.status} ({upload.publish_id})
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
