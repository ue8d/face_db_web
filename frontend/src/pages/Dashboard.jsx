import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { dashboardApi, jobsApi } from '../services/api'
import './Dashboard.css'

function Dashboard() {
  const [stats, setStats] = useState(null)
  const [activeJobs, setActiveJobs] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchData = async () => {
    try {
      const [statsRes, jobsRes] = await Promise.all([
        dashboardApi.getStats(),
        jobsApi.list('processing', 10)
      ])
      setStats(statsRes.data)
      setActiveJobs(jobsRes.data.items)
      setError(null)
    } catch (err) {
      setError('データの取得に失敗しました')
      console.error(err)
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
    // Poll for updates every 5 seconds
    const interval = setInterval(fetchData, 5000)
    return () => clearInterval(interval)
  }, [])

  if (isLoading) {
    return (
      <div className="flex items-center justify-center" style={{ minHeight: '50vh' }}>
        <div className="spinner"></div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="error-container">
        <p>{error}</p>
        <button className="btn btn-primary" onClick={fetchData}>再試行</button>
      </div>
    )
  }

  return (
    <div className="dashboard fade-in">
      <header className="page-header">
        <h1>ダッシュボード</h1>
      </header>

      {/* Stats Cards */}
      <div className="stats-grid">
        <div className="stat-card card">
          <div className="stat-icon">🎬</div>
          <div className="stat-content">
            <div className="stat-value">{stats.total_videos}</div>
            <div className="stat-label">総動画数</div>
          </div>
        </div>

        <div className="stat-card card">
          <div className="stat-icon">✅</div>
          <div className="stat-content">
            <div className="stat-value">{stats.processed_videos}</div>
            <div className="stat-label">処理済み</div>
          </div>
        </div>

        <div className="stat-card card">
          <div className="stat-icon">⏳</div>
          <div className="stat-content">
            <div className="stat-value">{stats.processing_videos}</div>
            <div className="stat-label">処理中</div>
          </div>
        </div>

        <div className="stat-card card">
          <div className="stat-icon">👥</div>
          <div className="stat-content">
            <div className="stat-value">{stats.total_persons}</div>
            <div className="stat-label">登録人物</div>
          </div>
        </div>
      </div>

      {/* Active Jobs */}
      {activeJobs.length > 0 && (
        <section className="section">
          <h2>処理中のジョブ</h2>
          <div className="jobs-list">
            {activeJobs.map(job => (
              <div key={job.id} className="job-card card">
                <div className="job-info">
                  <span className="job-id">ジョブ #{job.id}</span>
                  <span className="badge badge-info">{job.status}</span>
                </div>
                <div className="progress-bar">
                  <div 
                    className="progress-bar-fill" 
                    style={{ width: `${job.progress_percent}%` }}
                  ></div>
                </div>
                <div className="job-progress-text">{job.progress_percent}%</div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Recent Persons */}
      <section className="section">
        <div className="section-header">
          <h2>最近検出された人物</h2>
          <Link to="/persons" className="btn btn-secondary btn-sm">すべて見る</Link>
        </div>
        
        {stats.recent_persons.length > 0 ? (
          <div className="persons-grid grid grid-cols-4">
            {stats.recent_persons.map(person => (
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
                  </div>
                </div>
              </Link>
            ))}
          </div>
        ) : (
          <div className="empty-state card">
            <p>まだ人物が登録されていません</p>
            <Link to="/videos" className="btn btn-primary">動画をアップロード</Link>
          </div>
        )}
      </section>
    </div>
  )
}

export default Dashboard
