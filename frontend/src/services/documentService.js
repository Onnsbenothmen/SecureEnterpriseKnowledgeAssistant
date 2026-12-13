import api from './api'

const baseURL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

export const documentService = {
  list: async (params = {}) => {
    const { data } = await api.get('/documents', { params })
    return data
  },
  filters: async () => {
    const { data } = await api.get('/documents/meta/filters')
    return data
  },
  get: async (id) => {
    const { data } = await api.get(`/documents/${encodeURIComponent(id)}`)
    return data
  },
  upload: async (form, onProgress) => {
    const { data } = await api.post('/documents/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: onProgress
    })
    return data
  },
  update: async (id, values) => {
    const { data } = await api.put(`/documents/${encodeURIComponent(id)}`, values)
    return data
  },
  remove: async (id) => {
    await api.delete(`/documents/${encodeURIComponent(id)}`)
  },
  previewUrl: (id) => `${baseURL}/documents/${encodeURIComponent(id)}/preview`,
  downloadUrl: (id) => `${baseURL}/documents/${encodeURIComponent(id)}/download`
}
