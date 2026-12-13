import api from './api'

export const userService = {
  list: async () => {
    const { data } = await api.get('/users')
    return data
  },
  create: async (values) => {
    const { data } = await api.post('/users', values)
    return data
  },
  update: async (id, values) => {
    const { data } = await api.put(`/users/${encodeURIComponent(id)}`, values)
    return data
  },
  remove: async (id) => {
    await api.delete(`/users/${encodeURIComponent(id)}`)
  }
}
