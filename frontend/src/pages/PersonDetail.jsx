import { useState, useEffect } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { personsApi } from '../services/api'
import './PersonDetail.css'

function PersonDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [person, setPerson] = useState(null)
  const [faces, setFaces] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState(null)
  const [name, setName] = useState('')
  const [note, setNote] = useState('')
  const [selectionMode, setSelectionMode] = useState(false)
  const [selectedFaces, setSelectedFaces] = useState(new Set())
  const [appearances, setAppearances] = useState([])

  useEffect(() => {
    const fetchPerson = async () => {
      try {
        const [personRes, facesRes, appearancesRes] = await Promise.all([
          personsApi.get(id),
          personsApi.getFaces(id),
          personsApi.getAppearances(id)
        ])
        setPerson(personRes.data)
        setFaces(facesRes.data.items || [])
        setAppearances(appearancesRes.data.items || [])
        setName(personRes.data.name)
        setNote(personRes.data.note || '')
        setError(null)
      } catch (err) {
        setError('人物情報の取得に失敗しました')
        console.error(err)
      } finally {
        setIsLoading(false)
      }
    }

    fetchPerson()
  }, [id])

  const handleSave = async (e) => {
    e.preventDefault()
    setIsSaving(true)

    try {
      await personsApi.update(id, { name, note })
      setError(null)
      // Show success feedback
      const btn = e.target.querySelector('button[type="submit"]')
      btn.textContent = '保存しました！'
      setTimeout(() => {
        btn.textContent = '保存'
      }, 2000)
    } catch (err) {
      setError('保存に失敗しました')
      console.error(err)
    } finally {
      setIsSaving(false)
    }
  }

  const handleDelete = async () => {
    if (!window.confirm('この人物を削除しますか？')) return

    try {
      await personsApi.delete(id)
      navigate('/persons')
    } catch (err) {
      setError('削除に失敗しました')
      console.error(err)
    }
  }

  const handleDeleteFace = async (faceId) => {
    if (!window.confirm('この顔画像を削除しますか？')) return

    try {
      await personsApi.deleteFace(id, faceId)
      setFaces(faces.filter(f => f.id !== faceId))
    } catch (err) {
      setError('顔画像の削除に失敗しました')
      console.error(err)
    }
  }

  const handleSetPrimary = async (faceId) => {
    try {
      await personsApi.setPrimaryFace(id, faceId)
      // Update faces state
      setFaces(faces.map(f => ({
        ...f,
        is_primary: f.id === faceId ? 1 : 0
      })))
      // Refresh person data to update thumbnail
      const personRes = await personsApi.get(id)
      setPerson(personRes.data)
    } catch (err) {
      setError('メイン画像の設定に失敗しました')
      console.error(err)
    }
  }

  const handleRegisterEmbedding = async (faceId) => {
    try {
      const res = await personsApi.registerEmbedding(id, faceId)
      // Refresh person data to update embedding count
      const personRes = await personsApi.get(id)
      setPerson(personRes.data)
      alert(`認識用データに登録しました（計${res.data.total_embeddings}件）`)
    } catch (err) {
      if (err.response?.data?.detail) {
        setError(err.response.data.detail)
      } else {
        setError('埋め込みの登録に失敗しました')
      }
      console.error(err)
    }
  }

  const toggleFaceSelection = (faceId) => {
    setSelectedFaces(prev => {
      const next = new Set(prev)
      if (next.has(faceId)) {
        next.delete(faceId)
      } else {
        next.add(faceId)
      }
      return next
    })
  }

  const handleBulkDelete = async () => {
    if (selectedFaces.size === 0) return
    if (!window.confirm(`${selectedFaces.size}件の顔画像を削除しますか？`)) return

    try {
      const faceIds = Array.from(selectedFaces)
      await personsApi.bulkDeleteFaces(id, faceIds)
      setFaces(faces.filter(f => !selectedFaces.has(f.id)))
      setSelectedFaces(new Set())
      setSelectionMode(false)
      // Refresh person data
      const personRes = await personsApi.get(id)
      setPerson(personRes.data)
    } catch (err) {
      setError('削除に失敗しました')
      console.error(err)
    }
  }

  const toggleSelectionMode = () => {
    setSelectionMode(!selectionMode)
    if (selectionMode) {
      setSelectedFaces(new Set())
    }
  }

  const selectAll = () => {
    setSelectedFaces(new Set(faces.filter(f => f.id > 0).map(f => f.id)))
  }

  const selectNone = () => {
    setSelectedFaces(new Set())
  }

  const handleDeleteAppearance = async (appearanceId) => {
    if (!window.confirm('この出演記録を削除しますか？\n顔画像は他の人物とマッチングされるか新規人物として登録されます。')) return

    try {
      const res = await personsApi.deleteAppearance(id, appearanceId)
      setAppearances(appearances.filter(a => a.appearance_id !== appearanceId))
      
      // Show feedback about reassignment
      if (res.data.new_person_created) {
        alert(`顔画像は新規人物（ID: ${res.data.reassigned_to}）として登録されました。`)
      } else if (res.data.reassigned_to) {
        alert(`顔画像は既存の人物（ID: ${res.data.reassigned_to}）に再割り当てされました。`)
      }
      
      // Refresh person data
      const [personRes, facesRes] = await Promise.all([
        personsApi.get(id),
        personsApi.getFaces(id)
      ])
      setPerson(personRes.data)
      setFaces(facesRes.data.items || [])
    } catch (err) {
      setError('出演記録の削除に失敗しました')
      console.error(err)
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center" style={{ minHeight: '50vh' }}>
        <div className="spinner"></div>
      </div>
    )
  }

  if (!person) {
    return (
      <div className="error-container">
        <p>人物が見つかりません</p>
        <Link to="/persons" className="btn btn-primary">人物一覧に戻る</Link>
      </div>
    )
  }

  return (
    <div className="person-detail-page fade-in">
      <header className="page-header">
        <Link to="/persons" className="back-link">← 人物一覧に戻る</Link>
        <h1>人物詳細</h1>
      </header>

      <div className="detail-layout">
        {/* Thumbnail Section */}
        <div className="thumbnail-section card">
          <div className="large-thumbnail">
            {person.thumbnail_path ? (
              <img src={person.thumbnail_path} alt={person.name} />
            ) : (
              <div className="no-thumbnail">👤</div>
            )}
          </div>
          <div className="person-meta">
            <div className="meta-item">
              <span className="meta-label">出演回数</span>
              <span className="meta-value">{person.appearance_count}回</span>
            </div>
            <div className="meta-item">
              <span className="meta-label">登録顔画像</span>
              <span className="meta-value">{person.embedding_count}件</span>
            </div>
            <div className="meta-item">
              <span className="meta-label">登録日</span>
              <span className="meta-value">
                {new Date(person.created_at).toLocaleDateString('ja-JP')}
              </span>
            </div>
          </div>
        </div>

        {/* Edit Form */}
        <div className="edit-section card">
          <h2>情報編集</h2>
          
          {error && (
            <div className="error-message">{error}</div>
          )}

          <form onSubmit={handleSave} className="edit-form">
            <div className="form-group">
              <label htmlFor="name">名前</label>
              <input
                type="text"
                id="name"
                className="input"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="名前を入力"
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="note">備考</label>
              <textarea
                id="note"
                className="input"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="備考を入力（任意）"
                rows={4}
              />
            </div>

            <div className="form-actions">
              <button 
                type="submit" 
                className="btn btn-primary"
                disabled={isSaving}
              >
                {isSaving ? '保存中...' : '保存'}
              </button>
              <button 
                type="button" 
                className="btn btn-danger"
                onClick={handleDelete}
              >
                削除
              </button>
            </div>
          </form>
        </div>
      </div>

      {/* Face Gallery Section */}
      <div className="face-gallery-section card" style={{ marginTop: '1.5rem' }}>
        <div className="gallery-header">
          <div>
            <h2>🎭 顔画像ギャラリー（{faces.length}件）</h2>
            <p className="section-description">
              FaceDB認識とDeepFaceLab学習の両方で使用可能
            </p>
          </div>
          <div className="gallery-actions">
            <button 
              className={`btn ${selectionMode ? 'btn-danger' : 'btn-secondary'}`}
              onClick={toggleSelectionMode}
            >
              {selectionMode ? '選択解除' : '☑️ 複数選択'}
            </button>
          </div>
        </div>
        
        {selectionMode && (
          <div className="selection-toolbar">
            <span className="selection-count">{selectedFaces.size}件選択中</span>
            <button className="btn btn-sm" onClick={selectAll}>全選択</button>
            <button className="btn btn-sm" onClick={selectNone}>選択解除</button>
            <button 
              className="btn btn-sm btn-danger" 
              onClick={handleBulkDelete}
              disabled={selectedFaces.size === 0}
            >
              🗑️ 選択削除
            </button>
          </div>
        )}
        
        {faces.length === 0 ? (
          <div className="empty-gallery">
            <p>顔画像がありません</p>
            <p className="hint">動画を処理すると自動で登録されます</p>
          </div>
        ) : (
          <div className="face-gallery-grid">
            {faces.map((face) => (
              <div 
                key={face.id} 
                className={`face-gallery-item ${face.is_primary ? 'is-primary' : ''} ${selectionMode && selectedFaces.has(face.id) ? 'selected' : ''}`}
                onClick={selectionMode && face.id > 0 ? () => toggleFaceSelection(face.id) : undefined}
              >
                {selectionMode && face.id > 0 && (
                  <div className="selection-checkbox">
                    {selectedFaces.has(face.id) ? '✓' : ''}
                  </div>
                )}
                <img 
                  src={face.image_path} 
                  alt={`Face ${face.id}`}
                  loading="lazy"
                />
                <div className="face-info">
                  <span className="source-type">{face.source_type}</span>
                  {face.quality_score && (
                    <span className="quality-score">
                      品質: {(face.quality_score * 100).toFixed(0)}%
                    </span>
                  )}
                </div>
                <div className="face-actions">
                  {face.id > 0 && (
                    <button 
                      className="btn-icon btn-register-embedding"
                      onClick={() => handleRegisterEmbedding(face.id)}
                      title="認識用データに登録"
                    >
                      🧠
                    </button>
                  )}
                  {!face.is_primary && face.id > 0 && (
                    <button 
                      className="btn-icon btn-primary-face"
                      onClick={() => handleSetPrimary(face.id)}
                      title="メイン画像に設定"
                    >
                      ⭐
                    </button>
                  )}
                  {face.id > 0 && (
                    <button 
                      className="btn-icon btn-delete-face"
                      onClick={() => handleDeleteFace(face.id)}
                      title="削除"
                    >
                      🗑️
                    </button>
                  )}
                </div>
                {face.is_primary === 1 && (
                  <div className="primary-badge">メイン</div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Appearances Section */}
      <div className="appearances-section card" style={{ marginTop: '1.5rem' }}>
        <h2>🎬 出演動画一覧（{appearances.length}件）</h2>
        <p className="section-description">
          この人物が検出された動画です。誤検出は削除できます。
        </p>
        
        {appearances.length === 0 ? (
          <div className="empty-gallery">
            <p>出演動画がありません</p>
          </div>
        ) : (
          <div className="appearances-list">
            {appearances.map((app) => (
              <div key={app.appearance_id} className="appearance-item">
                {app.face_image_path && (
                  <img 
                    src={app.face_image_path} 
                    alt="検出された顔"
                    className="appearance-face"
                  />
                )}
                <div className="appearance-info">
                  <span className="video-name">{app.video_name}</span>
                  {app.confidence && (
                    <span className="confidence">
                      一致度: {(app.confidence * 100).toFixed(0)}%
                    </span>
                  )}
                </div>
                <button
                  className="btn btn-sm btn-danger"
                  onClick={() => handleDeleteAppearance(app.appearance_id)}
                  title="誤検出を削除"
                >
                  🗑️
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

export default PersonDetail
