import { useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import Navbar from '../components/Navbar'
import { fetchQuizResults } from '../services/learningService'

function QuizResultsPage() {
  const { moduleId } = useParams()
  const location = useLocation()
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    fetchQuizResults(moduleId)
      .then((data) => {
        if (active) setResults(data)
      })
      .catch((err) => {
        if (active) setError(err?.response?.data?.detail || 'Unable to load quiz results.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [moduleId])

  const latest = location.state?.latestResult || results[0]

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-4xl mx-auto px-4 py-8">
        <Link to={`/learning/modules/${moduleId}`} className="text-sm text-sky-400 hover:text-sky-300">
          &larr; Back to Module Overview
        </Link>

        {loading && <div className="mt-6 text-slate-300">Loading quiz results...</div>}

        {error && (
          <div className="mt-6 rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {!loading && latest && (
          <div className="mt-4 space-y-6">
            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <h1 className="text-2xl font-bold text-white">Quiz Results</h1>
                  <p className="mt-1 text-sm text-slate-400">
                    Score: {latest.score}% ({latest.correct_count}/{latest.total_questions} correct) &bull;
                    Required: {latest.passing_score}%
                  </p>
                </div>
                <span
                  className={`rounded-full px-4 py-1 text-sm font-semibold ${
                    latest.passed
                      ? 'bg-emerald-900/60 text-emerald-300 border border-emerald-700'
                      : 'bg-red-900/60 text-red-300 border border-red-700'
                  }`}
                >
                  {latest.passed ? 'Passed' : 'Not Passed'}
                </span>
              </div>

              {latest.allow_retakes && (
                <div className="mt-4">
                  <Link
                    to={`/learning/modules/${moduleId}/quiz`}
                    className="inline-block rounded-lg bg-sky-600 hover:bg-sky-500 px-4 py-2 text-xs font-semibold text-white transition"
                  >
                    Retake Quiz
                  </Link>
                </div>
              )}
            </div>

            {latest.feedback?.length > 0 && (
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4">
                <h2 className="text-lg font-semibold text-white">Question Feedback</h2>
                {latest.feedback.map((item, idx) => (
                  <div
                    key={item.question_id}
                    className={`rounded-lg border p-4 ${
                      item.is_correct
                        ? 'bg-emerald-950/30 border-emerald-800'
                        : 'bg-red-950/30 border-red-800'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-sm font-medium text-white">
                        {idx + 1}. {item.question_text}
                      </p>
                      <span
                        className={`text-xs font-semibold ${
                          item.is_correct ? 'text-emerald-400' : 'text-red-400'
                        }`}
                      >
                        {item.is_correct ? 'Correct' : 'Incorrect'}
                      </span>
                    </div>
                    {item.explanation && (
                      <p className="mt-2 text-xs text-slate-300">{item.explanation}</p>
                    )}
                  </div>
                ))}
              </div>
            )}

            {results.length > 1 && (
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-6">
                <h2 className="text-lg font-semibold text-white">Attempt History</h2>
                <div className="mt-3 space-y-2">
                  {results.map((attempt, idx) => (
                    <div
                      key={attempt.id}
                      className="flex items-center justify-between text-sm bg-slate-900/70 rounded-lg px-4 py-2"
                    >
                      <span className="text-slate-300">Attempt #{results.length - idx}</span>
                      <span className="text-white font-medium">{attempt.score}%</span>
                      <span className={attempt.passed ? 'text-emerald-400' : 'text-red-400'}>
                        {attempt.passed ? 'Passed' : 'Failed'}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  )
}

export default QuizResultsPage
