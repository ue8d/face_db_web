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
  getFaces: (personId) => api.get(`/persons/${personId}/faces`),
  deleteFace: (personId, faceId) => api.delete(`/persons/${personId}/faces/${faceId}`),
  setPrimaryFace: (personId, faceId) => api.post(`/persons/${personId}/faces/${faceId}/set-primary`),
  registerEmbedding: (personId, faceId) => api.post(`/persons/${personId}/faces/${faceId}/register-embedding`),
  bulkDeleteFaces: (personId, faceIds) => api.post(`/persons/${personId}/faces/bulk-delete`, { face_ids: faceIds }),
  getAppearances: (personId) => api.get(`/persons/${personId}/appearances`),
  deleteAppearance: (personId, appearanceId) => api.delete(`/persons/${personId}/appearances/${appearanceId}`),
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

// DeepFaceLab API
export const dflApi = {
  // Face extraction
  exportPersonFaces: (personId) => {
    return api.get(`/dfl/persons/${personId}/export`, {
      responseType: 'blob',
    })
  },
  startExtraction: (videoId, personId) => {
    return api.post('/dfl/extract', {
      video_id: videoId,
      person_id: personId,
    })
  },
  listJobs: (statusFilter = null, limit = 50) => {
    const params = { limit }
    if (statusFilter) params.status_filter = statusFilter
    return api.get('/dfl/jobs', { params })
  },
  getJob: (jobId) => api.get(`/dfl/jobs/${jobId}`),
  downloadJob: (jobId) => {
    return api.get(`/dfl/jobs/${jobId}/download`, {
      responseType: 'blob',
    })
  },
  deleteJob: (jobId) => api.delete(`/dfl/jobs/${jobId}`),
  
  // Model management
  uploadModel: (file, name, description, modelType, onProgress) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('name', name)
    if (description) formData.append('description', description)
    formData.append('model_type', modelType || 'SAEHD')
    return api.post('/dfl/models/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent) => {
        if (onProgress) {
          const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total)
          onProgress(percent)
        }
      },
    })
  },
  listModels: () => api.get('/dfl/models'),
  getModel: (modelId) => api.get(`/dfl/models/${modelId}`),
  downloadModel: (modelId) => {
    return api.get(`/dfl/models/${modelId}/download`, {
      responseType: 'blob',
    })
  },
  deleteModel: (modelId) => api.delete(`/dfl/models/${modelId}`),
  
  // Training
  startTraining: (modelId, srcPersonId, dstPersonId, batchSize = 8, targetIterations = 100000) => {
    return api.post('/dfl/training/start', {
      model_id: modelId,
      src_person_id: srcPersonId,
      dst_person_id: dstPersonId,
      batch_size: batchSize,
      target_iterations: targetIterations,
    })
  },
  stopTraining: (jobId) => api.post(`/dfl/training/${jobId}/stop`),
  listTrainingJobs: (statusFilter = null) => {
    const params = {}
    if (statusFilter) params.status_filter = statusFilter
    return api.get('/dfl/training/jobs', { params })
  },
  getTrainingJob: (jobId) => api.get(`/dfl/training/${jobId}`),
  getTrainingPreview: (jobId) => {
    return api.get(`/dfl/training/${jobId}/preview`, {
      responseType: 'blob',
    })
  },
  deleteTrainingJob: (jobId) => api.delete(`/dfl/training/${jobId}`),
  
  // Create model from scratch
  createModel: (name, description, modelType, resolution, faceType, architecture) => {
    const formData = new FormData()
    formData.append('name', name)
    if (description) formData.append('description', description)
    formData.append('model_type', modelType || 'SAEHD')
    formData.append('resolution', resolution || 224)
    formData.append('face_type', faceType || 'wf')
    formData.append('architecture', architecture || 'df')
    return api.post('/dfl/models/create', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}
