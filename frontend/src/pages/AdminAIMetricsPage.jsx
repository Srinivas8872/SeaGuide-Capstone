import { useEffect, useState } from 'react'
import { fetchAIMetrics } from '../services/aiService'

function fmtNum(val, suffix = '') {
  if (val === null || val === undefined || Number.isNaN(val)) return 'N/A'
  return `${Number(val).toLocaleString()}${suffix}`
}

function fmtPct(val) {
  if (val === null || val === undefined || Number.isNaN(val)) return 'N/A'
  const num = Number(val)
  const pct = num <= 1 ? num * 100 : num
  return `${pct.toFixed(1)}%`
}

function fmtMs(val) {
  if (val === null || val === undefined || Number.isNaN(val)) return 'N/A'
  return `${Number(val).toFixed(1)} ms`
}

function fmtCurrency(val) {
  if (val === null || val === undefined || Number.isNaN(val)) return 'N/A'
  return `$${Number(val).toFixed(4)}`
}

function MetricRow({ label, value, badge = null }) {
  return (
    <div className="flex items-center justify-between gap-3 py-2 border-b border-slate-700/60 last:border-b-0">
      <div className="flex items-center gap-2 min-w-0">
        <span className="text-xs text-slate-300 truncate">{label}</span>
        {badge && (
          <span className="shrink-0 rounded bg-slate-700 px-1.5 py-0.5 text-[10px] font-medium text-slate-300">
            {badge}
          </span>
        )}
      </div>
      <span className="text-sm font-semibold text-white shrink-0">{value}</span>
    </div>
  )
}

