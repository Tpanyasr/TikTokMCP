
import { useEffect, useState } from 'react'
import './App.css'
import VideoUpload from './components/VideoUpload'

interface TikTokProfile {
  open_id: string
  display_name: string
  avatar_url: string
}

function App() {
  const [backendStatus, setBackendStatus] =
    useState('Checking...')

  const [account, setAccount] =
    useState<{ profile: TikTokProfile; csrf_token: string } | null>(null)
  const profile = account?.profile

  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetch('/api/health')
      .then((res) => {
        if (!res.ok) throw new Error()
        return res.json()
      })
      .then((data) => setBackendStatus(data.status))
      .catch(() => setBackendStatus('Disconnected'))

    fetch('/api/tiktok/profile')
      .then((res) => {
        if (!res.ok) throw new Error()
        return res.json()
      })
      .then((data) => {
        if (data.connected) {
          setAccount(data)
        }
      })
      .catch(() => setAccount(null))
      .finally(() => setLoading(false))
  }, [])

  function connectTikTok() {
    window.location.href = '/api/auth/tiktok'
  }

  return (
    <main>
      <h1>ParPar</h1>
      <p>MCP-powered TikTok content automation</p>

      <h2>System Status</h2>
      <p>Frontend: Online</p>
      <p>Backend: {backendStatus}</p>
      <p>MCP Server: Not Configured</p>
      <p>AI Agent: Not Configured</p>

      <hr />

      <h2>TikTok Account</h2>

      {loading ? (
        <p>Checking connection...</p>
      ) : profile ? (
        <div>
          <img
            src={profile.avatar_url}
            alt="TikTok profile"
            width={80}
            height={80}
            style={{ borderRadius: '50%' }}
          />
          <h3>{profile.display_name}</h3>
          <p style={{ color: 'green' }}>
            TikTok Connected
          </p>
        </div>
      ) : (
        <div>
          <p>TikTok: Not Connected</p>
          <button onClick={connectTikTok}>
            Connect TikTok
          </button>
        </div>
      )}
      {account && <VideoUpload csrfToken={account.csrf_token} />}
    </main>
  )
}

export default App
