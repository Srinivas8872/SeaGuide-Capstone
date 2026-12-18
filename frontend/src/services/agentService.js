import api from './api'

export async function fetchAgentHealth() {
  const res = await api.get('/api/agent/health')
  return res.data
}

export async function fetchAgentTools() {
  const res = await api.get('/api/agent/tools')
  return res.data
}

export async function createAgentConversation(title = null) {
  const res = await api.post('/api/agent/conversations', title ? { title } : {})
  return res.data
}

export async function fetchAgentConversations(limit = 50, offset = 0) {
  const res = await api.get('/api/agent/conversations', { params: { limit, offset } })
  return res.data
}

export async function fetchAgentConversationDetail(conversationId) {
  const res = await api.get(`/api/agent/conversations/${conversationId}`)
  return res.data
}

export async function deleteAgentConversation(conversationId) {
  await api.delete(`/api/agent/conversations/${conversationId}`)
}

export async function sendAgentMessage({
  message,
  sessionId = 'default',
  conversationId = null,
  confirmed = false,
}) {
  const payload = {
    message,
    session_id: sessionId,
    confirmed,
  }
  if (conversationId != null) {
    payload.conversation_id = conversationId
  }
  const res = await api.post('/api/agent/chat', payload, { timeout: 30000 })
  return res.data
}
