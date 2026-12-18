import { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { useAuth } from '../context/useAuth'
import { askAIAssistant } from '../services/aiService'
import { CloseIcon, SparklesIcon } from './Icons'
import MarkdownMessage from './MarkdownMessage'
import SourcesList from './SourcesList'

const HIDDEN_PATHS = ['/login', '/register', '/agent']

function FloatingAIAssistant() {
  const { isAuthenticated, loading: authLoading } = useAuth()
  const location = useLocation()

  const [isOpen, setIsOpen] = useState(false)
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const fabRef = useRef(null)
  const inputRef = useRef(null)
  const listEndRef = useRef(null)

  const isHiddenRoute = HIDDEN_PATHS.includes(location.pathname)
  const shouldRender = !authLoading && isAuthenticated && !isHiddenRoute

  useEffect(() => {
    if (isOpen) {
      inputRef.current?.focus()
    }
  }, [isOpen])

  useEffect(() => {
    if (!isOpen) return
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        setIsOpen(false)
        fabRef.current?.focus()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [isOpen])

  useEffect(() => {
    listEndRef.current?.scrollIntoView?.({ behavior: 'smooth' })
  }, [messages, loading])

  if (!shouldRender) {
    return null
  }

  const handleClose = () => {
    setIsOpen(false)
    fabRef.current?.focus()
  }

  const handleAsk = async (e) => {
    e.preventDefault()
    const trimmed = question.trim()
    if (!trimmed || loading) return

    setError('')
    setMessages((prev) => [...prev, { role: 'user', text: trimmed }])
    setQuestion('')
    setLoading(true)

    try {
      const data = await askAIAssistant(trimmed)
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: data.answer,
          sources: data.sources || [],
          sufficient_context: data.sufficient_context,
          used_fallback: data.used_fallback,
        },
      ])
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to reach AI Assistance.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      {isOpen && (
        <section
          role="dialog"
          aria-modal="false"
          aria-label="AI Assistance"
          className="fixed inset-x-3 bottom-20 top-16 sm:inset-auto sm:bottom-22 sm:right-6 z-50 flex flex-col sm:w-[400px] sm:h-[520px] max-h-[calc(100vh-6.5rem)] rounded-2xl bg-slate-800 border border-slate-700 shadow-2xl overflow-hidden"
        >
          <header className="flex items-center justify-between gap-3 px-4 py-3 bg-slate-900 border-b border-slate-700 shrink-0">
            <div className="flex items-center gap-2.5 min-w-0">
              <span className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-sky-600/20 border border-sky-500/40 text-sky-400 shrink-0">
                <SparklesIcon className="w-4 h-4" />
              </span>
              <div className="min-w-0">
                <h2 className="text-sm font-semibold text-white truncate">AI Assistance</h2>
                <p className="text-[11px] text-slate-400 truncate">
                  Grounded in SeaGuide knowledge
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={handleClose}
              aria-label="Close AI Assistance"
              className="rounded-lg p-1.5 text-slate-400 hover:text-white hover:bg-slate-800 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-500"
            >
              <CloseIcon className="w-4 h-4" />
            </button>
          </header>

          <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-slate-900/40">
            <div className="rounded-xl bg-slate-900 border border-slate-700/80 px-3.5 py-2.5 text-xs text-slate-300 leading-relaxed">
              Welcome to <span className="font-semibold text-white">AI Assistance</span>. Ask questions about the demo company&apos;s services, departments, employee responsibilities, onboarding, and workplace guidelines.
            </div>

            {messages.map((msg, idx) => (
              <div
                key={idx}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[88%] rounded-xl px-3.5 py-2.5 text-xs sm:text-sm space-y-2 ${
                    msg.role === 'user'
                      ? 'bg-sky-600 text-white'
                      : 'bg-slate-900 border border-slate-700 text-slate-100'
                  }`}
                >
                  {msg.role === 'user' ? (
                    <p className="whitespace-pre-wrap">{msg.text}</p>
                  ) : (
                    <>
                      <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                        <span
                          className={`rounded-full px-2 py-0.5 font-medium ${
                            msg.sufficient_context
                              ? 'bg-emerald-900/60 text-emerald-300 border border-emerald-700'
                              : 'bg-amber-900/60 text-amber-300 border border-amber-700'
                          }`}
                        >
                          {msg.sufficient_context ? 'Grounded Context' : 'Insufficient Context'}
                        </span>
                        {msg.used_fallback && (
                          <span className="rounded-full bg-slate-800 border border-slate-700 px-2 py-0.5 text-slate-300">
                            Fallback Mode
                          </span>
                        )}
                      </div>

                      <MarkdownMessage content={msg.text} />

                      <SourcesList
                        sources={msg.sources || []}
                        idPrefix={`float-${idx}`}
                        onNavigate={() => setIsOpen(false)}
                      />
                    </>
                  )}
                </div>
              </div>
            ))}

            {loading && (
              <div className="flex justify-start">
                <div className="rounded-xl bg-slate-900 border border-slate-700 px-3.5 py-2 text-xs text-slate-300">
                  Searching knowledge base &amp; generating response...
                </div>
              </div>
            )}

            {error && (
              <div
                role="alert"
                className="rounded-lg bg-red-900/50 border border-red-700 px-3 py-2 text-xs text-red-200"
              >
                {error}
              </div>
            )}

            <div ref={listEndRef} />
          </div>

          <form
            onSubmit={handleAsk}
            className="flex items-center gap-2 p-3 bg-slate-900 border-t border-slate-700 shrink-0"
          >
            <input
              ref={inputRef}
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask me anything..."
              aria-label="Ask AI Assistance"
              className="flex-1 min-w-0 rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-xs sm:text-sm text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-sky-500"
            />
            <button
              type="submit"
              disabled={loading || !question.trim()}
              className="rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-3.5 py-2 text-xs sm:text-sm font-semibold text-white transition shrink-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-500"
            >
              Send
            </button>
          </form>
        </section>
      )}

      <div className="fixed bottom-4 right-4 sm:bottom-6 sm:right-6 z-40 group">
        <span
          role="tooltip"
          className="pointer-events-none absolute bottom-full right-0 mb-2 hidden group-hover:block group-focus-within:block whitespace-nowrap rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1 text-xs font-medium text-slate-100 shadow-lg"
        >
          Ask AI Assistance
        </span>
        <button
          ref={fabRef}
          type="button"
          onClick={() => setIsOpen((prev) => !prev)}
          title="Ask AI Assistance"
          aria-label="Ask AI Assistance"
          aria-expanded={isOpen}
          className="flex h-13 w-13 sm:h-14 sm:w-14 items-center justify-center rounded-full bg-sky-600 hover:bg-sky-500 text-white shadow-lg shadow-slate-950/60 border border-sky-400/30 transition-transform duration-200 hover:scale-105 active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400 focus-visible:ring-offset-2 focus-visible:ring-offset-slate-900"
        >
          {isOpen ? <CloseIcon className="w-6 h-6" /> : <SparklesIcon className="w-6 h-6" />}
        </button>
      </div>
    </>
  )
}

export default FloatingAIAssistant
