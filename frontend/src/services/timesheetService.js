import api from './api'

// --- Employee Daily Timesheet Endpoints ---

export async function createDailyTimesheet(workDate, employeeComments = '') {
  const res = await api.post('/api/timesheets/daily', {
    work_date: workDate,
    employee_comments: employeeComments || null,
  })
  return res.data
}

export async function fetchMyDailyTimesheets() {
  const res = await api.get('/api/timesheets/daily')
  return res.data
}

export async function fetchMyDailyTimesheet(timesheetId) {
  const res = await api.get(`/api/timesheets/daily/${timesheetId}`)
  return res.data
}

export async function generateDailyTimesheetDraft(timesheetId) {
  const res = await api.post(`/api/timesheets/daily/${timesheetId}/generate-draft`)
  return res.data
}

export async function addTimesheetEntry(timesheetId, payload) {
  const res = await api.post(`/api/timesheets/daily/${timesheetId}/entries`, payload)
  return res.data
}

export async function updateTimesheetEntry(timesheetId, entryId, payload) {
  const res = await api.put(`/api/timesheets/daily/${timesheetId}/entries/${entryId}`, payload)
  return res.data
}

export async function deleteTimesheetEntry(timesheetId, entryId) {
  const res = await api.delete(`/api/timesheets/daily/${timesheetId}/entries/${entryId}`)
  return res.data
}

export async function submitDailyTimesheet(timesheetId, payload) {
  const res = await api.post(`/api/timesheets/daily/${timesheetId}/submit`, payload)
  return res.data
}

// --- HR / Admin Timesheet Endpoints ---

export async function fetchHRDailyTimesheets(filters = {}) {
  const params = {}
  if (filters.employeeId) params.employee_id = filters.employeeId
  if (filters.workDate) params.work_date = filters.workDate
  if (filters.status) params.status = filters.status
  const res = await api.get('/api/timesheets/hr/daily', { params })
  return res.data
}

export async function fetchHRDailyTimesheet(timesheetId) {
  const res = await api.get(`/api/timesheets/hr/daily/${timesheetId}`)
  return res.data
}

export async function approveHRTimesheet(timesheetId, hrComments = '') {
  const res = await api.post(`/api/timesheets/hr/daily/${timesheetId}/approve`, {
    hr_comments: hrComments || null,
  })
  return res.data
}

export async function rejectHRTimesheet(timesheetId, hrComments) {
  const res = await api.post(`/api/timesheets/hr/daily/${timesheetId}/reject`, {
    hr_comments: hrComments,
  })
  return res.data
}

export async function fetchHRWeeklyTimesheetReport(referenceDate = '') {
  const params = referenceDate ? { reference_date: referenceDate } : {}
  const res = await api.get('/api/timesheets/hr/reports/weekly', { params })
  return res.data
}
