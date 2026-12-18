import api from './api'

export async function fetchAIHealth() {
  const res = await api.get('/api/ai/health')
  return res.data
}

export async function askAIAssistant(question) {
  const res = await api.post('/api/ai/assistant/ask', { question }, { timeout: 30000 })
  return res.data
}

export async function syncRAGKnowledgeBase() {
  const res = await api.post('/api/ai/rag/sync')
  return res.data
}

export async function fetchKnowledgeDocuments() {
  const res = await api.get('/api/ai/rag/documents')
  return res.data
}

export async function fetchKnowledgeDocumentDetail(sourceId) {
  const res = await api.get(`/api/ai/rag/documents/${encodeURIComponent(sourceId)}`)
  return res.data
}

export async function uploadKnowledgeDocument(formData) {
  const res = await api.post('/api/ai/rag/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return res.data
}

export async function updateKnowledgeDocument(sourceId, payload) {
  const res = await api.put(`/api/ai/rag/documents/${encodeURIComponent(sourceId)}`, payload)
  return res.data
}

export async function reindexKnowledgeDocument(sourceId) {
  const res = await api.post(`/api/ai/rag/documents/${encodeURIComponent(sourceId)}/reindex`)
  return res.data
}

export async function deleteKnowledgeDocument(sourceId) {
  await api.delete(`/api/ai/rag/documents/${encodeURIComponent(sourceId)}`)
}

export async function generateAIQuizDraft({
  moduleId = null,
  title = null,
  description = null,
  learningObjectives = null,
  theoryContent = null,
  handsOnContent = null,
  questionCount = 5,
  difficulty = 'medium',
}) {
  const res = await api.post('/api/ai/quiz/generate', {
    module_id: moduleId ? Number(moduleId) : null,
    title,
    description,
    learning_objectives: learningObjectives,
    theory_content: theoryContent,
    hands_on_content: handsOnContent,
    question_count: Number(questionCount),
    difficulty,
  })
  return res.data
}

export async function fetchAIQuizDrafts() {
  const res = await api.get('/api/ai/quiz/drafts')
  return res.data
}

export async function approveAIQuizDraft(draftId, reviewNotes = '', editedQuiz = null) {
  const res = await api.post(`/api/ai/quiz/drafts/${draftId}/approve`, {
    edited_quiz: editedQuiz,
    review_notes: reviewNotes || null,
  })
  return res.data
}

export async function rejectAIQuizDraft(draftId, reviewNotes = '') {
  const res = await api.post(`/api/ai/quiz/drafts/${draftId}/reject`, {
    review_notes: reviewNotes || null,
  })
  return res.data
}

export async function fetchAIMetrics({ startDate = '', endDate = '' } = {}) {
  const params = {}
  if (startDate) params.start_date = startDate
  if (endDate) params.end_date = endDate
  const res = await api.get('/api/ai/metrics', { params })
  return res.data
}
