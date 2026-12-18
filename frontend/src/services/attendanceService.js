import api from './api'

// --- Employee Attendance Endpoints ---

export async function startWork() {
  const res = await api.post('/api/attendance/start-work')
  return res.data
}

export async function startBreak() {
  const res = await api.post('/api/attendance/start-break')
  return res.data
}

export async function endBreak() {
  const res = await api.post('/api/attendance/end-break')
  return res.data
}

export async function endWork() {
  const res = await api.post('/api/attendance/end-work')
  return res.data
}

export async function fetchAttendanceStatus() {
  const res = await api.get('/api/attendance/status')
  return res.data
}

export async function fetchTodayAttendance() {
  const res = await api.get('/api/attendance/today')
  return res.data
}

export async function fetchAttendanceHistory() {
  const res = await api.get('/api/attendance/history')
  return res.data
}

export async function fetchWeeklySummary() {
  const res = await api.get('/api/attendance/weekly-summary')
  return res.data
}

// --- HR / Admin Attendance Endpoints ---

export async function fetchHRAttendanceReports() {
  const res = await api.get('/api/attendance/hr/reports')
  return res.data
}

export async function fetchHREmployeeAttendanceHistory(employeeId) {
  const res = await api.get(`/api/attendance/hr/employees/${employeeId}/history`)
  return res.data
}
