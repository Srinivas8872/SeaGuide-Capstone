import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import Navbar from '../components/Navbar'
import TimesheetEntryForm from '../components/TimesheetEntryForm'
import {
  addTimesheetEntry,
  deleteTimesheetEntry,
  fetchMyDailyTimesheet,
  generateDailyTimesheetDraft,
  submitDailyTimesheet,
  updateTimesheetEntry,
} from '../services/timesheetService'
import { formatDuration } from '../utils/timeFormat'

function TimesheetDetailPage() {
  const { timesheetId } = useParams()
  const [timesheet, setTimesheet] = useState(null)
  const [draftReport, setDraftReport] = useState(null)
  const [editingEntry, setEditingEntry] = useState(null)
  const [employeeComments, setEmployeeComments] = useState('')
  const [confirmUnaccounted, setConfirmUnaccounted] = useState(false)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [feedback, setFeedback] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    fetchMyDailyTimesheet(timesheetId)
      .then((data) => {
        if (active) {
          setTimesheet(data)
          setEmployeeComments(data.employee_comments || '')
        }
      })
      .catch((err) => {
        if (active) {
          setError(err?.response?.data?.detail || 'Failed to load timesheet.')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [timesheetId])

  const isEditable =
    timesheet?.status === 'Draft' || timesheet?.status === 'Rejected'

  const handleGenerateDraft = async () => {
    setBusy(true)
    setError('')
    setFeedback('')
    try {
      const res = await generateDailyTimesheetDraft(timesheetId)
      setTimesheet(res.timesheet)
      setDraftReport(res)
      setFeedback(
        res.added_entries_count > 0
          ? `Added ${res.added_entries_count} draft suggestion(s). Please confirm time spent for each.`
          : 'Draft check completed. See activity source notes below.'
      )
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to generate daily draft.')
    } finally {
      setBusy(false)
    }
  }

  const handleAddEntry = async (payload) => {
    setBusy(true)
    setError('')
    setFeedback('')
    try {
      const updated = await addTimesheetEntry(timesheetId, payload)
      setTimesheet(updated)
      setFeedback('Work entry added.')
    } catch (err) {
      const detail = err?.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Could not add entry.')
    } finally {
      setBusy(false)
    }
  }

  const handleUpdateEntry = async (payload) => {
    if (!editingEntry) return
    setBusy(true)
    setError('')
    setFeedback('')
    try {
      const updated = await updateTimesheetEntry(timesheetId, editingEntry.id, payload)
      setTimesheet(updated)
      setEditingEntry(null)
      setFeedback('Work entry updated.')
    } catch (err) {
      const detail = err?.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Could not update entry.')
    } finally {
      setBusy(false)
    }
  }

  const handleDeleteEntry = async (entryId) => {
    setBusy(true)
    setError('')
    setFeedback('')
    try {
      const updated = await deleteTimesheetEntry(timesheetId, entryId)
      setTimesheet(updated)
      setFeedback('Work entry deleted.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not delete entry.')
    } finally {
      setBusy(false)
    }
  }

  const handleSubmitTimesheet = async (e) => {
    e.preventDefault()
    setError('')
    setFeedback('')

    if (!window.confirm('Confirm submitting this daily timesheet for HR/Admin review?')) {
      return
    }

    setBusy(true)
    try {
      const updated = await submitDailyTimesheet(timesheetId, {
        employee_comments: employeeComments.trim() || null,
        confirm_unaccounted_hours: confirmUnaccounted,
      })
      setTimesheet(updated)
      setFeedback('Daily timesheet submitted for review.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to submit timesheet.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-5xl mx-auto px-4 py-8 space-y-6">
        <Link to="/timesheets" className="text-sm text-sky-400 hover:text-sky-300">
          &larr; Back to Daily Timesheets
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
            {/* Header & Hour Summary */}
            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-xs uppercase tracking-wider text-slate-400">
                    Daily Timesheet &bull; {timesheet.employee_name}
                  </p>
                  <h1 className="mt-1 text-2xl font-bold text-white">
                    {timesheet.work_date}
                  </h1>
                </div>
                <div className="flex items-center gap-3">
                  {isEditable && (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={handleGenerateDraft}
                      className="rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white transition"
                    >
                      Generate Daily Timesheet Draft
                    </button>
                  )}
                  <span
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      timesheet.status === 'Approved'
                        ? 'bg-emerald-900/60 text-emerald-300 border border-emerald-700'
                        : timesheet.status === 'Rejected'
                        ? 'bg-red-900/60 text-red-300 border border-red-700'
                        : timesheet.status === 'Submitted'
                        ? 'bg-sky-900/60 text-sky-300 border border-sky-700'
                        : 'bg-slate-700 text-slate-200'
                    }`}
                  >
                    {timesheet.status}
                  </span>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div className="rounded-lg bg-slate-900/80 border border-slate-700 p-4">
                  <p className="text-xs text-slate-400">Verified Attendance Hours</p>
                  <p className="mt-1 text-lg font-bold text-emerald-400">
                    {formatDuration(timesheet.verified_attendance_minutes * 60)} (
                    {timesheet.verified_attendance_hours_decimal}h)
                  </p>
                </div>
                <div className="rounded-lg bg-slate-900/80 border border-slate-700 p-4">
                  <p className="text-xs text-slate-400">Entered Task Hours</p>
                  <p className="mt-1 text-lg font-bold text-sky-400">
                    {formatDuration(timesheet.total_minutes * 60)} (
                    {timesheet.total_hours_decimal}h)
                  </p>
                </div>
                <div className="rounded-lg bg-slate-900/80 border border-slate-700 p-4">
                  <p className="text-xs text-slate-400">Unaccounted Hours</p>
                  <p className="mt-1 text-lg font-bold text-amber-400">
                    {formatDuration(timesheet.unaccounted_minutes * 60)}
                  </p>
                </div>
              </div>

              {timesheet.unaccounted_minutes > 0 && (
                <div className="rounded-lg bg-amber-950/40 border border-amber-700 px-4 py-3 text-xs text-amber-300">
                  Warning: You have {formatDuration(timesheet.unaccounted_minutes * 60)} of
                  verified attendance not yet accounted for in task entries.
                </div>
              )}

              {timesheet.status === 'Rejected' && timesheet.hr_comments && (
                <div className="rounded-lg bg-red-950/50 border border-red-700 px-4 py-3 text-xs text-red-200">
                  <span className="font-semibold">HR Feedback:</span> {timesheet.hr_comments}
                </div>
              )}
            </div>

            {/* AI Draft Report */}
            {draftReport && (
              <div className="rounded-xl bg-slate-800 border border-indigo-700/70 p-5 space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-indigo-300">
                    Draft Generation Summary ({draftReport.generator_mode})
                  </h2>
                  <span className="text-slate-400">
                    AI Provider Configured: {draftReport.ai_provider_configured ? 'Yes' : 'No (Placeholder)'}
                  </span>
                </div>
                {draftReport.available_sources.length > 0 && (
                  <p className="text-slate-300">
                    <span className="font-semibold">Available Sources:</span>{' '}
                    {draftReport.available_sources.join(', ')}
                  </p>
                )}
                {draftReport.missing_sources.length > 0 && (
                  <p className="text-slate-400">
                    <span className="font-semibold">Missing Sources:</span>{' '}
                    {draftReport.missing_sources.join('; ')}
                  </p>
                )}
                <ul className="list-disc list-inside text-slate-300 space-y-1">
                  {draftReport.notes.map((n, idx) => (
                    <li key={idx}>{n}</li>
                  ))}
                </ul>
              </div>
            )}

            {/* Entries List */}
            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4">
              <h2 className="text-lg font-semibold text-white">Daily Work Entries</h2>

              {timesheet.entries.length === 0 ? (
                <p className="text-sm text-slate-400">No work entries added yet.</p>
              ) : (
                <div className="space-y-3">
                  {timesheet.entries.map((entry) => (
                    <div
                      key={entry.id}
                      className="rounded-lg bg-slate-900/80 border border-slate-700 p-4 space-y-2"
                    >
                      {editingEntry?.id === entry.id ? (
                        <TimesheetEntryForm
                          initialEntry={entry}
                          onSubmit={handleUpdateEntry}
                          onCancel={() => setEditingEntry(null)}
                          submitting={busy}
                        />
                      ) : (
                        <div className="flex flex-wrap items-start justify-between gap-3">
                          <div className="space-y-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="rounded bg-slate-800 border border-slate-700 px-2 py-0.5 text-[11px] font-medium text-sky-300">
                                {entry.module_or_project}
                              </span>
                              {entry.is_ai_suggested && (
                                <span className="rounded bg-indigo-900/60 border border-indigo-700 px-2 py-0.5 text-[11px] font-medium text-indigo-300">
                                  Draft Suggestion
                                </span>
                              )}
                              <h3 className="text-sm font-semibold text-white">
                                {entry.task_title}
                              </h3>
                            </div>
                            <p className="text-xs text-slate-300">{entry.task_description}</p>
                          </div>

                          <div className="flex items-center gap-3">
                            <span className="text-xs font-semibold text-emerald-300">
                              {entry.hours_part}h {entry.minutes_part}m
                            </span>
                            {isEditable && (
                              <>
                                <button
                                  type="button"
                                  onClick={() => setEditingEntry(entry)}
                                  className="text-xs text-sky-400 hover:text-sky-300"
                                >
                                  Edit
                                </button>
                                <button
                                  type="button"
                                  disabled={busy}
                                  onClick={() => handleDeleteEntry(entry.id)}
                                  className="text-xs text-red-400 hover:text-red-300"
                                >
                                  Delete
                                </button>
                              </>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Add Entry Form */}
            {isEditable && !editingEntry && (
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4">
                <h2 className="text-lg font-semibold text-white">Add Work Entry</h2>
                <TimesheetEntryForm onSubmit={handleAddEntry} submitting={busy} />
              </div>
            )}

            {/* Submit Section */}
            {isEditable && (
              <form
                onSubmit={handleSubmitTimesheet}
                className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4"
              >
                <h2 className="text-lg font-semibold text-white">Confirm &amp; Submit</h2>
                <div>
                  <label className="block text-xs text-slate-300">
                    Employee Comments (optional)
                  </label>
                  <textarea
                    rows={2}
                    value={employeeComments}
                    onChange={(e) => setEmployeeComments(e.target.value)}
                    className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
                    placeholder="Notes for HR/Admin reviewer..."
                  />
                </div>

                {timesheet.unaccounted_minutes > 0 && (
                  <label className="flex items-center gap-2 text-xs text-amber-300">
                    <input
                      type="checkbox"
                      checked={confirmUnaccounted}
                      onChange={(e) => setConfirmUnaccounted(e.target.checked)}
                      className="accent-amber-500"
                    />
                    I confirm submitting this timesheet with{' '}
                    {formatDuration(timesheet.unaccounted_minutes * 60)} unaccounted.
                  </label>
                )}

                <div className="flex justify-end">
                  <button
                    type="submit"
                    disabled={busy || timesheet.entries.length === 0}
                    className="rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-6 py-2.5 text-sm font-semibold text-white transition"
                  >
                    {busy ? 'Submitting...' : 'Submit Daily Timesheet'}
                  </button>
                </div>
              </form>
            )}
          </>
        )}
      </main>
    </div>
  )
}

export default TimesheetDetailPage
