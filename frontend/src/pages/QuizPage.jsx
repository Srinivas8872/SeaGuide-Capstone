import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import Navbar from '../components/Navbar'
import { fetchModuleQuiz, submitModuleQuiz } from '../services/learningService'

function QuizPage() {
  const { moduleId } = useParams()
  const navigate = useNavigate()
  const [quiz, setQuiz] = useState(null)
  const [answers, setAnswers] = useState({})
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    fetchModuleQuiz(moduleId)
      .then((data) => {
        if (active) setQuiz(data)
      })
      .catch((err) => {
        if (active) setError(err?.response?.data?.detail || 'Unable to load quiz.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [moduleId])

  const handleSelect = (questionId, optionId) => {
    setAnswers((prev) => ({ ...prev, [questionId]: optionId }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')

    if (!quiz) return
    if (Object.keys(answers).length !== quiz.questions.length) {
      setError('Please answer all questions before submitting.')
      return
    }

    setSubmitting(true)
    try {
      const payload = quiz.questions.map((q) => ({
        question_id: q.id,
        selected_option_id: answers[q.id],
      }))
      const result = await submitModuleQuiz(moduleId, payload)
      navigate(`/learning/modules/${moduleId}/results`, {
        replace: true,
        state: { latestResult: result },
      })
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to submit quiz.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-4xl mx-auto px-4 py-8">
        <Link to={`/learning/modules/${moduleId}`} className="text-sm text-sky-400 hover:text-sky-300">
          &larr; Back to Module Overview
        </Link>

        {loading && <div className="mt-6 text-slate-300">Loading quiz...</div>}

        {error && (
          <div className="mt-6 rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {!loading && quiz && (
          <form onSubmit={handleSubmit} className="mt-4 space-y-6">
            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6">
              <h1 className="text-2xl font-bold text-white">{quiz.title}</h1>
              <p className="mt-1 text-xs text-slate-400">
                Passing score: {quiz.passing_score}% &bull;{' '}
                {quiz.allow_retakes ? 'Retakes allowed' : 'Single attempt only'}
              </p>
            </div>

            {quiz.questions.map((q, idx) => (
              <div key={q.id} className="rounded-xl bg-slate-800 border border-slate-700 p-6">
                <p className="text-base font-medium text-white">
                  {idx + 1}. {q.question_text}
                </p>
                <div className="mt-4 space-y-2">
                  {q.options.map((opt) => (
                    <label
                      key={opt.id}
                      className={`flex items-center gap-3 rounded-lg border px-4 py-2.5 text-sm cursor-pointer transition ${
                        answers[q.id] === opt.id
                          ? 'bg-sky-900/40 border-sky-500 text-white'
                          : 'bg-slate-900/70 border-slate-700 text-slate-300 hover:border-slate-500'
                      }`}
                    >
                      <input
                        type="radio"
                        name={`question-${q.id}`}
                        checked={answers[q.id] === opt.id}
                        onChange={() => handleSelect(q.id, opt.id)}
                        className="accent-sky-500"
                      />
                      <span>{opt.option_text}</span>
                    </label>
                  ))}
                </div>
              </div>
            ))}

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={submitting}
                className="rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-6 py-2.5 text-sm font-semibold text-white transition"
              >
                {submitting ? 'Submitting...' : 'Submit Quiz'}
              </button>
            </div>
          </form>
        )}
      </main>
    </div>
  )
}

export default QuizPage
