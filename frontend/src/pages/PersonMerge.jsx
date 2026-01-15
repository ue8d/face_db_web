import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { personsApi } from '../services/api'
import './PersonMerge.css'

function PersonMerge() {
  const navigate = useNavigate()
  const [persons, setPersons] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [isMerging, setIsMerging] = useState(false)
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(null)
  const [sourcePerson, setSourcePerson] = useState(null)
  const [targetPerson, setTargetPerson] = useState(null)

  const fetchPersons = async () => {
    try {
      const response = await personsApi.list(1, 100)
      setPersons(response.data.items)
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
  }, [])

  const handleSelect = (person, type) => {
    if (type === 'source') {
      if (targetPerson?.id === person.id) {
        setError('同じ人物を選択することはできません')
        return
      }
      setSourcePerson(person)
    } else {
      if (sourcePerson?.id === person.id) {
        setError('同じ人物を選択することはできません')
        return
      }
      setTargetPerson(person)
    }
    setError(null)
  }

  const handleMerge = async () => {
    if (!sourcePerson || !targetPerson) {
      setError('統合元と統合先の両方を選択してください')
      return
    }

    if (!window.confirm(
      `「${sourcePerson.name}」を「${targetPerson.name}」に統合します。\n` +
      `「${sourcePerson.name}」は削除されます。よろしいですか？`
    )) {
      return
    }

    setIsMerging(true)
    setError(null)

    try {
      await personsApi.merge(sourcePerson.id, targetPerson.id)
      setSuccess(`「${sourcePerson.name}」を「${targetPerson.name}」に統合しました`)
      setSourcePerson(null)
      setTargetPerson(null)
      await fetchPersons()
    } catch (err) {
      setError('統合に失敗しました')
      console.error(err)
    } finally {
      setIsMerging(false)
    }
  }

  const handleClear = () => {
    setSourcePerson(null)
    setTargetPerson(null)
    setError(null)
    setSuccess(null)
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center" style={{ minHeight: '50vh' }}>
        <div className="spinner"></div>
      </div>
    )
  }

  return (
    <div className="merge-page fade-in">
      <header className="page-header">
        <h1>人物統合</h1>
        <p className="page-description">
          誤って別人と判定された同一人物を1つに統合します
        </p>
      </header>

      {/* Selected Persons */}
      <div className="merge-selection card">
        <div className="selection-grid">
          <div className="selection-box">
            <h3>統合元（削除される）</h3>
            {sourcePerson ? (
              <div className="selected-person">
                <div className="selected-thumbnail">
                  {sourcePerson.thumbnail_path ? (
                    <img src={sourcePerson.thumbnail_path} alt={sourcePerson.name} />
                  ) : (
                    <div className="no-thumbnail">👤</div>
                  )}
                </div>
                <div className="selected-name">{sourcePerson.name}</div>
                <button 
                  className="btn btn-secondary btn-sm"
                  onClick={() => setSourcePerson(null)}
                >
                  選択解除
                </button>
              </div>
            ) : (
              <div className="empty-selection">
                下の一覧から選択してください
              </div>
            )}
          </div>

          <div className="merge-arrow">→</div>

          <div className="selection-box">
            <h3>統合先（残る）</h3>
            {targetPerson ? (
              <div className="selected-person">
                <div className="selected-thumbnail">
                  {targetPerson.thumbnail_path ? (
                    <img src={targetPerson.thumbnail_path} alt={targetPerson.name} />
                  ) : (
                    <div className="no-thumbnail">👤</div>
                  )}
                </div>
                <div className="selected-name">{targetPerson.name}</div>
                <button 
                  className="btn btn-secondary btn-sm"
                  onClick={() => setTargetPerson(null)}
                >
                  選択解除
                </button>
              </div>
            ) : (
              <div className="empty-selection">
                下の一覧から選択してください
              </div>
            )}
          </div>
        </div>

        {error && <div className="error-message">{error}</div>}
        {success && <div className="success-message">{success}</div>}

        <div className="merge-actions">
          <button 
            className="btn btn-primary"
            onClick={handleMerge}
            disabled={!sourcePerson || !targetPerson || isMerging}
          >
            {isMerging ? '統合中...' : '統合を実行'}
          </button>
          <button 
            className="btn btn-secondary"
            onClick={handleClear}
          >
            リセット
          </button>
        </div>
      </div>

      {/* Persons Grid */}
      <h2>人物一覧</h2>
      <p className="section-hint">クリックして統合元または統合先を選択</p>
      
      {persons.length > 0 ? (
        <div className="persons-grid grid grid-cols-4">
          {persons.map(person => (
            <div 
              key={person.id} 
              className={`person-card card ${
                sourcePerson?.id === person.id ? 'selected-source' : ''
              } ${
                targetPerson?.id === person.id ? 'selected-target' : ''
              }`}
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
              </div>
              <div className="person-actions">
                <button 
                  className="btn btn-secondary btn-sm"
                  onClick={() => handleSelect(person, 'source')}
                  disabled={sourcePerson?.id === person.id}
                >
                  統合元
                </button>
                <button 
                  className="btn btn-primary btn-sm"
                  onClick={() => handleSelect(person, 'target')}
                  disabled={targetPerson?.id === person.id}
                >
                  統合先
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="empty-state card">
          <p>人物が登録されていません</p>
        </div>
      )}
    </div>
  )
}

export default PersonMerge
