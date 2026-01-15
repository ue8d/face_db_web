import { useState, useRef } from 'react'
import { Link } from 'react-router-dom'
import { searchApi } from '../services/api'
import './ImageSearch.css'

function ImageSearch() {
  const [isSearching, setIsSearching] = useState(false)
  const [error, setError] = useState(null)
  const [results, setResults] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [dragActive, setDragActive] = useState(false)
  const fileInputRef = useRef(null)

  const handleSearch = async (file) => {
    if (!file) return

    // Validate file type
    const ext = file.name.split('.').pop().toLowerCase()
    if (!['jpg', 'jpeg', 'png', 'webp', 'bmp'].includes(ext)) {
      setError('対応形式: JPG, PNG, WebP, BMP')
      return
    }

    // Show preview
    const reader = new FileReader()
    reader.onload = (e) => setPreviewUrl(e.target.result)
    reader.readAsDataURL(file)

    setIsSearching(true)
    setError(null)
    setResults(null)

    try {
      const response = await searchApi.searchByImage(file)
      setResults(response.data)
    } catch (err) {
      setError('検索に失敗しました')
      console.error(err)
    } finally {
      setIsSearching(false)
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
      handleSearch(e.dataTransfer.files[0])
    }
  }

  const handleFileSelect = (e) => {
    if (e.target.files && e.target.files[0]) {
      handleSearch(e.target.files[0])
    }
  }

  const handleClear = () => {
    setResults(null)
    setPreviewUrl(null)
    setError(null)
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  return (
    <div className="search-page fade-in">
      <header className="page-header">
        <h1>画像から人物検索</h1>
        <p className="page-description">
          画像をアップロードして、登録済みの人物と照合します
        </p>
      </header>

      {/* Upload Area */}
      <div 
        className={`upload-area card ${dragActive ? 'drag-active' : ''} ${isSearching ? 'searching' : ''}`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        onClick={() => !isSearching && fileInputRef.current?.click()}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".jpg,.jpeg,.png,.webp,.bmp"
          onChange={handleFileSelect}
          style={{ display: 'none' }}
        />
        
        {isSearching ? (
          <div className="searching-content">
            <div className="spinner"></div>
            <p>検索中...</p>
          </div>
        ) : previewUrl ? (
          <div className="preview-content">
            <img src={previewUrl} alt="アップロード画像" className="preview-image" />
            <button className="btn btn-secondary btn-sm clear-btn" onClick={(e) => { e.stopPropagation(); handleClear(); }}>
              別の画像を検索
            </button>
          </div>
        ) : (
          <div className="upload-content">
            <div className="upload-icon">🔍</div>
            <p>画像をドラッグ＆ドロップ</p>
            <p className="upload-hint">または、クリックしてファイルを選択（JPG, PNG, WebP, BMP）</p>
          </div>
        )}
      </div>

      {error && (
        <div className="error-message">{error}</div>
      )}

      {/* Results */}
      {results && (
        <div className="results-section">
          <h2>{results.message}</h2>
          
          {results.faces.length > 0 ? (
            <div className="faces-grid">
              {results.faces.map((face, index) => (
                <div key={index} className="face-result card">
                  <div className="face-image">
                    <img src={face.face_image_url} alt={`検出された顔 ${index + 1}`} />
                  </div>
                  
                  {face.match ? (
                    <div className="match-info">
                      <div className="match-header">
                        <span className="badge badge-success">一致</span>
                        <span className="similarity">{face.match.similarity}%</span>
                      </div>
                      <Link to={`/persons/${face.match.person_id}`} className="match-person">
                        {face.match.thumbnail_path && (
                          <img src={face.match.thumbnail_path} alt={face.match.name} className="match-thumbnail" />
                        )}
                        <div className="match-details">
                          <div className="match-name">{face.match.name}</div>
                          {face.match.note && <div className="match-note">{face.match.note}</div>}
                        </div>
                      </Link>
                    </div>
                  ) : (
                    <div className="no-match">
                      <span className="badge badge-warning">未登録</span>
                      <p>一致する人物が見つかりませんでした</p>
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <div className="no-faces card">
              <p>画像から顔が検出されませんでした</p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default ImageSearch
