import { useState, useEffect, useRef } from 'react'
import { videosApi, jobsApi } from '../services/api'
import './Videos.css'

function Videos() {
  const [videos, setVideos] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [error, setError] = useState(null)
  const [dragActive, setDragActive] = useState(false)
  const fileInputRef = useRef(null)

  const fetchVideos = async () => {
    try {
      const response = await videosApi.list(1, 50)
      setVideos(response.data.items)
      setError(null)
    } catch (err) {
      setError('動画一覧の取得に失敗しました')
      console.error(err)
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchVideos()
    // Poll for updates
    const interval = setInterval(fetchVideos, 5000)
    return () => clearInterval(interval)
  }, [])

  const handleUpload = async (files) => {
    if (!files || files.length === 0) return

    const file = files[0]
    const ext = file.name.split('.').pop().toLowerCase()
    
    if (!['mp4', 'mkv'].includes(ext)) {
      setError('MP4またはMKV形式のファイルのみアップロード可能です')
      return
    }

    setIsUploading(true)
    setUploadProgress(0)
    setError(null)

    try {
      await videosApi.upload(file, (progress) => {
        setUploadProgress(progress)
      })
      await fetchVideos()
    } catch (err) {
      setError('アップロードに失敗しました')
      console.error(err)
    } finally {
      setIsUploading(false)
      setUploadProgress(0)
    }
  }

  const handleDrag = (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true)
    } else if (e.type === 'dragleave') {
      setDragActive(false)
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleUpload(e.dataTransfer.files)
    }
  }

  const handleFileSelect = (e) => {
    if (e.target.files && e.target.files[0]) {
      handleUpload(e.target.files)
    }
  }

  const handleDelete = async (videoId) => {
    if (!window.confirm('この動画を削除しますか？')) return

    try {
      await videosApi.delete(videoId)
      await fetchVideos()
    } catch (err) {
      setError('削除に失敗しました')
      console.error(err)
    }
  }

  const getStatusBadge = (status) => {
    const statusMap = {
      pending: { class: 'badge-warning', text: '待機中' },
      processing: { class: 'badge-info', text: '処理中' },
      completed: { class: 'badge-success', text: '完了' },
      failed: { class: 'badge-error', text: '失敗' },
    }
    const s = statusMap[status] || { class: 'badge-info', text: status }
    return <span className={`badge ${s.class}`}>{s.text}</span>
  }

  const formatDuration = (seconds) => {
    if (!seconds) return '-'
    const h = Math.floor(seconds / 3600)
    const m = Math.floor((seconds % 3600) / 60)
    const s = seconds % 60
    if (h > 0) {
      return `${h}:${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`
    }
    return `${m}:${s.toString().padStart(2, '0')}`
  }

  const formatDate = (dateStr) => {
    return new Date(dateStr).toLocaleString('ja-JP')
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center" style={{ minHeight: '50vh' }}>
        <div className="spinner"></div>
      </div>
    )
  }

  return (
    <div className="videos-page fade-in">
      <header className="page-header">
        <h1>動画一覧</h1>
      </header>

      {/* Upload Area */}
      <div 
        className={`upload-area card ${dragActive ? 'drag-active' : ''} ${isUploading ? 'uploading' : ''}`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        onClick={() => !isUploading && fileInputRef.current?.click()}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".mp4,.mkv"
          onChange={handleFileSelect}
          style={{ display: 'none' }}
        />
        
        {isUploading ? (
          <div className="upload-progress">
            <div className="spinner"></div>
            <p>アップロード中... {uploadProgress}%</p>
            <div className="progress-bar">
              <div 
                className="progress-bar-fill" 
                style={{ width: `${uploadProgress}%` }}
              ></div>
            </div>
          </div>
        ) : (
          <div className="upload-content">
            <div className="upload-icon">📁</div>
            <p>動画ファイルをドラッグ＆ドロップ</p>
            <p className="upload-hint">または、クリックしてファイルを選択（MP4, MKV）</p>
          </div>
        )}
      </div>

      {error && (
        <div className="error-message" style={{ marginBottom: 'var(--spacing-lg)' }}>
          {error}
        </div>
      )}

      {/* Videos List */}
      <div className="videos-list">
        {videos.length > 0 ? (
          <table className="videos-table">
            <thead>
              <tr>
                <th>ファイル名</th>
                <th>長さ</th>
                <th>登場人物</th>
                <th>ステータス</th>
                <th>アップロード日時</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              {videos.map(video => (
                <tr key={video.id}>
                  <td className="filename-cell">
                    <span className="video-icon">🎬</span>
                    {video.original_name}
                  </td>
                  <td>{formatDuration(video.duration_seconds)}</td>
                  <td className="cast-cell">
                    {video.cast && video.cast.length > 0 ? (
                      <div className="cast-list">
                        {video.cast.slice(0, 5).map((member) => (
                          <div key={member.person_id} className="cast-member" title={member.person_name}>
                            {member.thumbnail_path ? (
                              <img src={member.thumbnail_path} alt={member.person_name} />
                            ) : (
                              <div className="cast-placeholder">👤</div>
                            )}
                          </div>
                        ))}
                        {video.cast.length > 5 && (
                          <span className="cast-more">+{video.cast.length - 5}</span>
                        )}
                      </div>
                    ) : (
                      <span className="no-cast">-</span>
                    )}
                  </td>
                  <td>{getStatusBadge(video.status)}</td>
                  <td>{formatDate(video.uploaded_at)}</td>
                  <td>
                    <button 
                      className="btn btn-danger btn-sm"
                      onClick={() => handleDelete(video.id)}
                    >
                      削除
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div className="empty-state card">
            <p>まだ動画がありません</p>
            <p className="empty-hint">上のエリアから動画をアップロードしてください</p>
          </div>
        )}
      </div>
    </div>
  )
}

export default Videos
