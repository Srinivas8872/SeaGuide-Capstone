import { useState } from 'react'
import MarkdownMessage from '../components/MarkdownMessage'
import Navbar from '../components/Navbar'
import SourcesList from '../components/SourcesList'
import { askAIAssistant } from '../services/aiService'

function AIAssistantPage() {
  const [question, setQuestion] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleAsk = async (e) => {
    e.preventDefault()
    setError('')
    if (!question.trim()) {
      setError('Please enter a question.')
      return
    }

    setLoading(true)
    try {
      const data = await askAIAssistant(question.trim())
      setResult(data)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to reach AI Knowledge Assistant.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-4xl mx-auto px-4 py-8 space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white">SeaGuide AI Knowledge Assistant</h1>
          <p className="mt-1 text-sm text-slate-400">
            Ask questions about your authorized learning modules and company policies. Answers are grounded in indexed SeaGuide knowledge.
          </p>
        </div>

        <form
          onSubmit={handleAsk}
          className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4"
        >
          <label htmlFor="aiQuestion" className="block text-sm font-medium text-slate-200">
            Your Question
          </label>
          <textarea
            id="aiQuestion"
            rows={3}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white placeholder-slate-500"
            placeholder="e.g., Summarize the security onboarding module or explain break rules..."
            required
          />
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={loading}
              className="rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-5 py-2 text-sm font-semibold text-white transition"
            >
              {loading ? 'Searching & Generating...' : 'Ask Assistant'}
            </button>
          </div>
        </form>

        {error && (
          <div className="rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {result && (
          <div className="space-y-4">
            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-base font-semibold text-white">Assistant Response</h2>
                <div className="flex items-center gap-2 text-xs">
                  <span
                    className={`rounded-full px-2.5 py-0.5 font-medium ${
                      result.sufficient_context
                        ? 'bg-emerald-900/60 text-emerald-300 border border-emerald-700'
                        : 'bg-amber-900/60 text-amber-300 border border-amber-700'
                    }`}
                  >
                    {result.sufficient_context ? 'Grounded Context Found' : 'Insufficient Context'}
                  </span>
                  {result.used_fallback && (
                    <span className="rounded-full bg-slate-700 px-2.5 py-0.5 text-slate-300">
                      Fallback Mode
                    </span>
                  )}
                </div>
              </div>
              <MarkdownMessage content={result.answer} />
              <SourcesList sources={result.sources || []} idPrefix="page" />
            </div>
          </div>
        )}
      </main>
    </div>
  )
}

export default AIAssistantPage
