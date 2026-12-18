import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import Navbar from '../components/Navbar'
import { fetchHREmployeeResults } from '../services/learningService'

function HREmployeeResultsPage() {
  const { employeeId } = useParams()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    fetchHREmployeeResults(employeeId)
      .then((res) => {
        if (active) setData(res)
      })
      .catch((err) => {
        if (active) {
          setError(err?.response?.data?.detail || 'Failed to load employee quiz results.')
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
        <Link to="/hr/learning" className="text-sm text-sky-400 hover:text-sky-300">
          &larr; Back to HR Learning Dashboard
        </Link>

        {loading && <div className="text-slate-300">Loading employee quiz performance...</div>}

        {error && (
          <div className="rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {!loading && !error && data && (
          <>
            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6">
              <p className="text-xs uppercase tracking-wider text-slate-400">
                Employee Performance Overview
              </p>
              <h1 className="mt-1 text-2xl font-bold text-white">{data.employee.full_name}</h1>
              <p className="text-sm text-slate-400">{data.employee.email}</p>
            </div>

            {data.modules.length === 0 ? (
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 text-sm text-slate-400">
                No learning modules assigned to this employee yet.
              </div>
            ) : (
              <div className="space-y-4">
                {data.modules.map((mod) => (
                  <div
                    key={mod.module_id}
                    className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div>
                        <h2 className="text-lg font-semibold text-white">{mod.module_title}</h2>
                        <p className="text-xs text-slate-400 mt-1">
                          Pass threshold: {mod.passing_score}% &bull; Attempts: {mod.attempts_count}
                          {mod.best_score !== null ? ` • Best Score: ${mod.best_score}%` : ''}
                        </p>
                      </div>
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold ${
                          mod.is_completed
                            ? 'bg-emerald-900/60 text-emerald-300 border border-emerald-700'
                            : 'bg-amber-900/50 text-amber-300 border border-amber-700'
                        }`}
                      >
                        {mod.is_completed ? 'Completed' : 'Pending'}
                      </span>
                    </div>

                    <div className="flex flex-wrap gap-4 text-xs">
                      <span className={mod.theory_completed ? 'text-emerald-400' : 'text-slate-400'}>
                        {mod.theory_completed ? '✓ Theory Completed' : '○ Theory Pending'}
                      </span>
                      <span className={mod.hands_on_completed ? 'text-emerald-400' : 'text-slate-400'}>
                        {mod.hands_on_completed ? '✓ Hands-on Completed' : '○ Hands-on Pending'}
                      </span>
                      <span className={mod.quiz_passed ? 'text-emerald-400' : 'text-slate-400'}>
                        {mod.quiz_passed ? '✓ Quiz Passed' : '○ Quiz Not Passed'}
                      </span>
                    </div>

                    {mod.attempts.length > 0 ? (
                      <div className="space-y-2 pt-2 border-t border-slate-700">
                        <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                          Quiz Attempts
                        </p>
                        {mod.attempts.map((attempt, idx) => (
                          <div
                            key={attempt.attempt_id}
                            className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-slate-900/70 border border-slate-700 px-4 py-2.5 text-xs"
                          >
                            <div className="flex items-center gap-4">
                              <span className="text-slate-300 font-medium">
                                Attempt #{mod.attempts.length - idx}
                              </span>
                              <span className="text-white font-semibold">
                                {attempt.score}% ({attempt.correct_count}/{attempt.total_questions})
                              </span>
                              <span
                                className={
                                  attempt.passed ? 'text-emerald-400 font-medium' : 'text-red-400 font-medium'
                                }
                              >
                                {attempt.passed ? 'Passed' : 'Failed'}
                              </span>
                            </div>
                            <Link
                              to={`/hr/learning/employees/${employeeId}/attempts/${attempt.attempt_id}`}
                              className="rounded-lg bg-sky-600 hover:bg-sky-500 px-3 py-1.5 font-semibold text-white transition"
                            >
                              Inspect Answers
                            </Link>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-slate-400 pt-2 border-t border-slate-700">
                        No quiz attempts submitted yet.
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </main>
    </div>
  )
}

export default HREmployeeResultsPage
