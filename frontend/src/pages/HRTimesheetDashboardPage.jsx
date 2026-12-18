import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Navbar from '../components/Navbar'
import { fetchHREmployees } from '../services/learningService'
import {
  fetchHRDailyTimesheets,
  fetchHRWeeklyTimesheetReport,
} from '../services/timesheetService'
import { formatDuration } from '../utils/timeFormat'

function HRTimesheetDashboardPage() {
  const [timesheets, setTimesheets] = useState([])
  const [weeklyReport, setWeeklyReport] = useState(null)
  const [employees, setEmployees] = useState([])
  const [employeeId, setEmployeeId] = useState('')
  const [workDate, setWorkDate] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadFiltered = useCallback(async (empId, wDate, stat) => {
    const data = await fetchHRDailyTimesheets({
      employeeId: empId || undefined,
      workDate: wDate || undefined,
      status: stat || undefined,
    })
    setTimesheets(data)
  }, [])

  useEffect(() => {
    let active = true
    Promise.all([
      fetchHRDailyTimesheets(),
      fetchHRWeeklyTimesheetReport(),
      fetchHREmployees(),
    ])
      .then(([tsData, weeklyData, empData]) => {
        if (!active) return
        setTimesheets(tsData)
        setWeeklyReport(weeklyData)
        setEmployees(empData)
      })
      .catch((err) => {
        if (active) {
          setError(err?.response?.data?.detail || 'Failed to load HR timesheet data.')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const handleApplyFilters = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await loadFiltered(employeeId, workDate, statusFilter)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to filter timesheets.')
    }
  }

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-6xl mx-auto px-4 py-8 space-y-8">
        <div>
          <h1 className="text-2xl font-bold text-white">HR Daily Timesheet Review</h1>
          <p className="mt-1 text-sm text-slate-400">
            Review daily employee timesheets, compare against verified attendance, and view weekly summaries.
          </p>
        </div>

        <form
          onSubmit={handleApplyFilters}
          className="rounded-xl bg-slate-800 border border-slate-700 p-4 flex flex-wrap items-end gap-4"
        >
          <div>
            <label className="block text-xs text-slate-400">Employee</label>
            <select
              value={employeeId}
              onChange={(e) => setEmployeeId(e.target.value)}
              className="mt-1 rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-white"
            >
              <option value="">All Employees</option>
              {employees.map((emp) => (
                <option key={emp.id} value={emp.id}>
                  {emp.full_name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs text-slate-400">Working Date</label>
            <input
              type="date"
              value={workDate}
              onChange={(e) => setWorkDate(e.target.value)}
              className="mt-1 rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-white"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400">Status</label>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="mt-1 rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-white"
            >
              <option value="">All Statuses</option>
              <option value="Draft">Draft</option>
              <option value="Submitted">Submitted</option>
              <option value="Approved">Approved</option>
              <option value="Rejected">Rejected</option>
            </select>
          </div>

          <button
            type="submit"
            className="rounded-lg bg-sky-600 hover:bg-sky-500 px-4 py-2 text-xs font-semibold text-white transition"
          >
            Apply Filters
          </button>
        </form>

        {error && (
          <div className="rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {loading ? (
          <div className="text-slate-300">Loading timesheets...</div>
        ) : (
          <>
            <section className="space-y-3">
              <h2 className="text-lg font-semibold text-white">Daily Employee Timesheets</h2>
              {timesheets.length === 0 ? (
                <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 text-sm text-slate-400">
                  No daily timesheets match the selected filters.
                </div>
              ) : (
                <div className="overflow-x-auto rounded-xl border border-slate-700 bg-slate-800">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-950/60 text-slate-400 uppercase">
                      <tr>
                        <th className="px-4 py-3">Employee</th>
                        <th className="px-4 py-3">Date</th>
                        <th className="px-4 py-3">Task Hours</th>
                        <th className="px-4 py-3">Verified Attendance</th>
                        <th className="px-4 py-3">Status</th>
                        <th className="px-4 py-3">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-700 text-slate-200">
                      {timesheets.map((ts) => (
                        <tr key={ts.id}>
                          <td className="px-4 py-3">
                            <p className="font-medium text-white">{ts.employee_name}</p>
                            <p className="text-slate-400">{ts.employee_email}</p>
                          </td>
                          <td className="px-4 py-3">{ts.work_date}</td>
                          <td className="px-4 py-3 text-sky-300 font-semibold">
                            {formatDuration(ts.total_minutes * 60)}
                          </td>
                          <td className="px-4 py-3 text-emerald-300">
                            {formatDuration(ts.verified_attendance_minutes * 60)}
                          </td>
                          <td className="px-4 py-3">
                            <span
                              className={`rounded-full px-2.5 py-0.5 font-medium ${
                                ts.status === 'Approved'
                                  ? 'bg-emerald-900/60 text-emerald-300'
                                  : ts.status === 'Rejected'
                                  ? 'bg-red-900/60 text-red-300'
                                  : ts.status === 'Submitted'
                                  ? 'bg-sky-900/60 text-sky-300'
                                  : 'bg-slate-700 text-slate-200'
                              }`}
                            >
                              {ts.status}
                            </span>
                          </td>
                          <td className="px-4 py-3">
                            <Link
                              to={`/hr/timesheets/${ts.id}`}
                              className="text-sky-400 hover:text-sky-300 font-semibold"
                            >
                              Review
                            </Link>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            {weeklyReport && (
              <section className="space-y-3">
                <h2 className="text-lg font-semibold text-white">
                  Weekly Submission Summary ({weeklyReport.week_start} to {weeklyReport.week_end})
                </h2>
                <div className="overflow-x-auto rounded-xl border border-slate-700 bg-slate-800">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-950/60 text-slate-400 uppercase">
                      <tr>
                        <th className="px-4 py-3">Employee</th>
                        <th className="px-4 py-3">Daily Sheets</th>
                        <th className="px-4 py-3">Submitted</th>
                        <th className="px-4 py-3">Approved</th>
                        <th className="px-4 py-3">Rejected</th>
                        <th className="px-4 py-3">Task Hours</th>
                        <th className="px-4 py-3">Verified Attendance</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-700 text-slate-200">
                      {weeklyReport.employees.map((emp) => (
                        <tr key={emp.employee_id}>
                          <td className="px-4 py-3 font-medium text-white">
                            {emp.employee_name}
                          </td>
                          <td className="px-4 py-3">{emp.daily_timesheets_count}</td>
                          <td className="px-4 py-3 text-sky-300">{emp.submitted_count}</td>
                          <td className="px-4 py-3 text-emerald-300">{emp.approved_count}</td>
                          <td className="px-4 py-3 text-red-300">{emp.rejected_count}</td>
                          <td className="px-4 py-3">
                            {formatDuration(emp.total_task_minutes * 60)}
                          </td>
                          <td className="px-4 py-3">
                            {formatDuration(emp.verified_attendance_minutes * 60)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            )}
          </>
        )}
      </main>
    </div>
  )
}

export default HRTimesheetDashboardPage
