import { useState, useEffect } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { personsApi } from '../services/api'
import './PersonDetail.css'

function PersonDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [person, setPerson] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState(null)
  const [name, setName] = useState('')
  const [note, setNote] = useState('')

  useEffect(() => {
    const fetchPerson = async () => {
      try {
        const response = await personsApi.get(id)
        setPerson(response.data)
        setName(response.data.name)
        setNote(response.data.note || '')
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
    </div>
  )
}

export default PersonDetail
