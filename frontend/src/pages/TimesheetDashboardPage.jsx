import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import Navbar from '../components/Navbar'
import {
  createDailyTimesheet,
  fetchMyDailyTimesheets,
} from '../services/timesheetService'
import { formatDuration } from '../utils/timeFormat'

function todayISTDateString() {
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Kolkata',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(new Date())
}

function TimesheetDashboardPage() {
  const navigate = useNavigate()
  const [timesheets, setTimesheets] = useState([])
  const [workDate, setWorkDate] = useState(todayISTDateString)
  const [loading, setLoading] = useState(true)
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    fetchMyDailyTimesheets()
      .then((data) => {
        if (active) setTimesheets(data)
      })
      .catch((err) => {
        if (active) {
          setError(err?.response?.data?.detail || 'Failed to load daily timesheets.')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const handleCreate = async (e) => {
    e.preventDefault()
    setError('')
    setCreating(true)
    try {
      const created = await createDailyTimesheet(workDate)
      navigate(`/timesheets/${created.id}`)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not create daily timesheet.')
    } finally {
      setCreating(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-6xl mx-auto px-4 py-8 space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Daily Timesheets</h1>
          <p className="mt-1 text-sm text-slate-400">
            Prepare and submit one daily timesheet per working day based on your verified attendance.
          </p>
        </div>

        <form
          onSubmit={handleCreate}
          className="rounded-xl bg-slate-800 border border-slate-700 p-5 flex flex-wrap items-end gap-4"
        >
          <div>
            <label htmlFor="workDate" className="block text-xs text-slate-300">
              Working Date
            </label>
            <input
              id="workDate"
              type="date"
              value={workDate}
              onChange={(e) => setWorkDate(e.target.value)}
              className="mt-1 rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
              required
            />
          </div>
          <button
            type="submit"
            disabled={creating}
            className="rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-5 py-2.5 text-sm font-semibold text-white transition"
          >
            {creating ? 'Creating...' : '+ Create Daily Timesheet'}
          </button>
        </form>

        {error && (
          <div className="rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {loading ? (
          <div className="text-slate-300">Loading your daily timesheets...</div>
        ) : timesheets.length === 0 ? (
          <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 text-sm text-slate-400">
            No daily timesheets created yet. Select a working date above to begin.
          </div>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-slate-700 bg-slate-800">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950/60 text-slate-400 uppercase">
                <tr>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Entries</th>
                  <th className="px-4 py-3">Task Hours</th>
                  <th className="px-4 py-3">Verified Attendance</th>
                  <th className="px-4 py-3">Unaccounted</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700 text-slate-200">
                {timesheets.map((ts) => (
                  <tr key={ts.id}>
                    <td className="px-4 py-3 font-medium text-white">{ts.work_date}</td>
                    <td className="px-4 py-3">{ts.entries.length}</td>
                    <td className="px-4 py-3 text-sky-300 font-semibold">
                      {formatDuration(ts.total_minutes * 60)} ({ts.total_hours_decimal}h)
                    </td>
                    <td className="px-4 py-3 text-emerald-300">
                      {formatDuration(ts.verified_attendance_minutes * 60)} (
                      {ts.verified_attendance_hours_decimal}h)
                    </td>
                    <td className="px-4 py-3 text-amber-300">
                      {formatDuration(ts.unaccounted_minutes * 60)}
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
                        to={`/timesheets/${ts.id}`}
                        className="text-sky-400 hover:text-sky-300 font-semibold"
                      >
                        Open
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  )
}

export default TimesheetDashboardPage
