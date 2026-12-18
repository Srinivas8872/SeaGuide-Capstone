import api from './api'

// --- Employee Learning Endpoints ---

export async function fetchLearningProgress() {
  const res = await api.get('/api/learning/progress')
  return res.data
}

export async function fetchModuleOverview(moduleId) {
  const res = await api.get(`/api/learning/modules/${moduleId}`)
  return res.data
}

export async function fetchModuleTheory(moduleId) {
  const res = await api.get(`/api/learning/modules/${moduleId}/theory`)
  return res.data
}

export async function fetchModuleHandsOn(moduleId) {
  const res = await api.get(`/api/learning/modules/${moduleId}/hands-on`)
  return res.data
}

export async function completeLearningStage(moduleId, stageType) {
  const res = await api.post(`/api/learning/modules/${moduleId}/stages/${stageType}/complete`)
  return res.data
}

export async function fetchModuleQuiz(moduleId) {
  const res = await api.get(`/api/learning/modules/${moduleId}/quiz`)
  return res.data
}

export async function submitModuleQuiz(moduleId, answers) {
  const res = await api.post(`/api/learning/modules/${moduleId}/quiz/submit`, { answers })
  return res.data
}

export async function fetchQuizResults(moduleId) {
  const res = await api.get(`/api/learning/modules/${moduleId}/quiz/results`)
  return res.data
}

// --- HR / Admin Learning Endpoints ---

export async function fetchHRModules() {
  const res = await api.get('/api/learning/hr/modules')
  return res.data
}

export async function fetchHRModuleDetail(moduleId) {
  const res = await api.get(`/api/learning/hr/modules/${moduleId}`)
  return res.data
}

export async function createHRModule(payload) {
  const res = await api.post('/api/learning/modules', payload)
  return res.data
}

export async function updateHRModule(moduleId, payload) {
  const res = await api.put(`/api/learning/modules/${moduleId}`, payload)
  return res.data
}

export async function fetchHREmployees() {
  const res = await api.get('/api/learning/hr/employees')
  return res.data
}

export async function assignHRModule(moduleId, employeeIds) {
  const res = await api.post(`/api/learning/modules/${moduleId}/assign`, {
    employee_ids: employeeIds,
  })
  return res.data
}

export async function fetchHRReports() {
  const res = await api.get('/api/learning/hr/reports')
  return res.data
}

export async function fetchHREmployeeResults(employeeId) {
  const res = await api.get(`/api/learning/hr/employees/${employeeId}/results`)
  return res.data
}

export async function fetchHREmployeeModuleAttempts(employeeId, moduleId) {
  const res = await api.get(
    `/api/learning/hr/employees/${employeeId}/modules/${moduleId}/attempts`
  )
  return res.data
}

export async function fetchHRAttemptDetail(employeeId, attemptId) {
  const res = await api.get(
    `/api/learning/hr/employees/${employeeId}/attempts/${attemptId}`
  )
  return res.data
}
