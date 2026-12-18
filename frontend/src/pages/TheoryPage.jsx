import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import Navbar from '../components/Navbar'
import {
  completeLearningStage,
  fetchModuleOverview,
  fetchModuleTheory,
} from '../services/learningService'

function TheoryPage() {
  const { moduleId } = useParams()
  const navigate = useNavigate()
  const [stage, setStage] = useState(null)
  const [completed, setCompleted] = useState(false)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    Promise.all([fetchModuleTheory(moduleId), fetchModuleOverview(moduleId)])
      .then(([stageData, overview]) => {
        if (active) {
          setStage(stageData)
          setCompleted(Boolean(overview?.progress?.theory_completed))
        }
      })
      .catch((err) => {
        if (active) setError(err?.response?.data?.detail || 'Unable to load Theory content.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [moduleId])

  const handleComplete = async () => {
    setSubmitting(true)
    setError('')
    try {
      await completeLearningStage(moduleId, 'theory')
      setCompleted(true)
      navigate(`/learning/modules/${moduleId}/hands-on`)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to mark Theory as completed.')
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

        {loading && <div className="mt-6 text-slate-300">Loading Theory...</div>}

        {error && (
          <div className="mt-6 rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {!loading && stage && (
          <div className="mt-4 rounded-xl bg-slate-800 border border-slate-700 p-6">
            <div className="flex items-center justify-between gap-3">
              <h1 className="text-2xl font-bold text-white">{stage.title}</h1>
              {completed && (
                <span className="rounded-full bg-emerald-900/60 border border-emerald-700 px-3 py-1 text-xs font-semibold text-emerald-300">
                  Completed
                </span>
              )}
            </div>

            <div className="mt-5 whitespace-pre-wrap text-slate-200 leading-relaxed text-sm">
              {stage.content}
            </div>

            <div className="mt-8 pt-4 border-t border-slate-700 flex items-center justify-end gap-3">
              {completed ? (
                <Link
                  to={`/learning/modules/${moduleId}/hands-on`}
                  className="rounded-lg bg-sky-600 hover:bg-sky-500 px-5 py-2.5 text-sm font-semibold text-white transition"
                >
                  Continue to Hands-on &rarr;
                </Link>
              ) : (
                <button
                  type="button"
                  onClick={handleComplete}
                  disabled={submitting}
                  className="rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-5 py-2.5 text-sm font-semibold text-white transition"
                >
                  {submitting ? 'Saving...' : 'Mark Theory as Completed'}
                </button>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  )
}

export default TheoryPage
