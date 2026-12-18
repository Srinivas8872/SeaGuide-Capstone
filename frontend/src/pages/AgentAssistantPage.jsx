import { useCallback, useEffect, useRef, useState } from 'react'
import {
  CloseIcon,
  MenuIcon,
  PlusIcon,
  SendIcon,
  SparklesIcon,
  TrashIcon,
} from '../components/Icons'
import MarkdownMessage from '../components/MarkdownMessage'
import Navbar from '../components/Navbar'
import {
  createAgentConversation,
  deleteAgentConversation,
  fetchAgentConversationDetail,
  fetchAgentConversations,
  fetchAgentHealth,
  sendAgentMessage,
} from '../services/agentService'
import { formatISTDateTime } from '../utils/timeFormat'

const SUGGESTION_PROMPTS = [
  'Show my learning progress.',
  'What modules are pending?',
  'Show my attendance summary.',
  'What activities did I complete today?',
  'Show my timesheet status.',
  'Help me understand my pending tasks.',
]

function createLocalSessionId() {
  return `session-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`
}

function getContextualLoadingText(query) {
  const lowered = String(query || '').toLowerCase()
  if (lowered.includes('learning') || lowered.includes('module') || lowered.includes('quiz')) {
    return 'Checking learning progress...'
  }
  if (lowered.includes('attendance') || lowered.includes('work session') || lowered.includes('break')) {
    return 'Retrieving attendance information...'
  }
  if (lowered.includes('timesheet') || lowered.includes('activit')) {
    return 'Preparing timesheet details...'
  }
  return 'Processing your request...'
}

