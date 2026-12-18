import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Navbar from '../components/Navbar'
import { fetchHRAttendanceReports } from '../services/attendanceService'
import { formatDuration, STATE_LABELS } from '../utils/timeFormat'

function HRAttendanceDashboardPage() {
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    fetchHRAttendanceReports()
      .then((data) => {
        if (active) setReport(data)
      })
      .catch((err) => {
        if (active) {
          setError(err?.response?.data?.detail || 'Failed to load HR attendance report.')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-6xl mx-auto px-4 py-8 space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white">HR Attendance &amp; Work Overview</h1>
          <p className="mt-1 text-sm text-slate-400">
            Monitor employee work sessions, active breaks, and daily/weekly working hours.
          </p>
        </div>

        {loading && <div className="text-slate-300">Loading attendance overview...</div>}

        {error && (
          <div className="rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {!loading && !error && report && (
          <>
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-4">
                <p className="text-xs text-slate-400">Total Employees</p>
                <p className="mt-1 text-2xl font-bold text-white">{report.total_employees}</p>
              </div>
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-4">
                <p className="text-xs text-slate-400">Currently Working</p>
                <p className="mt-1 text-2xl font-bold text-emerald-400">
                  {report.currently_working_count}
                </p>
              </div>
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-4">
                <p className="text-xs text-slate-400">On Break</p>
                <p className="mt-1 text-2xl font-bold text-amber-400">
                  {report.currently_on_break_count}
                </p>
              </div>
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-4">
                <p className="text-xs text-slate-400">Completed Today</p>
                <p className="mt-1 text-2xl font-bold text-sky-400">
                  {report.completed_today_count}
                </p>
              </div>
            </div>

            {report.employees.length === 0 ? (
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 text-sm text-slate-400">
                No registered employees found.
              </div>
            ) : (
              <div className="overflow-x-auto rounded-xl border border-slate-700 bg-slate-800">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-950/60 text-slate-400 uppercase">
                    <tr>
                      <th className="px-4 py-3">Employee</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3">Today Work</th>
                      <th className="px-4 py-3">Today Break</th>
                      <th className="px-4 py-3">Weekly Work</th>
                      <th className="px-4 py-3">Completed Sessions</th>
                      <th className="px-4 py-3">History</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-700 text-slate-200">
                    {report.employees.map((emp) => (
                      <tr key={emp.employee_id}>
                        <td className="px-4 py-3">
                          <p className="font-medium text-white">{emp.full_name}</p>
                          <p className="text-slate-400">{emp.email}</p>
                        </td>
                        <td className="px-4 py-3">
                          <span className="rounded-full bg-slate-900 border border-slate-700 px-2.5 py-0.5 font-medium">
                            {STATE_LABELS[emp.current_state] || emp.current_state}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-emerald-300 font-semibold">
                          {formatDuration(emp.today_actual_work_seconds)}
                        </td>
                        <td className="px-4 py-3 text-amber-300">
                          {formatDuration(emp.today_break_seconds)}
                        </td>
                        <td className="px-4 py-3 text-sky-300 font-semibold">
                          {formatDuration(emp.weekly_actual_work_seconds)}
                        </td>
                        <td className="px-4 py-3">{emp.completed_sessions_count}</td>
                        <td className="px-4 py-3">
                          <Link
                            to={`/hr/attendance/employees/${emp.employee_id}`}
                            className="text-sky-400 hover:text-sky-300 font-medium"
                          >
                            View History
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  )
}

export default HRAttendanceDashboardPage
