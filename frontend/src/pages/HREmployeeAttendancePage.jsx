import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import Navbar from '../components/Navbar'
import { fetchHREmployeeAttendanceHistory } from '../services/attendanceService'
import { formatDuration, formatISTTime, STATE_LABELS } from '../utils/timeFormat'

function HREmployeeAttendancePage() {
  const { employeeId } = useParams()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    fetchHREmployeeAttendanceHistory(employeeId)
      .then((res) => {
        if (active) setData(res)
      })
      .catch((err) => {
        if (active) {
          setError(err?.response?.data?.detail || 'Failed to load employee attendance history.')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [employeeId])

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-5xl mx-auto px-4 py-8 space-y-6">
        <Link to="/hr/attendance" className="text-sm text-sky-400 hover:text-sky-300">
          &larr; Back to HR Attendance Overview
        </Link>

        {loading && <div className="text-slate-300">Loading employee attendance history...</div>}

        {error && (
          <div className="rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {!loading && !error && data && (
          <>
            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 flex flex-wrap items-center justify-between gap-4">
              <div>
                <h1 className="text-2xl font-bold text-white">{data.full_name}</h1>
                <p className="text-sm text-slate-400">{data.email}</p>
              </div>
              <span className="rounded-full bg-slate-900 border border-slate-700 px-3 py-1 text-xs font-semibold">
                Current Status: {STATE_LABELS[data.current_state] || data.current_state}
              </span>
            </div>

            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold text-white">Weekly Summary</h2>
                <span className="text-xs text-emerald-400 font-semibold">
                  {formatDuration(data.weekly_summary.actual_work_seconds)} /{' '}
                  {formatDuration(data.weekly_summary.weekly_target_seconds)}
                </span>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2">
                {data.weekly_summary.days.map((day) => (
                  <div
                    key={day.work_date}
                    className="rounded-lg bg-slate-900/80 border border-slate-700 p-3 text-xs"
                  >
                    <p className="font-semibold text-slate-200">{day.day_name.slice(0, 3)}</p>
                    <p className="text-[11px] text-slate-400">{day.work_date}</p>
                    <p className="mt-1 font-semibold text-sky-400">
                      {formatDuration(day.actual_work_seconds)}
                    </p>
                  </div>
                ))}
              </div>
            </div>

            <section className="space-y-3">
              <h2 className="text-lg font-semibold text-white">Session History (IST)</h2>
              {data.sessions.length === 0 ? (
                <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 text-sm text-slate-400">
                  No work sessions recorded for this employee.
                </div>
              ) : (
                <div className="overflow-x-auto rounded-xl border border-slate-700 bg-slate-800">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-950/60 text-slate-400 uppercase">
                      <tr>
                        <th className="px-4 py-3">Date</th>
                        <th className="px-4 py-3">Start (IST)</th>
                        <th className="px-4 py-3">End (IST)</th>
                        <th className="px-4 py-3">Breaks</th>
                        <th className="px-4 py-3">Break Time</th>
                        <th className="px-4 py-3">Actual Work</th>
                        <th className="px-4 py-3">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-700 text-slate-200">
                      {data.sessions.map((s) => (
                        <tr key={s.id}>
                          <td className="px-4 py-3 font-medium text-white">{s.work_date}</td>
                          <td className="px-4 py-3">{formatISTTime(s.start_time)}</td>
                          <td className="px-4 py-3">{formatISTTime(s.end_time)}</td>
                          <td className="px-4 py-3">{s.breaks?.length || 0}</td>
                          <td className="px-4 py-3 text-amber-300">
                            {formatDuration(s.total_break_seconds)}
                          </td>
                          <td className="px-4 py-3 text-emerald-300 font-semibold">
                            {formatDuration(s.actual_work_seconds)}
                          </td>
                          <td className="px-4 py-3">{s.status}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )}
      </main>
    </div>
  )
}

export default HREmployeeAttendancePage
