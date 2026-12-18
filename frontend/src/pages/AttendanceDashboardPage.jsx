import { useCallback, useEffect, useState } from 'react'
import Navbar from '../components/Navbar'
import {
  endBreak,
  endWork,
  fetchAttendanceHistory,
  fetchAttendanceStatus,
  fetchTodayAttendance,
  fetchWeeklySummary,
  startBreak,
  startWork,
} from '../services/attendanceService'
import {
  formatDuration,
  formatISTTime,
  STATE_LABELS,
} from '../utils/timeFormat'

function AttendanceDashboardPage() {
  const [statusData, setStatusData] = useState(null)
  const [todayData, setTodayData] = useState(null)
  const [weeklyData, setWeeklyData] = useState(null)
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)
  const [acting, setActing] = useState(false)
  const [feedback, setFeedback] = useState('')
  const [error, setError] = useState('')

  const loadAll = useCallback(async () => {
    const [statusRes, todayRes, weeklyRes, historyRes] = await Promise.all([
      fetchAttendanceStatus(),
      fetchTodayAttendance(),
      fetchWeeklySummary(),
      fetchAttendanceHistory(),
    ])
    setStatusData(statusRes)
    setTodayData(todayRes)
    setWeeklyData(weeklyRes)
    setHistory(historyRes)
  }, [])

  useEffect(() => {
    let active = true
    Promise.all([
      fetchAttendanceStatus(),
      fetchTodayAttendance(),
      fetchWeeklySummary(),
      fetchAttendanceHistory(),
    ])
      .then(([statusRes, todayRes, weeklyRes, historyRes]) => {
        if (!active) return
        setStatusData(statusRes)
        setTodayData(todayRes)
        setWeeklyData(weeklyRes)
        setHistory(historyRes)
      })
      .catch((err) => {
        if (active) {
          setError(err?.response?.data?.detail || 'Failed to load attendance data.')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const runAction = async (actionFn, successMsg) => {
    setActing(true)
    setError('')
    setFeedback('')
    try {
      await actionFn()
      await loadAll()
      setFeedback(successMsg)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Action could not be completed.')
    } finally {
      setActing(false)
    }
  }

  const state = statusData?.state || 'not_started'
  const activeOrLatest = statusData?.active_session || statusData?.latest_today_session

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-6xl mx-auto px-4 py-8 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white">Attendance &amp; Work Management</h1>
            <p className="mt-1 text-sm text-slate-400">
              All times are displayed in Asia/Kolkata (IST). Explicitly start and end your work sessions.
            </p>
          </div>
          <span
            className={`rounded-full px-4 py-1.5 text-xs font-semibold border ${
              state === 'working'
                ? 'bg-emerald-900/60 text-emerald-300 border-emerald-700'
                : state === 'on_break'
                ? 'bg-amber-900/60 text-amber-300 border-amber-700'
                : state === 'completed'
                ? 'bg-sky-900/60 text-sky-300 border-sky-700'
                : 'bg-slate-800 text-slate-300 border-slate-700'
            }`}
          >
            Status: {STATE_LABELS[state] || state}
          </span>
        </div>

        {loading && <div className="text-slate-300">Loading attendance dashboard...</div>}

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

        {!loading && todayData && (
          <>
            {/* Action Controls */}
            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-base font-semibold text-white">Work Session Controls</h2>
                <p className="text-xs text-slate-400 mt-1">
                  {state === 'not_started' && 'Click Start Work to begin recording your work session.'}
                  {state === 'working' && 'Your work session is active. Take a break or end work when finished.'}
                  {state === 'on_break' && 'You are currently on a break. End your break before ending work.'}
                  {state === 'completed' && 'Your latest work session for today is completed.'}
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                {(state === 'not_started' || state === 'completed') && (
                  <button
                    type="button"
                    disabled={acting}
                    onClick={() => runAction(startWork, 'Work session started.')}
                    className="rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-5 py-2.5 text-sm font-semibold text-white transition"
                  >
                    {acting ? 'Processing...' : 'Start Work'}
                  </button>
                )}

                {state === 'working' && (
                  <>
                    <button
                      type="button"
                      disabled={acting}
                      onClick={() => runAction(startBreak, 'Break started.')}
                      className="rounded-lg bg-amber-600 hover:bg-amber-500 disabled:opacity-50 px-5 py-2.5 text-sm font-semibold text-white transition"
                    >
                      {acting ? 'Processing...' : 'Start Break'}
                    </button>
                    <button
                      type="button"
                      disabled={acting}
                      onClick={() => runAction(endWork, 'Work session completed.')}
                      className="rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-5 py-2.5 text-sm font-semibold text-white transition"
                    >
                      {acting ? 'Processing...' : 'End Work'}
                    </button>
                  </>
                )}

                {state === 'on_break' && (
                  <button
                    type="button"
                    disabled={acting}
                    onClick={() => runAction(endBreak, 'Break ended. Back to work.')}
                    className="rounded-lg bg-amber-600 hover:bg-amber-500 disabled:opacity-50 px-5 py-2.5 text-sm font-semibold text-white transition"
                  >
                    {acting ? 'Processing...' : 'End Break'}
                  </button>
                )}
              </div>
            </div>

            {/* Today's Summary Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-4">
                <p className="text-xs text-slate-400">Start Time (IST)</p>
                <p className="mt-1 text-lg font-semibold text-white">
                  {formatISTTime(activeOrLatest?.start_time)}
                </p>
              </div>
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-4">
                <p className="text-xs text-slate-400">End Time (IST)</p>
                <p className="mt-1 text-lg font-semibold text-white">
                  {formatISTTime(activeOrLatest?.end_time)}
                </p>
              </div>
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-4">
                <p className="text-xs text-slate-400">Total Session</p>
                <p className="mt-1 text-lg font-semibold text-white">
                  {formatDuration(todayData.total_duration_seconds)}
                </p>
              </div>
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-4">
                <p className="text-xs text-slate-400">Total Break</p>
                <p className="mt-1 text-lg font-semibold text-amber-400">
                  {formatDuration(todayData.total_break_seconds)}
                </p>
              </div>
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-4">
                <p className="text-xs text-slate-400">Actual Work</p>
                <p className="mt-1 text-lg font-semibold text-emerald-400">
                  {formatDuration(todayData.actual_work_seconds)}
                </p>
              </div>
            </div>

            {/* Weekly Summary */}
            {weeklyData && (
              <section className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-semibold text-white">Weekly Working-Hours Summary</h2>
                    <p className="text-xs text-slate-400">
                      {weeklyData.week_start} to {weeklyData.week_end} &bull; Working days:{' '}
                      {weeklyData.working_days.join(', ')}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-semibold text-emerald-400">
                      {formatDuration(weeklyData.actual_work_seconds)}
                    </p>
                    <p className="text-xs text-slate-400">
                      Target: {formatDuration(weeklyData.weekly_target_seconds)}
                    </p>
                  </div>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2">
                  {weeklyData.days.map((day) => (
                    <div
                      key={day.work_date}
                      className={`rounded-lg border p-3 text-xs ${
                        day.is_working_day
                          ? 'bg-slate-900/80 border-slate-700'
                          : 'bg-slate-950/50 border-slate-800 text-slate-500'
                      }`}
                    >
                      <p className="font-semibold text-slate-200">{day.day_name.slice(0, 3)}</p>
                      <p className="text-[11px] text-slate-400">{day.work_date}</p>
                      <p className="mt-2 font-semibold text-sky-400">
                        {formatDuration(day.actual_work_seconds)}
                      </p>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {/* Attendance History */}
            <section className="space-y-3">
              <h2 className="text-lg font-semibold text-white">Daily Attendance History</h2>
              {history.length === 0 ? (
                <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 text-sm text-slate-400">
                  No work sessions recorded yet.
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
                      {history.map((s) => (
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
                          <td className="px-4 py-3">
                            <span
                              className={`rounded-full px-2.5 py-0.5 font-medium ${
                                s.status === 'Completed'
                                  ? 'bg-emerald-900/60 text-emerald-300'
                                  : 'bg-sky-900/60 text-sky-300'
                              }`}
                            >
                              {s.status}
                            </span>
                          </td>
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

export default AttendanceDashboardPage
