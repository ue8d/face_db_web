import axios from 'axios'

// Create axios instance
export const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Set auth token
export const setAuthToken = (token) => {
  if (token) {
    api.defaults.headers.common['Authorization'] = `Bearer ${token}`
  } else {
    delete api.defaults.headers.common['Authorization']
  }
}

// Auth API
export const authApi = {
  login: (password) => api.post('/auth/login', { password }),
  verify: () => api.get('/auth/verify'),
}

// Dashboard API
export const dashboardApi = {
  getStats: () => api.get('/dashboard'),
}

// Videos API
export const videosApi = {
  list: (page = 1, pageSize = 20, status = null) => {
    const params = { page, page_size: pageSize }
    if (status) params.status_filter = status
    return api.get('/videos', { params })
  },
  get: (id) => api.get(`/videos/${id}`),
  upload: (file, onProgress) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/videos/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent) => {
        if (onProgress) {
          const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total)
          onProgress(percent)
        }
      },
    })
  },
  delete: (id) => api.delete(`/videos/${id}`),
  getJobs: (id) => api.get(`/videos/${id}/jobs`),
}

// Persons API
export const personsApi = {
  list: (page = 1, pageSize = 20, search = null) => {
    const params = { page, page_size: pageSize }
    if (search) params.search = search
    return api.get('/persons', { params })
  },
  get: (id) => api.get(`/persons/${id}`),
  create: (data) => api.post('/persons', data),
  update: (id, data) => api.put(`/persons/${id}`, data),
  delete: (id) => api.delete(`/persons/${id}`),
  merge: (sourceId, targetId) => api.post('/persons/merge', { 
    source_id: sourceId, 
    target_id: targetId 
  }),
}

// Jobs API
export const jobsApi = {
  list: (status = null, limit = 50) => {
    const params = { limit }
    if (status) params.status_filter = status
    return api.get('/jobs', { params })
  },
  get: (id) => api.get(`/jobs/${id}`),
  getActiveCount: () => api.get('/jobs/active/count'),
}

// Search API
export const searchApi = {
  searchByImage: (file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/search/image', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}
