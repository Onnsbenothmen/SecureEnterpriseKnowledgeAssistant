import api from './api'

export const assistantService = {
  conversations: async () => {
    const { data } = await api.get('/assistant/conversations')
    return data
  },
  createConversation: async (title = 'Nouvelle conversation') => {
    const { data } = await api.post('/assistant/conversations', { title })
    return data
  },
  deleteConversation: async (id) => {
    await api.delete(`/assistant/conversations/${encodeURIComponent(id)}`)
  },
  messages: async (id) => {
    const { data } = await api.get(`/assistant/conversations/${encodeURIComponent(id)}/messages`)
    return data
  },
  ask: async (question, conversationId) => {
    const { data } = await api.post('/assistant/ask', {
      question,
      conversation_id: conversationId || null
    })
    return data
  }
}
