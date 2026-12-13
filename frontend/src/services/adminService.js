import api from './api'

export const adminService = {
  dashboard: async () => {
    const { data } = await api.get('/dashboard')
    return data
  },
  roles: async () => {
    const { data } = await api.get('/permissions/roles')
    return data
  },
  updateRole: async (role, capabilities) => {
    const { data } = await api.put(`/permissions/roles/${encodeURIComponent(role)}`, { capabilities })
    return data
  },
  audit: async (params = {}) => {
    const { data } = await api.get('/audit', { params })
    return data
  },
  evaluation: async () => {
    const { data } = await api.get('/evaluation')
    return data
  },
  runEvaluation: async () => {
    const { data } = await api.post('/evaluation/run')
    return data
  }
}
