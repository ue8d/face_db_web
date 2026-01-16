import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { useState, useEffect } from 'react'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Videos from './pages/Videos'
import Persons from './pages/Persons'
import PersonDetail from './pages/PersonDetail'
import PersonMerge from './pages/PersonMerge'
import ImageSearch from './pages/ImageSearch'
import DeepFaceLab from './pages/DeepFaceLab'
import Layout from './components/Layout'
import { api, setAuthToken } from './services/api'

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    // Check if user is already authenticated
    const token = localStorage.getItem('token')
    if (token) {
      setAuthToken(token)
      // Verify token is still valid
      api.get('/auth/verify')
        .then(() => {
          setIsAuthenticated(true)
        })
        .catch(() => {
          localStorage.removeItem('token')
          setAuthToken(null)
        })
        .finally(() => {
          setIsLoading(false)
        })
    } else {
      setIsLoading(false)
    }
  }, [])

  const handleLogin = (token) => {
    localStorage.setItem('token', token)
    setAuthToken(token)
    setIsAuthenticated(true)
  }

  const handleLogout = () => {
    localStorage.removeItem('token')
    setAuthToken(null)
    setIsAuthenticated(false)
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center" style={{ minHeight: '100vh' }}>
        <div className="spinner"></div>
      </div>
    )
  }

  return (
    <BrowserRouter>
      <Routes>
        <Route 
          path="/login" 
          element={
            isAuthenticated 
              ? <Navigate to="/" replace /> 
              : <Login onLogin={handleLogin} />
          } 
        />
        <Route 
          path="/*" 
          element={
            isAuthenticated 
              ? <Layout onLogout={handleLogout}>
                  <Routes>
                    <Route path="/" element={<Dashboard />} />
                    <Route path="/videos" element={<Videos />} />
                    <Route path="/persons" element={<Persons />} />
                    <Route path="/persons/:id" element={<PersonDetail />} />
                    <Route path="/merge" element={<PersonMerge />} />
                    <Route path="/search" element={<ImageSearch />} />
                    <Route path="/deepfacelab" element={<DeepFaceLab />} />
                  </Routes>
                </Layout>
              : <Navigate to="/login" replace />
          } 
        />
      </Routes>
    </BrowserRouter>
  )
}

export default App

