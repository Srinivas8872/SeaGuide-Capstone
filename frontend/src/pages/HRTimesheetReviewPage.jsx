import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import Navbar from '../components/Navbar'
import {
  approveHRTimesheet,
  fetchHRDailyTimesheet,
  rejectHRTimesheet,
} from '../services/timesheetService'
import { formatDuration } from '../utils/timeFormat'

function HRTimesheetReviewPage() {
  const { timesheetId } = useParams()
  const [timesheet, setTimesheet] = useState(null)
  const [hrComments, setHrComments] = useState('')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [feedback, setFeedback] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    fetchHRDailyTimesheet(timesheetId)
      .then((data) => {
        if (active) {
          setTimesheet(data)
          setHrComments(data.hr_comments || '')
        }
      })
      .catch((err) => {
        if (active) setError(err?.response?.data?.detail || 'Failed to load timesheet.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [timesheetId])

  const handleApprove = async () => {
    setBusy(true)
    setError('')
    setFeedback('')
    try {
      const updated = await approveHRTimesheet(timesheetId, hrComments)
      setTimesheet(updated)
      setFeedback('Timesheet approved.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to approve timesheet.')
    } finally {
      setBusy(false)
    }
  }

  const handleReject = async () => {
    setError('')
    setFeedback('')
    if (hrComments.trim().length < 3) {
      setError('Mandatory feedback (at least 3 characters) is required when rejecting.')
      return
    }
    setBusy(true)
    try {
      const updated = await rejectHRTimesheet(timesheetId, hrComments.trim())
      setTimesheet(updated)
      setFeedback('Timesheet rejected with feedback.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to reject timesheet.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-4xl mx-auto px-4 py-8 space-y-6">
        <Link to="/hr/timesheets" className="text-sm text-sky-400 hover:text-sky-300">
          &larr; Back to HR Timesheets
        </Link>

        {loading && <div className="text-slate-300">Loading timesheet...</div>}

        {feedback && (
          <div className="rounded-lg bg-emerald-900/50 border border-emerald-700 px-4 py-3 text-sm text-emerald-300">
            {feedback}
          </div>
        )}

        {error && (
          <div className="rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {!loading && timesheet && (
          <>
            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-xs uppercase tracking-wider text-slate-400">
                    Daily Timesheet Review &bull; {timesheet.work_date}
                  </p>
                  <h1 className="mt-1 text-2xl font-bold text-white">
                    {timesheet.employee_name}
                  </h1>
                  <p className="text-xs text-slate-400">{timesheet.employee_email}</p>
                </div>
                <span className="rounded-full bg-slate-900 border border-slate-700 px-3 py-1 text-xs font-semibold">
                  Status: {timesheet.status}
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
                <div className="rounded-lg bg-slate-900/80 border border-slate-700 p-3">
                  <p className="text-slate-400">Verified Attendance</p>
                  <p className="mt-1 text-base font-bold text-emerald-400">
                    {formatDuration(timesheet.verified_attendance_minutes * 60)}
                  </p>
                </div>
                <div className="rounded-lg bg-slate-900/80 border border-slate-700 p-3">
                  <p className="text-slate-400">Entered Task Hours</p>
                  <p className="mt-1 text-base font-bold text-sky-400">
                    {formatDuration(timesheet.total_minutes * 60)}
                  </p>
                </div>
                <div className="rounded-lg bg-slate-900/80 border border-slate-700 p-3">
                  <p className="text-slate-400">Unaccounted</p>
                  <p className="mt-1 text-base font-bold text-amber-400">
                    {formatDuration(timesheet.unaccounted_minutes * 60)}
                  </p>
                </div>
              </div>

              {timesheet.employee_comments && (
                <p className="text-xs text-slate-300">
                  <span className="font-semibold text-slate-400">Employee Comments:</span>{' '}
                  {timesheet.employee_comments}
                </p>
              )}
            </div>

            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-3">
              <h2 className="text-lg font-semibold text-white">Module-wise Task Entries</h2>
              {timesheet.entries.map((entry) => (
                <div
                  key={entry.id}
                  className="rounded-lg bg-slate-900/80 border border-slate-700 p-4 flex flex-wrap items-start justify-between gap-3"
                >
                  <div className="space-y-1">
                    <span className="rounded bg-slate-800 border border-slate-700 px-2 py-0.5 text-[11px] text-sky-300">
                      {entry.module_or_project}
                    </span>
                    <p className="text-sm font-semibold text-white">{entry.task_title}</p>
                    <p className="text-xs text-slate-300">{entry.task_description}</p>
                  </div>
                  <span className="text-xs font-semibold text-emerald-300">
                    {entry.hours_part}h {entry.minutes_part}m
                  </span>
                </div>
              ))}
            </div>

            {timesheet.status === 'Submitted' && (
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4">
                <h2 className="text-lg font-semibold text-white">Review Decision</h2>
                <div>
                  <label className="block text-xs text-slate-300">
                    HR Comments (mandatory for rejection)
                  </label>
                  <textarea
                    rows={3}
                    value={hrComments}
                    onChange={(e) => setHrComments(e.target.value)}
                    className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
                    placeholder="Provide approval notes or rejection feedback..."
                  />
                </div>
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={handleApprove}
                    className="rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-5 py-2 text-xs font-semibold text-white transition"
                  >
                    Approve
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={handleReject}
                    className="rounded-lg bg-red-600 hover:bg-red-500 disabled:opacity-50 px-5 py-2 text-xs font-semibold text-white transition"
                  >
                    Reject with Feedback
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  )
}

export default HRTimesheetReviewPage