function BarRow({ label, value, maxValue, displayValue, barClass = 'bg-sky-500' }) {
  const numeric = typeof value === 'number' && !Number.isNaN(value) ? Math.max(0, value) : 0
  const pct = maxValue > 0 ? Math.min(100, (numeric / maxValue) * 100) : 0

  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-xs">
        <span className="text-slate-300 truncate pr-2">{label}</span>
        <span className="font-medium text-slate-200 shrink-0">{displayValue}</span>
      </div>
      <div className="h-2 w-full rounded-full bg-slate-900 overflow-hidden">
        <div
          className={`h-full rounded-full ${barClass}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  )
}

export default function AdminAIMetricsPage() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [appliedFilters, setAppliedFilters] = useState({ startDate: '', endDate: '' })
  const [refreshTick, setRefreshTick] = useState(0)

  useEffect(() => {
    let active = true
    fetchAIMetrics(appliedFilters)
      .then((res) => {
        if (!active) return
        setData(res)
        setError('')
      })
      .catch((err) => {
        if (!active) return
        setError(err?.response?.data?.detail || 'Failed to load AI/ML metrics.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [appliedFilters, refreshTick])

  const handleApplyFilter = (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    setAppliedFilters({ startDate, endDate })
  }

  const handleClearFilter = () => {
    setStartDate('')
    setEndDate('')
    setLoading(true)
    setError('')
    setAppliedFilters({ startDate: '', endDate: '' })
  }

  const handleRefresh = () => {
    setLoading(true)
    setError('')
    setRefreshTick((t) => t + 1)
  }

  const runtime = data?.runtime
  const historical = data?.historical

  const reqs = runtime?.requests || {}
  const tokensActual = runtime?.tokens?.actual || {}
  const tokensEstimated = runtime?.tokens?.estimated || {}
  const totalTokens =
    (tokensActual.total_tokens || 0) + (tokensEstimated.total_tokens || 0)
  const totalInputTokens =
    (tokensActual.input_tokens || 0) + (tokensEstimated.input_tokens || 0)
  const totalOutputTokens =
    (tokensActual.output_tokens || 0) + (tokensEstimated.output_tokens || 0)
  const hasAnyTokens =
    (tokensActual.calls || 0) + (tokensEstimated.calls || 0) > 0

  const pricing = runtime?.pricing || {}
  const estimatedCostDisplay =
    pricing.pricing_verified && pricing.estimated_cost_usd != null
      ? fmtCurrency(pricing.estimated_cost_usd)
      : 'N/A'

  const latencies = runtime?.latencies_ms || {}
  const groqLatency = latencies.groq_api || {}
  const embeddingLatency = latencies.embedding_generation || {}
  const chromaLatency = latencies.chromadb_retrieval || {}
  const ragTotalLatency = latencies.rag_total_request || {}
  const agentLatency = latencies.agent_execution || {}
  const mcpToolLatency = latencies.mcp_tool_overall || {}

  const mcpCalls = reqs.mcp_tool_calls || 0
  const mcpSucceeded = reqs.mcp_tool_succeeded || 0
  const mcpFailed = reqs.mcp_tool_failed || 0
  const liveToolSuccessRate = mcpCalls > 0 ? (mcpSucceeded / mcpCalls) * 100 : null
  const liveToolFailureRate = mcpCalls > 0 ? (mcpFailed / mcpCalls) * 100 : null

  const ragHist = historical?.rag || {}
  const agentHist = historical?.agent || {}
  const secHist = historical?.security || {}
  const historyRows = historical?.history || []

  const agentToolSuccessCard =
    liveToolSuccessRate !== null
      ? fmtPct(liveToolSuccessRate)
      : agentHist.tool_execution_success_rate != null
        ? fmtPct(agentHist.tool_execution_success_rate)
        : 'N/A'

  const latencyBars = [
    { label: 'Embedding Generation (avg)', val: embeddingLatency.avg_ms },
    { label: 'ChromaDB Retrieval (avg)', val: chromaLatency.avg_ms },
    { label: 'Groq LLM API (avg)', val: groqLatency.avg_ms },
    { label: 'RAG Total Request (avg)', val: ragTotalLatency.avg_ms },
    { label: 'Agent Execution (avg)', val: agentLatency.avg_ms },
    { label: 'MCP Tool Execution (avg)', val: mcpToolLatency.avg_ms },
  ]
  const maxLatency = Math.max(
    1,
    ...latencyBars.map((b) => (typeof b.val === 'number' ? b.val : 0))
  )

  const maxTokens = Math.max(1, totalInputTokens, totalOutputTokens, totalTokens)

  const evalScoreBars = [
    { label: 'RAG Hit Rate', val: ragHist.hit_rate },
    { label: 'RAG Answer Groundedness', val: ragHist.groundedness },
    { label: 'RAG Citation Accuracy', val: ragHist.citation_accuracy },
    { label: 'Agent Tool Selection', val: agentHist.tool_selection_accuracy },
    { label: 'Agent Tool Success', val: agentHist.tool_execution_success_rate },
    { label: 'Security Overall Pass Rate', val: secHist.overall_security_pass_rate },
  ]

  const summaryCards = [
    {
      label: 'Total LLM Requests',
      value: fmtNum(reqs.llm_calls_total),
      sub: reqs.llm_calls_total > 0
        ? `${fmtNum(reqs.llm_calls_succeeded)} ok · ${fmtNum(reqs.llm_calls_failed)} failed`
        : 'Live runtime counter',
    },
    {
      label: 'Average LLM Response Time',
      value: fmtMs(groqLatency.avg_ms),
      sub: groqLatency.p95_ms != null ? `P95: ${fmtMs(groqLatency.p95_ms)}` : 'Live Groq latency',
    },
    {
      label: 'Total Token Usage',
      value: hasAnyTokens ? fmtNum(totalTokens) : 'N/A',
      sub: hasAnyTokens
        ? `In: ${fmtNum(totalInputTokens)} · Out: ${fmtNum(totalOutputTokens)}`
        : 'No token usage recorded yet',
    },
    {
      label: 'Estimated AI API Cost',
      value: estimatedCostDisplay,
      sub: pricing.pricing_verified ? 'Verified pricing' : 'Pricing unavailable / unverified',
    },
    {
      label: 'RAG Evaluation Score',
      value: fmtPct(ragHist.hit_rate),
      sub: ragHist.date ? `Historical (${ragHist.date})` : 'No evaluation report',
    },
    {
      label: 'Agent Tool Success Rate',
      value: agentToolSuccessCard,
      sub:
        liveToolSuccessRate !== null
          ? `Live (${mcpSucceeded}/${mcpCalls} calls)`
          : agentHist.date
            ? `Historical (${agentHist.date})`
            : 'No tool calls recorded',
    },
    {
      label: 'MCP Tool Executions',
      value: fmtNum(mcpCalls),
      sub: `Persisted: ${fmtNum(runtime?.persistence?.persisted_tool_executions)}`,
    },
    {
      label: 'Security Test Pass Rate',
      value: fmtPct(secHist.overall_security_pass_rate),
      sub: secHist.date ? `Historical (${secHist.date})` : 'No security report',
    },
  ]

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <div className="max-w-7xl mx-auto px-4 py-8 space-y-6">
        {/* Header & Controls */}
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white">AI/ML Metrics Dashboard</h1>
            <p className="text-sm text-slate-400 mt-1">
              Live runtime telemetry ({runtime?.provider || 'groq'} · {runtime?.model || 'N/A'}) &amp; historical evaluation results.
              Unavailable metrics are shown as N/A.
            </p>
          </div>

          <form
            onSubmit={handleApplyFilter}
            className="flex flex-wrap items-end gap-2 bg-slate-800/80 border border-slate-700 rounded-xl p-3"
          >
            <div>
              <label htmlFor="metrics-start-date" className="block text-[11px] text-slate-400 mb-1">
                Start Date
              </label>
              <input
                id="metrics-start-date"
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="rounded-lg bg-slate-900 border border-slate-700 px-2.5 py-1.5 text-xs text-slate-100 focus:outline-none focus:border-sky-500"
              />
            </div>
            <div>
              <label htmlFor="metrics-end-date" className="block text-[11px] text-slate-400 mb-1">
                End Date
              </label>
              <input
                id="metrics-end-date"
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="rounded-lg bg-slate-900 border border-slate-700 px-2.5 py-1.5 text-xs text-slate-100 focus:outline-none focus:border-sky-500"
              />
            </div>
            <button
              type="submit"
              className="rounded-lg bg-sky-600 hover:bg-sky-500 px-3 py-1.5 text-xs font-semibold text-white transition"
            >
              Apply
            </button>
            <button
              type="button"
              onClick={handleClearFilter}
              className="rounded-lg bg-slate-700 hover:bg-slate-600 px-3 py-1.5 text-xs font-medium text-slate-200 transition"
            >
              Clear
            </button>
            <button
              type="button"
              onClick={handleRefresh}
              className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-3 py-1.5 text-xs font-semibold text-white transition"
            >
              Refresh
            </button>
          </form>
        </div>

        {/* Loading State */}
        {loading && !data && (
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-8 text-center text-sm text-slate-400">
            Loading AI/ML metrics...
          </div>
        )}

        {/* Error State */}
        {error && (
          <div
            role="alert"
            className="bg-rose-950/60 border border-rose-700/70 rounded-xl p-4 text-sm text-rose-200 flex items-center justify-between gap-4"
          >
            <span>{error}</span>
            <button
              type="button"
              onClick={handleRefresh}
              className="rounded-lg bg-rose-700 hover:bg-rose-600 px-3 py-1 text-xs font-semibold text-white shrink-0"
            >
              Retry
            </button>
          </div>
        )}

        {data && (
          <>
            {/* Historical Empty Notice */}
            {!historical?.available && (
              <div className="bg-amber-950/40 border border-amber-700/60 rounded-xl p-4 text-xs text-amber-200">
                No historical evaluation report matched the current filter or dataset. Live runtime telemetry remains active below.
              </div>
            )}

            {/* 8 Summary Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {summaryCards.map((card) => (
                <div
                  key={card.label}
                  className="bg-slate-800 border border-slate-700 rounded-xl p-4"
                >
                  <p className="text-xs font-medium text-slate-400">{card.label}</p>
                  <p className="text-2xl font-bold text-white mt-1.5">{card.value}</p>
                  <p className="text-[11px] text-slate-400 mt-1">{card.sub}</p>
                </div>
              ))}
            </div>

            {/* 4 Compact Sections */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* A. RAG Metrics */}
              <section className="bg-slate-800 border border-slate-700 rounded-xl p-5">
                <div className="flex items-center justify-between mb-3">
                  <h2 className="text-base font-semibold text-white">A. RAG Metrics</h2>
                  <span className="text-[11px] text-slate-400">
                    KB: {fmtNum(runtime?.knowledge_base?.approved_documents_count)} docs ·{' '}
                    {fmtNum(runtime?.knowledge_base?.indexed_chunks_count)} chunks
                  </span>
                </div>
                <MetricRow label="Hit Rate" value={fmtPct(ragHist.hit_rate)} badge="Historical" />
                <MetricRow
                  label="Mean Reciprocal Rank (MRR)"
                  value={ragHist.mrr != null ? Number(ragHist.mrr).toFixed(3) : 'N/A'}
                  badge="Historical"
                />
                <MetricRow
                  label="Answer Groundedness"
                  value={fmtPct(ragHist.groundedness)}
                  badge="Historical"
                />
                <MetricRow
                  label="Citation Accuracy"
                  value={fmtPct(ragHist.citation_accuracy)}
                  badge="Historical"
                />
                <MetricRow
                  label="Retrieval Latency (ChromaDB avg)"
                  value={fmtMs(chromaLatency.avg_ms)}
                  badge="Live"
                />
                <MetricRow
                  label="Unsupported Question Refusal Rate"
                  value={fmtPct(ragHist.unsupported_refusal_rate)}
                  badge="Historical"
                />
              </section>

              {/* B. LLM Metrics */}
              <section className="bg-slate-800 border border-slate-700 rounded-xl p-5">
                <div className="flex items-center justify-between mb-3">
                  <h2 className="text-base font-semibold text-white">B. LLM Metrics</h2>
                  <span className="text-[11px] text-slate-400">Live Runtime</span>
                </div>
                <MetricRow label="Total Requests" value={fmtNum(reqs.llm_calls_total)} />
                <MetricRow
                  label="Successful / Failed / Fallback"
                  value={`${fmtNum(reqs.llm_calls_succeeded)} / ${fmtNum(reqs.llm_calls_failed)} / ${fmtNum(reqs.fallback_responses)}`}
                />
                <MetricRow
                  label="Average / P95 Response Time"
                  value={`${fmtMs(groqLatency.avg_ms)} / ${fmtMs(groqLatency.p95_ms)}`}
                />
                <MetricRow
                  label="Input Tokens (Actual / Est.)"
                  value={
                    hasAnyTokens
                      ? `${fmtNum(tokensActual.input_tokens)} / ${fmtNum(tokensEstimated.input_tokens)}`
                      : 'N/A'
                  }
                />
                <MetricRow
                  label="Output Tokens (Actual / Est.)"
                  value={
                    hasAnyTokens
                      ? `${fmtNum(tokensActual.output_tokens)} / ${fmtNum(tokensEstimated.output_tokens)}`
                      : 'N/A'
                  }
                />
                <MetricRow
                  label="Total Tokens"
                  value={hasAnyTokens ? fmtNum(totalTokens) : 'N/A'}
                />
                <MetricRow
                  label="Estimated API Cost"
                  value={estimatedCostDisplay}
                  badge={pricing.pricing_verified ? 'Verified' : 'Unavailable'}
                />
              </section>

              {/* C. AI Agent & MCP Metrics */}
              <section className="bg-slate-800 border border-slate-700 rounded-xl p-5">
                <div className="flex items-center justify-between mb-3">
                  <h2 className="text-base font-semibold text-white">C. AI Agent &amp; MCP Metrics</h2>
                  <span className="text-[11px] text-slate-400">Live &amp; Persisted</span>
                </div>
                <MetricRow
                  label="Total Agent Conversations"
                  value={fmtNum(runtime?.persistence?.total_agent_conversations)}
                />
                <MetricRow label="MCP Tool Executions (Live)" value={fmtNum(mcpCalls)} />
                <MetricRow
                  label="Tool Success / Failure Rate"
                  value={
                    mcpCalls > 0
                      ? `${fmtPct(liveToolSuccessRate)} / ${fmtPct(liveToolFailureRate)}`
                      : 'N/A'
                  }
                />
                <MetricRow
                  label="Average Tool Execution Time"
                  value={fmtMs(mcpToolLatency.avg_ms)}
                />
                <MetricRow
                  label="Permission-Denied Actions"
                  value={fmtNum(reqs.permission_denied_actions)}
                />
                <MetricRow
                  label="Confirmation-Required Actions"
                  value={fmtNum(reqs.confirmation_required_actions)}
                />
              </section>

              {/* D. Evaluation & Security */}
              <section className="bg-slate-800 border border-slate-700 rounded-xl p-5">
                <div className="flex items-center justify-between mb-3">
                  <h2 className="text-base font-semibold text-white">D. Evaluation &amp; Security</h2>
                  <span className="text-[11px] text-slate-400">
                    {historical?.evaluation_date ? `Report: ${historical.evaluation_date}` : 'Historical'}
                  </span>
                </div>
                <MetricRow
                  label="Backend / Frontend Test Results"
                  value={
                    secHist.backend_tests || secHist.frontend_tests
                      ? `${secHist.backend_tests || 'N/A'} · ${secHist.frontend_tests || 'N/A'}`
                      : 'N/A'
                  }
                />
                <MetricRow label="RAG Evaluation (Hit Rate)" value={fmtPct(ragHist.hit_rate)} />
                <MetricRow
                  label="Agent Evaluation (Tool Accuracy)"
                  value={fmtPct(agentHist.tool_selection_accuracy)}
                />
                <MetricRow
                  label="Prompt Injection Test Results"
                  value={fmtPct(secHist.prompt_injection_pass_rate)}
                />
                <MetricRow
                  label="RBAC &amp; Authorization Tests"
                  value={secHist.rbac_authorization || 'N/A'}
                />
                <MetricRow
                  label="Secret Redaction Tests"
                  value={secHist.secret_redaction || 'N/A'}
                />
                <MetricRow
                  label="Overall Security Pass Rate"
                  value={fmtPct(secHist.overall_security_pass_rate)}
                />
              </section>
            </div>

            {/* Simple Charts */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Latency Chart */}
              <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 space-y-3">
                <h3 className="text-sm font-semibold text-white">Latency Breakdown (Live)</h3>
                <div className="space-y-3">
                  {latencyBars.map((b) => (
                    <BarRow
                      key={b.label}
                      label={b.label}
                      value={b.val}
                      maxValue={maxLatency}
                      displayValue={fmtMs(b.val)}
                      barClass="bg-sky-500"
                    />
                  ))}
                </div>
              </div>

              {/* Token Usage Chart */}
              <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 space-y-3">
                <h3 className="text-sm font-semibold text-white">Token Usage (Live)</h3>
                <div className="space-y-3">
                  <BarRow
                    label="Input Tokens"
                    value={hasAnyTokens ? totalInputTokens : 0}
                    maxValue={maxTokens}
                    displayValue={hasAnyTokens ? fmtNum(totalInputTokens) : 'N/A'}
                    barClass="bg-indigo-500"
                  />
                  <BarRow
                    label="Output Tokens"
                    value={hasAnyTokens ? totalOutputTokens : 0}
                    maxValue={maxTokens}
                    displayValue={hasAnyTokens ? fmtNum(totalOutputTokens) : 'N/A'}
                    barClass="bg-emerald-500"
                  />
                  <BarRow
                    label="Total Tokens"
                    value={hasAnyTokens ? totalTokens : 0}
                    maxValue={maxTokens}
                    displayValue={hasAnyTokens ? fmtNum(totalTokens) : 'N/A'}
                    barClass="bg-amber-500"
                  />
                </div>
                <p className="text-[11px] text-slate-400 pt-2">
                  {pricing.note || 'Cost is shown only when verified pricing is configured.'}
                </p>
              </div>

              {/* Evaluation Scores Chart */}
              <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 space-y-3">
                <h3 className="text-sm font-semibold text-white">Evaluation Scores (Historical)</h3>
                <div className="space-y-3">
                  {evalScoreBars.map((b) => {
                    const num = typeof b.val === 'number' ? (b.val <= 1 ? b.val * 100 : b.val) : 0
                    return (
                      <BarRow
                        key={b.label}
                        label={b.label}
                        value={num}
                        maxValue={100}
                        displayValue={fmtPct(b.val)}
                        barClass="bg-teal-500"
                      />
                    )
                  })}
                </div>
              </div>
            </div>

            {/* Compact Evaluation History Table */}
            <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
              <h2 className="text-base font-semibold text-white mb-3">
                Historical Evaluation Summary
              </h2>
              {historyRows.length === 0 ? (
                <p className="text-xs text-slate-400">
                  No evaluation history rows available for the selected date range.
                </p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-700 text-slate-400">
                        <th className="py-2 pr-4 font-medium">Date</th>
                        <th className="py-2 pr-4 font-medium">Suite</th>
                        <th className="py-2 pr-4 font-medium">Cases</th>
                        <th className="py-2 pr-4 font-medium">Score</th>
                        <th className="py-2 font-medium">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {historyRows.map((row, idx) => (
                        <tr
                          key={`${row.suite}-${row.date}-${idx}`}
                          className="border-b border-slate-700/50 last:border-b-0"
                        >
                          <td className="py-2.5 pr-4 text-slate-300">{row.date || 'N/A'}</td>
                          <td className="py-2.5 pr-4 font-medium text-white">{row.suite}</td>
                          <td className="py-2.5 pr-4 text-slate-300">{fmtNum(row.cases)}</td>
                          <td className="py-2.5 pr-4 text-slate-200">{row.score || 'N/A'}</td>
                          <td className="py-2.5">
                            <span className="rounded bg-emerald-950/80 border border-emerald-700/60 px-2 py-0.5 text-[11px] font-medium text-emerald-300">
                              {row.status || 'N/A'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  )
}