function AgentAssistantPage() {
  const [conversationId, setConversationId] = useState(null)
  const [sessionId, setSessionId] = useState(createLocalSessionId)
  const [conversations, setConversations] = useState([])
  const [historyLoading, setHistoryLoading] = useState(true)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false)

  const [healthStatus, setHealthStatus] = useState('checking')
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [activeQuery, setActiveQuery] = useState('')
  const [pendingConfirmMsg, setPendingConfirmMsg] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [statusNotice, setStatusNotice] = useState('')

  const [deleteTarget, setDeleteTarget] = useState(null)
  const [deleting, setDeleting] = useState(false)

  const [jsonViewByIdx, setJsonViewByIdx] = useState({})
  const [copiedIdx, setCopiedIdx] = useState(null)
  const [copyErrorIdx, setCopyErrorIdx] = useState(null)

  const inputRef = useRef(null)
  const listEndRef = useRef(null)

  const loadConversations = useCallback(async () => {
    try {
      const data = await fetchAgentConversations(50, 0)
      setConversations(Array.isArray(data?.items) ? data.items : [])
    } catch {
      setConversations([])
    } finally {
      setHistoryLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    fetchAgentHealth()
      .then((data) => {
        if (!active) return
        setHealthStatus(data?.status === 'ok' ? 'connected' : 'unavailable')
      })
      .catch(() => {
        if (active) setHealthStatus('unavailable')
      })
    fetchAgentConversations(50, 0)
      .then((data) => {
        if (!active) return
        setConversations(Array.isArray(data?.items) ? data.items : [])
      })
      .catch(() => {
        if (active) setConversations([])
      })
      .finally(() => {
        if (active) setHistoryLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    listEndRef.current?.scrollIntoView?.({ behavior: 'smooth' })
  }, [messages, loading, pendingConfirmMsg])

  const resetToFreshState = useCallback(() => {
    setConversationId(null)
    setSessionId(createLocalSessionId())
    setMessages([])
    setInput('')
    setPendingConfirmMsg('')
    setJsonViewByIdx({})
    setCopiedIdx(null)
    setCopyErrorIdx(null)
  }, [])

  const handleNewChat = async () => {
    if (loading) return
    setError('')
    setStatusNotice('')
    setMobileDrawerOpen(false)
    try {
      const created = await createAgentConversation()
      setConversationId(created.id)
      setSessionId(created.session_id)
      setMessages([])
      setInput('')
      setPendingConfirmMsg('')
      setJsonViewByIdx({})
      setCopiedIdx(null)
      setCopyErrorIdx(null)
      setConversations((prev) => [created, ...prev.filter((c) => c.id !== created.id)])
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to start a new conversation.')
    } finally {
      inputRef.current?.focus()
    }
  }

  const handleSelectConversation = async (conv) => {
    if (loading) return
    setError('')
    setStatusNotice('')
    setMobileDrawerOpen(false)
    try {
      const detail = await fetchAgentConversationDetail(conv.id)
      setConversationId(detail.id)
      setSessionId(detail.session_id)
      setMessages(
        (detail.messages || []).map((m) => ({
          role: m.role,
          content: m.content,
          selectedTool: m.tool_name || null,
          toolResult: m.tool_result || null,
          confirmationRequired: Boolean(m.confirmation_required),
          usedFallback: Boolean(m.used_fallback),
        }))
      )
      setPendingConfirmMsg('')
      setJsonViewByIdx({})
      setCopiedIdx(null)
      setCopyErrorIdx(null)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to load conversation history.')
    }
  }

  const submitMessage = async (text, confirmed = false) => {
    const trimmed = String(text || '').trim()
    if (!trimmed || loading) return

    setError('')
    setStatusNotice('')
    setActiveQuery(trimmed)
    setLoading(true)

    let activeConvId = conversationId
    let activeSessId = sessionId

    try {
      if (activeConvId == null) {
        const created = await createAgentConversation()
        activeConvId = created.id
        activeSessId = created.session_id
        setConversationId(created.id)
        setSessionId(created.session_id)
      }

      setMessages((prev) => [...prev, { role: 'user', content: trimmed }])

      const res = await sendAgentMessage({
        message: trimmed,
        sessionId: activeSessId,
        conversationId: activeConvId,
        confirmed,
      })

      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.response,
          selectedTool: res.selected_tool,
          toolResult: res.tool_result || null,
          confirmationRequired: res.confirmation_required,
          usedFallback: res.used_fallback,
        },
      ])

      if (res.confirmation_required) {
        setPendingConfirmMsg(trimmed)
      } else {
        setPendingConfirmMsg('')
      }

      await loadConversations()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to communicate with SeaGuide Agent.')
    } finally {
      setLoading(false)
      setActiveQuery('')
    }
  }

  const handleSend = async (e) => {
    e?.preventDefault()
    if (!input.trim() || loading) return
    const text = input.trim()
    setInput('')
    await submitMessage(text, false)
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleConfirm = async () => {
    if (!pendingConfirmMsg || loading) return
    await submitMessage(pendingConfirmMsg, true)
  }

  const handleCancelConfirm = () => {
    setPendingConfirmMsg('')
  }

  const handleRequestDelete = (e, conv) => {
    e.stopPropagation()
    setError('')
    setStatusNotice('')
    setDeleteTarget(conv)
  }

  const handleConfirmDelete = async () => {
    if (!deleteTarget || deleting) return
    setDeleting(true)
    setError('')
    try {
      await deleteAgentConversation(deleteTarget.id)
      setConversations((prev) => prev.filter((c) => c.id !== deleteTarget.id))
      if (conversationId === deleteTarget.id) {
        resetToFreshState()
        setMobileDrawerOpen(false)
      }
      setDeleteTarget(null)
      setStatusNotice('Conversation deleted.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to delete conversation.')
      setDeleteTarget(null)
    } finally {
      setDeleting(false)
    }
  }

  const toggleJsonView = (idx) => {
    setJsonViewByIdx((prev) => ({ ...prev, [idx]: !prev[idx] }))
  }

  const handleCopyJson = async (idx, toolResult) => {
    setCopyErrorIdx(null)
    try {
      const formatted = JSON.stringify(toolResult, null, 2)
      if (!navigator?.clipboard?.writeText) {
        throw new Error('Clipboard API unavailable')
      }
      await navigator.clipboard.writeText(formatted)
      setCopiedIdx(idx)
      setTimeout(() => {
        setCopiedIdx((current) => (current === idx ? null : current))
      }, 2000)
    } catch {
      setCopyErrorIdx(idx)
    }
  }

  const healthLabel =
    healthStatus === 'connected'
      ? 'Connected'
      : healthStatus === 'unavailable'
        ? 'Unavailable'
        : 'Checking...'

  const healthDotClass =
    healthStatus === 'connected'
      ? 'bg-emerald-400'
      : healthStatus === 'unavailable'
        ? 'bg-red-400'
        : 'bg-amber-400'

  const renderSidebarContent = () => (
    <div className="flex flex-col h-full">
      <div className="p-4 border-b border-slate-700 space-y-3">
        <div className="flex items-center justify-between gap-2">
          <span className="text-sm font-bold text-white truncate">SeaGuide AI Agent</span>
          {mobileDrawerOpen && (
            <button
              type="button"
              onClick={() => setMobileDrawerOpen(false)}
              aria-label="Close history"
              className="lg:hidden rounded-lg p-1 text-slate-400 hover:text-white hover:bg-slate-800"
            >
              <CloseIcon className="w-4 h-4" />
            </button>
          )}
        </div>
        <button
          type="button"
          onClick={handleNewChat}
          disabled={loading}
          className="w-full inline-flex items-center justify-center gap-1.5 rounded-xl bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-3 py-2 text-xs font-semibold text-white transition"
        >
          <PlusIcon className="w-3.5 h-3.5" />
          <span>New Chat</span>
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        <p className="px-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Previous Conversations
        </p>

        {historyLoading ? (
          <p className="px-2 py-3 text-xs text-slate-400">Loading history...</p>
        ) : conversations.length === 0 ? (
          <p className="px-2 py-3 text-xs text-slate-400 italic">
            No previous conversations yet.
          </p>
        ) : (
          <div className="space-y-1.5">
            {conversations.map((conv) => {
              const isActive = conv.id === conversationId
              return (
                <div
                  key={conv.id}
                  className={`group flex items-start justify-between gap-1.5 rounded-xl border p-2.5 transition ${isActive
                    ? 'bg-sky-600/20 border-sky-500/60 text-white'
                    : 'bg-slate-900/60 hover:bg-slate-900 border-slate-700/70 text-slate-200'
                    }`}
                >
                  <button
                    type="button"
                    onClick={() => handleSelectConversation(conv)}
                    className="flex-1 min-w-0 text-left space-y-0.5 focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-sky-500 rounded"
                  >
                    <p className="text-xs font-semibold truncate">{conv.title}</p>
                    <p className="text-[10px] text-slate-400 truncate">
                      {formatISTDateTime(conv.updated_at)}
                    </p>
                  </button>
                  <button
                    type="button"
                    onClick={(e) => handleRequestDelete(e, conv)}
                    aria-label={`Delete conversation ${conv.title}`}
                    title="Delete conversation"
                    className="shrink-0 rounded-lg p-1.5 text-slate-400 hover:text-red-300 hover:bg-red-950/50 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-400"
                  >
                    <TrashIcon className="w-3.5 h-3.5" />
                  </button>
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )

  return (
    <div className="min-h-screen flex flex-col bg-slate-900 text-slate-100 overflow-x-hidden">
      <Navbar />
      <main className="flex-1 w-full max-w-6xl mx-auto px-3 sm:px-6 py-4 sm:py-6 flex gap-4">
        {sidebarOpen && (
          <aside
            aria-label="Conversation history"
            className="hidden lg:flex w-72 shrink-0 flex-col rounded-2xl bg-slate-800 border border-slate-700 shadow-xl overflow-hidden max-h-[calc(100vh-7.5rem)]"
          >
            {renderSidebarContent()}
          </aside>
        )}

        {mobileDrawerOpen && (
          <div className="fixed inset-0 z-50 lg:hidden flex">
            <div
              className="fixed inset-0 bg-slate-950/70"
              onClick={() => setMobileDrawerOpen(false)}
              aria-hidden="true"
            />
            <aside
              aria-label="Mobile conversation history"
              className="relative z-10 w-72 max-w-[85vw] bg-slate-800 border-r border-slate-700 h-full shadow-2xl"
            >
              {renderSidebarContent()}
            </aside>
          </div>
        )}

        <section className="flex-1 min-w-0 flex flex-col rounded-2xl bg-slate-800 border border-slate-700 shadow-xl overflow-hidden min-h-[calc(100vh-7.5rem)] sm:min-h-[620px]">
          <header className="px-4 sm:px-6 py-3.5 border-b border-slate-700 bg-slate-900/70 flex flex-wrap items-center justify-between gap-3 shrink-0">
            <div className="flex items-center gap-2.5 min-w-0">
              <button
                type="button"
                onClick={() => setMobileDrawerOpen(true)}
                aria-label="Open conversation history"
                className="lg:hidden rounded-lg p-2 bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200"
              >
                <MenuIcon className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => setSidebarOpen((prev) => !prev)}
                aria-label={sidebarOpen ? 'Collapse history sidebar' : 'Expand history sidebar'}
                className="hidden lg:inline-flex rounded-lg p-2 bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200"
              >
                <MenuIcon className="w-4 h-4" />
              </button>
              <span className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-sky-600/20 border border-sky-500/40 text-sky-400 shrink-0">
                <SparklesIcon className="w-5 h-5" />
              </span>
              <div className="min-w-0">
                <h1 className="text-base sm:text-lg font-bold text-white truncate">
                  SeaGuide AI Agent
                </h1>
                <p className="text-xs text-slate-400 truncate">
                  Your intelligent work assistant.
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2 shrink-0">
              <span
                aria-label={`Agent backend status: ${healthLabel}`}
                className="inline-flex items-center gap-1.5 rounded-full bg-slate-800 border border-slate-700 px-2.5 py-1 text-[11px] font-medium text-slate-300"
              >
                <span className={`h-2 w-2 rounded-full ${healthDotClass}`} />
                <span>{healthLabel}</span>
              </span>
              <button
                type="button"
                onClick={handleNewChat}
                disabled={loading}
                className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 disabled:opacity-50 border border-slate-600 px-3 py-1.5 text-xs font-semibold text-white transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-500"
              >
                <PlusIcon className="w-3.5 h-3.5" />
                <span>New Chat</span>
              </button>
            </div>
          </header>

          {statusNotice && (
            <div className="mx-4 sm:mx-6 mt-3 rounded-lg bg-emerald-900/40 border border-emerald-700 px-3.5 py-2 text-xs text-emerald-200">
              {statusNotice}
            </div>
          )}

          <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-5 space-y-4">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center py-6 sm:py-10 space-y-6">
                <div className="max-w-lg space-y-2">
                  <h2 className="text-xl sm:text-2xl font-bold text-white">
                    How can I help you today?
                  </h2>
                  <p className="text-xs sm:text-sm text-slate-400 leading-relaxed">
                    Your work assistant for learning progress, attendance, daily activities, and timesheet management.
                  </p>
                </div>

                <div className="w-full max-w-2xl grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5 text-left">
                  {SUGGESTION_PROMPTS.map((promptText) => (
                    <button
                      key={promptText}
                      type="button"
                      disabled={loading}
                      onClick={() => submitMessage(promptText, false)}
                      className="rounded-xl bg-slate-900/70 hover:bg-slate-900 border border-slate-700 hover:border-sky-500/60 px-3.5 py-3 text-xs sm:text-sm text-slate-200 transition text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-500"
                    >
                      {promptText}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg, idx) => {
                const hasStructuredJson =
                  msg.role === 'assistant' &&
                  msg.toolResult &&
                  typeof msg.toolResult === 'object' &&
                  Object.keys(msg.toolResult).length > 0
                const isJsonView = Boolean(hasStructuredJson && jsonViewByIdx[idx])

                return (
                  <div
                    key={idx}
                    className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                  >
                    <div
                      className={`max-w-[92%] sm:max-w-[82%] rounded-2xl px-4 py-3 text-sm space-y-2 break-words ${msg.role === 'user'
                        ? 'bg-sky-600/20 border border-sky-500/40 text-slate-100'
                        : 'bg-slate-900/90 border border-slate-700 text-slate-100'
                        }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                        <span className="font-semibold text-slate-300">
                          {msg.role === 'user' ? 'You' : 'SeaGuide Agent'}
                        </span>
                        <div className="flex flex-wrap items-center gap-1.5">
                          {msg.selectedTool && (
                            <span className="rounded-full bg-slate-800 border border-slate-700 px-2 py-0.5 text-[11px] text-sky-300">
                              Used: {msg.selectedTool}
                            </span>
                          )}
                          {hasStructuredJson && !isJsonView && (
                            <button
                              type="button"
                              onClick={() => toggleJsonView(idx)}
                              className="rounded-md bg-slate-800 hover:bg-slate-700 border border-slate-700 px-2 py-0.5 text-[11px] font-medium text-slate-300 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-500"
                            >
                              View JSON
                            </button>
                          )}
                        </div>
                      </div>

                      {msg.role === 'assistant' ? (
                        isJsonView ? (
                          <div className="space-y-2">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div className="flex items-center gap-2">
                                <button
                                  type="button"
                                  onClick={() => handleCopyJson(idx, msg.toolResult)}
                                  className="rounded bg-sky-700 hover:bg-sky-600 px-2.5 py-1 text-[11px] font-semibold text-white transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400"
                                >
                                  Copy JSON
                                </button>
                                <button
                                  type="button"
                                  onClick={() => toggleJsonView(idx)}
                                  className="rounded bg-slate-800 hover:bg-slate-700 border border-slate-700 px-2.5 py-1 text-[11px] font-medium text-slate-200 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-500"
                                >
                                  Text View
                                </button>
                              </div>
                              {copiedIdx === idx && (
                                <span className="text-[11px] font-medium text-emerald-400">
                                  JSON copied!
                                </span>
                              )}
                              {copyErrorIdx === idx && (
                                <span className="text-[11px] font-medium text-amber-400">
                                  Clipboard unavailable; please copy manually.
                                </span>
                              )}
                            </div>
                            <pre className="max-h-80 overflow-auto rounded-lg border border-slate-700 bg-slate-950 p-3 text-xs text-emerald-300">
                              <code>{JSON.stringify(msg.toolResult, null, 2)}</code>
                            </pre>
                          </div>
                        ) : (
                          <MarkdownMessage content={msg.content} />
                        )
                      ) : (
                        <div className="whitespace-pre-wrap text-slate-100 leading-relaxed">
                          {msg.content}
                        </div>
                      )}
                    </div>
                  </div>
                )
              })
            )}

            {loading && (
              <div className="flex justify-start">
                <div className="rounded-2xl bg-slate-900/90 border border-slate-700 px-4 py-2.5 text-xs text-slate-300">
                  {getContextualLoadingText(activeQuery)}
                </div>
              </div>
            )}

            <div ref={listEndRef} />
          </div>

          {error && (
            <div
              role="alert"
              className="mx-4 sm:mx-6 mb-3 rounded-lg bg-red-900/50 border border-red-700 px-4 py-2.5 text-xs text-red-200"
            >
              {error}
            </div>
          )}

          {pendingConfirmMsg && (
            <div className="mx-4 sm:mx-6 mb-3 rounded-xl bg-amber-950/60 border border-amber-700 px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs text-amber-200">
              <span>This action requires your explicit confirmation before execution.</span>
              <div className="flex items-center gap-2 shrink-0">
                <button
                  type="button"
                  disabled={loading}
                  onClick={handleCancelConfirm}
                  className="rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-600 px-3 py-1.5 font-medium text-slate-200 transition"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  disabled={loading}
                  onClick={handleConfirm}
                  className="rounded-lg bg-amber-600 hover:bg-amber-500 px-3 py-1.5 font-semibold text-white transition"
                >
                  Confirm &amp; Execute
                </button>
              </div>
            </div>
          )}

          <form
            onSubmit={handleSend}
            className="p-3 sm:p-4 pb-[max(0.75rem,env(safe-area-inset-bottom))] border-t border-slate-700 bg-slate-900/80 flex items-end gap-2.5 shrink-0"
          >
            <textarea
              ref={inputRef}
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask SeaGuide Agent..."
              aria-label="Message SeaGuide Agent"
              disabled={loading}
              className="flex-1 min-w-0 resize-none rounded-xl bg-slate-900 border border-slate-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-400 max-h-32 overflow-y-auto focus:outline-none focus:ring-2 focus:ring-sky-500"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              aria-label="Send"
              className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-4 py-2.5 text-sm font-semibold text-white transition shrink-0 min-h-[42px] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400"
            >
              <SendIcon className="w-4 h-4" />
              <span className="hidden sm:inline">Send</span>
            </button>
          </form>
        </section>
      </main>

      {deleteTarget && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-conv-title"
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/75"
        >
          <div className="w-full max-w-md rounded-2xl bg-slate-800 border border-slate-700 p-6 shadow-2xl space-y-4">
            <h2 id="delete-conv-title" className="text-lg font-bold text-white">
              Delete conversation?
            </h2>
            <p className="text-sm text-slate-300 leading-relaxed">
              Are you sure you want to permanently delete this conversation? This action cannot be undone.
            </p>
            <div className="flex flex-wrap justify-end gap-2.5 pt-2">
              <button
                type="button"
                disabled={deleting}
                onClick={() => setDeleteTarget(null)}
                className="rounded-xl bg-slate-700 hover:bg-slate-600 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white transition"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={deleting}
                onClick={handleConfirmDelete}
                className="rounded-xl bg-red-600 hover:bg-red-500 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white transition"
              >
                {deleting ? 'Deleting...' : 'Delete Conversation'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default AgentAssistantPage
