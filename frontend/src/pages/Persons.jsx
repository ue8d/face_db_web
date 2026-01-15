import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { personsApi } from '../services/api'
import './Persons.css'

function Persons() {
  const [persons, setPersons] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState(null)
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)

  const fetchPersons = async () => {
    setIsLoading(true)
    try {
      const response = await personsApi.list(page, 20, search || null)
      setPersons(response.data.items)
      setTotalPages(Math.ceil(response.data.total / 20))
      setError(null)
    } catch (err) {
      setError('人物一覧の取得に失敗しました')
      console.error(err)
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchPersons()
  }, [page, search])

  const handleSearch = (e) => {
    setSearch(e.target.value)
    setPage(1)
  }

  const handleDelete = async (personId, e) => {
    e.preventDefault()
    e.stopPropagation()
    if (!window.confirm('この人物を削除しますか？')) return

    try {
      await personsApi.delete(personId)
      await fetchPersons()
    } catch (err) {
      setError('削除に失敗しました')
      console.error(err)
    }
  }

  if (isLoading && persons.length === 0) {
    return (
      <div className="flex items-center justify-center" style={{ minHeight: '50vh' }}>
        <div className="spinner"></div>
      </div>
    )
  }

  return (
    <div className="persons-page fade-in">
      <header className="page-header">
        <h1>人物一覧</h1>
      </header>

      {/* Search */}
      <div className="search-bar">
        <input
          type="text"
          className="input search-input"
          placeholder="名前で検索..."
          value={search}
          onChange={handleSearch}
        />
      </div>

      {error && (
        <div className="error-message" style={{ marginBottom: 'var(--spacing-lg)' }}>
          {error}
        </div>
      )}

      {/* Persons Grid */}
      {persons.length > 0 ? (
        <>
          <div className="persons-grid grid grid-cols-4">
            {persons.map(person => (
              <Link 
                key={person.id} 
                to={`/persons/${person.id}`} 
                className="person-card card"
              >
                <div className="person-thumbnail">
                  {person.thumbnail_path ? (
                    <img src={person.thumbnail_path} alt={person.name} />
                  ) : (
                    <div className="no-thumbnail">👤</div>
                  )}
                </div>
                <div className="person-info">
                  <div className="person-name">{person.name}</div>
                  <div className="person-stats">
                    <span>出演: {person.appearance_count}回</span>
                    <span>顔: {person.embedding_count}件</span>
                  </div>
                </div>
                <button 
                  className="delete-btn btn btn-danger btn-sm"
                  onClick={(e) => handleDelete(person.id, e)}
                >
                  削除
                </button>
              </Link>
            ))}
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="pagination">
              <button 
                className="btn btn-secondary"
                disabled={page === 1}
                onClick={() => setPage(p => p - 1)}
              >
                前へ
              </button>
              <span className="page-info">{page} / {totalPages}</span>
              <button 
                className="btn btn-secondary"
                disabled={page === totalPages}
                onClick={() => setPage(p => p + 1)}
              >
                次へ
              </button>
            </div>
          )}
        </>
      ) : (
        <div className="empty-state card">
          <p>人物が見つかりません</p>
          {search && <p className="empty-hint">検索条件を変更してください</p>}
        </div>
      )}
    </div>
  )
}

export default Persons
