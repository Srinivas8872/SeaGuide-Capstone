import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import Navbar from '../components/Navbar'
import { fetchHRAttemptDetail } from '../services/learningService'

function HRAttemptDetailPage() {
  const { employeeId, attemptId } = useParams()
  const [detail, setDetail] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    fetchHRAttemptDetail(employeeId, attemptId)
      .then((res) => {
        if (active) setDetail(res)
      })
      .catch((err) => {
        if (active) {
          setError(err?.response?.data?.detail || 'Failed to load attempt details.')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [employeeId, attemptId])

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-4xl mx-auto px-4 py-8 space-y-6">
        <Link
          to={`/hr/learning/employees/${employeeId}/results`}
          className="text-sm text-sky-400 hover:text-sky-300"
        >
          &larr; Back to Employee Performance Overview
        </Link>

        {loading && <div className="text-slate-300">Loading attempt breakdown...</div>}

        {error && (
          <div className="rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {!loading && !error && detail && (
          <>
            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-xs uppercase tracking-wider text-slate-400">
                    {detail.module_title} &bull; {detail.quiz_title}
                  </p>
                  <h1 className="mt-1 text-2xl font-bold text-white">
                    {detail.employee.full_name}
                  </h1>
                  <p className="text-xs text-slate-400">{detail.employee.email}</p>
                </div>
                <span
                  className={`rounded-full px-4 py-1 text-sm font-semibold ${
                    detail.passed
                      ? 'bg-emerald-900/60 text-emerald-300 border border-emerald-700'
                      : 'bg-red-900/60 text-red-300 border border-red-700'
                  }`}
                >
                  {detail.passed ? 'Passed' : 'Failed'} ({detail.score}%)
                </span>
              </div>
              <p className="mt-3 text-xs text-slate-300">
                Score: {detail.correct_count}/{detail.total_questions} correct &bull; Required:{' '}
                {detail.passing_score}%
              </p>
            </div>

            <div className="space-y-4">
              <h2 className="text-lg font-semibold text-white">Question-wise Answers</h2>
              {detail.answers.map((item, idx) => (
                <div
                  key={item.question_id}
                  className={`rounded-xl border p-5 space-y-2 ${
                    item.is_correct
                      ? 'bg-emerald-950/30 border-emerald-800'
                      : 'bg-red-950/30 border-red-800'
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <p className="text-sm font-semibold text-white">
                      {idx + 1}. {item.question_text}
                    </p>
                    <span
                      className={`shrink-0 text-xs font-semibold ${
                        item.is_correct ? 'text-emerald-400' : 'text-red-400'
                      }`}
                    >
                      {item.is_correct ? 'Correct' : 'Incorrect'}
                    </span>
                  </div>
                  <p className="text-xs text-slate-300">
                    <span className="text-slate-400">Selected Answer:</span>{' '}
                    {item.selected_option_text}
                  </p>
                  {!item.is_correct && item.correct_option_text && (
                    <p className="text-xs text-emerald-300">
                      <span className="text-slate-400">Correct Answer:</span>{' '}
                      {item.correct_option_text}
                    </p>
                  )}
                  {item.explanation && (
                    <p className="text-xs text-slate-400 pt-1">
                      <span className="font-medium text-slate-300">Feedback:</span>{' '}
                      {item.explanation}
                    </p>
                  )}
                </div>
              ))}
            </div>
          </>
        )}
      </main>
    </div>
  )
}

export default HRAttemptDetailPage
