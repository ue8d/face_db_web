import { useState } from 'react'
import { authApi } from '../services/api'
import './Login.css'

function Login({ onLogin }) {
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setIsLoading(true)

    try {
      const response = await authApi.login(password)
      onLogin(response.data.access_token)
    } catch (err) {
      if (err.response?.status === 401) {
        setError('パスワードが正しくありません')
      } else {
        setError('ログインに失敗しました')
      }
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="login-page">
      <div className="login-container">
        <div className="login-card card fade-in">
          <div className="login-header">
            <div className="login-logo">👤</div>
            <h1>Face DB Web</h1>
            <p>顔認識タグ付けシステム</p>
          </div>

          <form onSubmit={handleSubmit} className="login-form">
            <div className="form-group">
              <label htmlFor="password">パスワード</label>
              <input
                type="password"
                id="password"
                className="input"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="パスワードを入力"
                required
                autoFocus
              />
            </div>

            {error && <div className="error-message">{error}</div>}

            <button 
              type="submit" 
              className="btn btn-primary btn-lg login-btn"
              disabled={isLoading}
            >
              {isLoading ? <span className="spinner"></span> : 'ログイン'}
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}

export default Login
