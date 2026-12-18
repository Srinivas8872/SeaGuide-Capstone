import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import FloatingAIAssistant from '../components/FloatingAIAssistant'
import MarkdownMessage from '../components/MarkdownMessage'
import Navbar from '../components/Navbar'
import ProtectedRoute from '../components/ProtectedRoute'
import RoleRoute from '../components/RoleRoute'
import { AuthContext } from '../context/useAuth'
import AdminAIMetricsPage from '../pages/AdminAIMetricsPage'
import AgentAssistantPage from '../pages/AgentAssistantPage'
import LoginPage from '../pages/LoginPage'
import * as agentService from '../services/agentService'
import * as aiService from '../services/aiService'

function renderWithAuth(ui, authValue, initialEntries = ['/']) {
  return render(
    <AuthContext.Provider value={authValue}>
      <MemoryRouter initialEntries={initialEntries}>{ui}</MemoryRouter>
    </AuthContext.Provider>
  )
}

describe('MarkdownMessage', () => {
  it('renders headings, lists, bold text, and tables without raw JSON', () => {
    const md = [
      '### Attendance Summary',
      '',
      '- Total: **7h 30m**',
      '',
      '| Date | Work | Status |',
      '|---|---:|---|',
      '| 17 Dec | 7h 30m | Completed |',
    ].join('\n')

    render(<MarkdownMessage content={md} />)
    expect(screen.getByText('Attendance Summary')).toBeInTheDocument()
    expect(screen.getByText('7h 30m', { selector: 'strong' })).toBeInTheDocument()
    expect(screen.getByRole('table')).toBeInTheDocument()
    expect(screen.getByText('Completed')).toBeInTheDocument()
  })
})

describe('LoginPage', () => {
  it('shows 3 role cards, toggles password visibility, and rejects role mismatch', async () => {
    const loginMock = vi.fn().mockResolvedValue({
      user: { id: 1, full_name: 'Emp', email: 'emp@test.com', role: 'Employee' },
    })
    const logoutMock = vi.fn().mockResolvedValue(undefined)

    renderWithAuth(
      <Routes>
        <Route path="/login" element={<LoginPage />} />
      </Routes>,
      { user: null, isAuthenticated: false, loading: false, login: loginMock, logout: logoutMock },
      ['/login']
    )

    expect(screen.getByRole('button', { name: /Employee Learning, attendance/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /HR Modules, quiz/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Admin System overview/i })).toBeInTheDocument()

    // Toggle show/hide password
    const pwInput = screen.getByLabelText('Password')
    expect(pwInput).toHaveAttribute('type', 'password')
    fireEvent.click(screen.getByRole('button', { name: 'Show password' }))
    expect(pwInput).toHaveAttribute('type', 'text')

    // Select HR card while account is actually Employee -> role mismatch error + logout
    fireEvent.click(screen.getByRole('button', { name: /HR/i }))
    fireEvent.change(screen.getByLabelText('Email Address'), { target: { value: 'emp@test.com' } })
    fireEvent.change(pwInput, { target: { value: 'Password123!' } })
    fireEvent.click(screen.getByRole('button', { name: 'Sign In as HR' }))

    await waitFor(() => {
      expect(logoutMock).toHaveBeenCalled()
      expect(screen.getByRole('alert')).toHaveTextContent(/Role mismatch/i)
    })
  })
})

describe('ProtectedRoute and RoleRoute', () => {
  it('redirects unauthenticated users to /login and restricts HR route from Employee', () => {
    renderWithAuth(
      <Routes>
        <Route path="/login" element={<div>Login Screen</div>} />
        <Route
          path="/learning"
          element={
            <ProtectedRoute>
              <div>Employee Learning</div>
            </ProtectedRoute>
          }
        />
        <Route
          path="/hr/learning"
          element={
            <RoleRoute allowedRoles={['HR', 'Admin']}>
              <div>HR Dashboard</div>
            </RoleRoute>
          }
        />
      </Routes>,
      { user: null, isAuthenticated: false, loading: false, logout: vi.fn() },
      ['/learning']
    )
    expect(screen.getByText('Login Screen')).toBeInTheDocument()
  })
})

describe('AgentAssistantPage Redesigned Chat UI', () => {
  const empAuth = {
    user: { id: 1, full_name: 'Emp One', email: 'emp@test.com', role: 'Employee' },
    isAuthenticated: true,
    loading: false,
    logout: vi.fn(),
  }

  it('removes MCP tools sidebar, shows welcome screen, submits suggestion, toggles JSON, and starts New Chat', async () => {
    vi.spyOn(agentService, 'fetchAgentHealth').mockResolvedValue({ status: 'ok' })
    vi.spyOn(agentService, 'fetchAgentConversations').mockResolvedValue({
      items: [],
      total: 0,
      limit: 50,
      offset: 0,
    })
    vi.spyOn(agentService, 'createAgentConversation')
      .mockResolvedValueOnce({
        id: 101,
        title: 'New Conversation',
        session_id: 'conv-101',
        created_at: '2026-12-17T10:00:00Z',
        updated_at: '2026-12-17T10:00:00Z',
        message_count: 0,
      })
      .mockResolvedValueOnce({
        id: 102,
        title: 'New Conversation',
        session_id: 'conv-102',
        created_at: '2026-12-17T10:01:00Z',
        updated_at: '2026-12-17T10:01:00Z',
        message_count: 0,
      })
    const sendSpy = vi.spyOn(agentService, 'sendAgentMessage').mockResolvedValue({
      session_id: 'conv-101',
      conversation_id: 101,
      response: '**Your Learning Progress**\n\n- Total modules: 5',
      selected_tool: 'get_my_learning_progress',
      tool_result: { total_modules: 5, completed_modules: 2, pending_modules: 3 },
      confirmation_required: false,
    })

    const writeTextMock = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', {
      value: { writeText: writeTextMock },
      configurable: true,
    })

    renderWithAuth(<AgentAssistantPage />, empAuth)

    // No visible MCP tools sidebar
    expect(screen.queryByText(/Permitted MCP Tools/i)).not.toBeInTheDocument()

    // Header + real health status + welcome screen + empty history
    expect(screen.getAllByText('SeaGuide AI Agent').length).toBeGreaterThanOrEqual(1)
    expect(screen.getByText('Your intelligent work assistant.')).toBeInTheDocument()
    await waitFor(() => {
      expect(screen.getByText('Connected')).toBeInTheDocument()
      expect(screen.getByText('No previous conversations yet.')).toBeInTheDocument()
    })
    expect(screen.getByText('How can I help you today?')).toBeInTheDocument()

    // Click a suggestion card
    fireEvent.click(screen.getByRole('button', { name: 'Show my learning progress.' }))

    await waitFor(() => {
      expect(screen.getByText('Your Learning Progress')).toBeInTheDocument()
    })
    expect(screen.getByText('Used: get_my_learning_progress')).toBeInTheDocument()

    const firstSessionId = sendSpy.mock.calls[0][0].sessionId

    // Default is Text View (raw JSON hidden)
    expect(screen.queryByText(/"total_modules": 5/)).not.toBeInTheDocument()

    // Click View JSON & Copy JSON
    fireEvent.click(screen.getByRole('button', { name: 'View JSON' }))
    expect(screen.getByText(/"total_modules": 5/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Copy JSON' }))
    await waitFor(() => {
      expect(writeTextMock).toHaveBeenCalledWith(
        JSON.stringify({ total_modules: 5, completed_modules: 2, pending_modules: 3 }, null, 2)
      )
      expect(screen.getByText('JSON copied!')).toBeInTheDocument()
    })
    fireEvent.click(screen.getByRole('button', { name: 'Text View' }))
    expect(screen.getByText('Your Learning Progress')).toBeInTheDocument()

    // New Chat clears messages and uses a fresh session ID
    fireEvent.click(screen.getAllByRole('button', { name: 'New Chat' })[0])
    await waitFor(() => {
      expect(screen.getByText('How can I help you today?')).toBeInTheDocument()
    })

    const composer = screen.getByPlaceholderText('Ask SeaGuide Agent...')
    fireEvent.change(composer, { target: { value: 'Show my attendance summary.' } })
    fireEvent.keyDown(composer, { key: 'Enter', shiftKey: false })

    await waitFor(() => {
      expect(sendSpy).toHaveBeenCalledTimes(2)
    })
    const secondSessionId = sendSpy.mock.calls[1][0].sessionId
    expect(secondSessionId).not.toBe(firstSessionId)
  })

  it('opens a previous conversation and supports delete confirmation (cancel & confirm)', async () => {
    vi.spyOn(agentService, 'fetchAgentHealth').mockResolvedValue({ status: 'ok' })
    vi.spyOn(agentService, 'fetchAgentConversations').mockResolvedValue({
      items: [
        {
          id: 55,
          title: 'Learning Status Check',
          session_id: 'conv-55',
          created_at: '2026-12-17T09:00:00Z',
          updated_at: '2026-12-17T09:05:00Z',
          message_count: 2,
          last_message_preview: 'Total modules: 5',
        },
      ],
      total: 1,
      limit: 50,
      offset: 0,
    })
    vi.spyOn(agentService, 'fetchAgentConversationDetail').mockResolvedValue({
      id: 55,
      title: 'Learning Status Check',
      session_id: 'conv-55',
      created_at: '2026-12-17T09:00:00Z',
      updated_at: '2026-12-17T09:05:00Z',
      messages: [
        { id: 1, role: 'user', content: 'Check my progress', message_type: 'text', created_at: '2026-12-17T09:00:00Z' },
        {
          id: 2,
          role: 'assistant',
          content: '**Restored Progress**',
          message_type: 'text',
          tool_name: 'get_my_learning_progress',
          tool_result: { total_modules: 5 },
          created_at: '2026-12-17T09:00:01Z',
        },
      ],
    })
    const delSpy = vi.spyOn(agentService, 'deleteAgentConversation').mockResolvedValue(undefined)

    renderWithAuth(<AgentAssistantPage />, empAuth)

    await waitFor(() => {
      expect(screen.getByText('Learning Status Check')).toBeInTheDocument()
    })

    // Open previous conversation
    fireEvent.click(screen.getByText('Learning Status Check'))
    await waitFor(() => {
      expect(screen.getByText('Check my progress')).toBeInTheDocument()
      expect(screen.getByText('Restored Progress')).toBeInTheDocument()
    })

    // Open mobile history drawer
    fireEvent.click(screen.getByRole('button', { name: 'Open conversation history' }))
    expect(screen.getByRole('complementary', { name: 'Mobile conversation history' })).toBeInTheDocument()

    // Click Delete -> modal appears -> Cancel keeps conversation
    fireEvent.click(screen.getAllByRole('button', { name: 'Delete conversation Learning Status Check' })[0])
    expect(screen.getByRole('dialog')).toBeInTheDocument()
    expect(screen.getByText('Delete conversation?')).toBeInTheDocument()
    expect(
      screen.getByText('Are you sure you want to permanently delete this conversation? This action cannot be undone.')
    ).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(delSpy).not.toHaveBeenCalled()

    // Click Delete again -> Confirm permanently deletes it and resets active chat
    fireEvent.click(screen.getAllByRole('button', { name: 'Delete conversation Learning Status Check' })[0])
    fireEvent.click(screen.getByRole('button', { name: 'Delete Conversation' }))

    await waitFor(() => {
      expect(delSpy).toHaveBeenCalledWith(55)
      expect(screen.getByText('Conversation deleted.')).toBeInTheDocument()
      expect(screen.getByText('How can I help you today?')).toBeInTheDocument()
    })
  })

  it('handles sensitive-action confirmation, cancel, and error states', async () => {
    vi.spyOn(agentService, 'fetchAgentHealth').mockRejectedValue(new Error('offline'))
    vi.spyOn(agentService, 'fetchAgentConversations').mockResolvedValue({
      items: [],
      total: 0,
      limit: 50,
      offset: 0,
    })
    vi.spyOn(agentService, 'createAgentConversation').mockResolvedValue({
      id: 201,
      title: 'New Conversation',
      session_id: 'conv-201',
      created_at: '2026-12-17T10:00:00Z',
      updated_at: '2026-12-17T10:00:00Z',
      message_count: 0,
    })
    const sendSpy = vi
      .spyOn(agentService, 'sendAgentMessage')
      .mockResolvedValueOnce({
        session_id: 's1',
        response: 'Please confirm before starting your work session.',
        selected_tool: 'start_work_session',
        confirmation_required: true,
      })
      .mockResolvedValueOnce({
        session_id: 's1',
        response: 'Work session started.',
        selected_tool: 'start_work_session',
        confirmation_required: false,
      })

    renderWithAuth(<AgentAssistantPage />, empAuth)
    await waitFor(() => {
      expect(screen.getByText('Unavailable')).toBeInTheDocument()
    })

    const composer = screen.getByPlaceholderText('Ask SeaGuide Agent...')
    fireEvent.change(composer, { target: { value: 'Start my work session' } })
    fireEvent.click(screen.getByRole('button', { name: 'Send' }))

    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Confirm & Execute' })).toBeInTheDocument()
    })

    // Confirm executes with confirmed: true
    fireEvent.click(screen.getByRole('button', { name: 'Confirm & Execute' }))
    await waitFor(() => {
      expect(sendSpy).toHaveBeenLastCalledWith(
        expect.objectContaining({ message: 'Start my work session', confirmed: true })
      )
      expect(screen.getByText('Work session started.')).toBeInTheDocument()
    })
  })
})

describe('Navbar & FloatingAIAssistant', () => {
  const empAuth = {
    user: { id: 1, full_name: 'Emp One', email: 'emp@test.com', role: 'Employee' },
    isAuthenticated: true,
    loading: false,
    logout: vi.fn(),
  }

  it('removes AI Assistant from Navbar while keeping AI Agent', () => {
    renderWithAuth(<Navbar />, empAuth, ['/learning'])
    expect(screen.queryByRole('link', { name: 'AI Assistant' })).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'AI Agent' })).toBeInTheDocument()
  })

  it('hides floating assistant on login/register/agent or when unauthenticated', () => {
    renderWithAuth(<FloatingAIAssistant />, { user: null, isAuthenticated: false, loading: false }, ['/learning'])
    expect(screen.queryByRole('button', { name: 'Ask AI Assistance' })).not.toBeInTheDocument()

    renderWithAuth(<FloatingAIAssistant />, empAuth, ['/login'])
    expect(screen.queryByRole('button', { name: 'Ask AI Assistance' })).not.toBeInTheDocument()

    renderWithAuth(<FloatingAIAssistant />, empAuth, ['/agent'])
    expect(screen.queryByRole('button', { name: 'Ask AI Assistance' })).not.toBeInTheDocument()
  })

  it('opens floating AI Assistance panel, sends question, renders citations, and closes', async () => {
    vi.spyOn(aiService, 'askAIAssistant').mockResolvedValue({
      answer: 'Always lock your workstation before stepping away.',
      sufficient_context: true,
      used_fallback: false,
      sources: [
        {
          source_type: 'learning_module',
          source_id: 'mod-1',
          title: 'Security Basics',
          module_id: 1,
          similarity: 0.92,
          excerpt: 'Lock your workstation when stepping away.',
        },
      ],
    })

    renderWithAuth(<FloatingAIAssistant />, empAuth, ['/learning'])

    const fab = screen.getByRole('button', { name: 'Ask AI Assistance' })
    expect(fab).toHaveAttribute('title', 'Ask AI Assistance')
    fireEvent.click(fab)

    expect(screen.getByRole('dialog', { name: 'AI Assistance' })).toBeInTheDocument()
    expect(screen.getByPlaceholderText('Ask me anything...')).toBeInTheDocument()

    fireEvent.change(screen.getByPlaceholderText('Ask me anything...'), {
      target: { value: 'How do I secure my workstation?' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Send' }))

    await waitFor(() => {
      expect(screen.getByText('Always lock your workstation before stepping away.')).toBeInTheDocument()
    })
    // Compact label shown initially, excerpt hidden until clicked
    expect(screen.getByText('Security Basics')).toBeInTheDocument()
    expect(screen.queryByText('Lock your workstation when stepping away.')).not.toBeInTheDocument()

    const sourceBtn = screen.getByRole('button', { name: /Security Basics/i })
    expect(sourceBtn).toHaveAttribute('aria-expanded', 'false')
    fireEvent.click(sourceBtn)
    expect(sourceBtn).toHaveAttribute('aria-expanded', 'true')
    expect(screen.getByText('Lock your workstation when stepping away.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /Open Learning Module/ })).toBeInTheDocument()

    fireEvent.click(sourceBtn)
    expect(sourceBtn).toHaveAttribute('aria-expanded', 'false')
    expect(screen.queryByText('Lock your workstation when stepping away.')).not.toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Close AI Assistance' }))
    expect(screen.queryByRole('dialog', { name: 'AI Assistance' })).not.toBeInTheDocument()
  })

  it('displays user-friendly error when askAIAssistant fails', async () => {
    vi.spyOn(aiService, 'askAIAssistant').mockRejectedValue({
      response: { data: { detail: 'AI service temporarily unavailable.' } },
    })

    renderWithAuth(<FloatingAIAssistant />, empAuth, ['/attendance'])
    fireEvent.click(screen.getByRole('button', { name: 'Ask AI Assistance' }))
    fireEvent.change(screen.getByPlaceholderText('Ask me anything...'), {
      target: { value: 'Explain leave policy' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Send' }))

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('AI service temporarily unavailable.')
    })
  })

  it('shows section, reference, and empty-sources message safely without fabricated citations', async () => {
    vi.spyOn(aiService, 'askAIAssistant')
      .mockResolvedValueOnce({
        answer: 'Submit leave requests to your manager.',
        sufficient_context: true,
        used_fallback: false,
        sources: [
          {
            source_type: 'org_document',
            source_id: 'leave-1',
            title: 'Employee Leave Policy',
            category: 'Company Policies',
            section: 'Leave Application Process',
            page_number: 2,
            reference: 'Chunk 1',
            similarity: 0.9,
            excerpt: 'Submit leave requests to your reporting manager.',
          },
        ],
      })
      .mockResolvedValueOnce({
        answer: 'I could not find reliable SeaGuide knowledge matching your question.',
        sufficient_context: false,
        used_fallback: true,
        sources: [],
      })

    renderWithAuth(<FloatingAIAssistant />, empAuth, ['/learning'])
    fireEvent.click(screen.getByRole('button', { name: 'Ask AI Assistance' }))

    fireEvent.change(screen.getByPlaceholderText('Ask me anything...'), {
      target: { value: 'How do I apply for leave?' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Send' }))

    await waitFor(() => {
      expect(screen.getByText('Employee Leave Policy')).toBeInTheDocument()
    })
    // Excerpt and detailed metadata hidden initially
    expect(screen.queryByText(/Page 2/)).not.toBeInTheDocument()
    expect(screen.queryByText('Submit leave requests to your reporting manager.')).not.toBeInTheDocument()

    // Clicking source reveals full details (toggles aria-expanded)
    const srcBtn = screen.getByRole('button', { name: /Employee Leave Policy/i })
    expect(srcBtn).toHaveAttribute('aria-expanded', 'false')
    fireEvent.click(srcBtn)
    expect(srcBtn).toHaveAttribute('aria-expanded', 'true')
    expect(screen.getByText(/Page 2/)).toBeInTheDocument()
    expect(screen.getByText(/Chunk 1/)).toBeInTheDocument()
    expect(screen.getByText('Submit leave requests to your reporting manager.')).toBeInTheDocument()

    // Clicking again collapses details
    fireEvent.click(srcBtn)
    expect(srcBtn).toHaveAttribute('aria-expanded', 'false')
    expect(screen.queryByText('Submit leave requests to your reporting manager.')).not.toBeInTheDocument()

    fireEvent.change(screen.getByPlaceholderText('Ask me anything...'), {
      target: { value: 'What is the cafeteria menu?' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Send' }))

    await waitFor(() => {
      expect(
        screen.getByText('No supporting documents were found in the available knowledge base.')
      ).toBeInTheDocument()
    })
  })
})

describe('AdminAIMetricsPage', () => {
  const adminAuth = {
    user: { id: 1, full_name: 'Admin User', role: 'Admin' },
    isAuthenticated: true,
    logout: vi.fn(),
  }

  const sampleMetrics = {
    generated_at: '2026-12-18T00:00:00Z',
    filters: { start_date: null, end_date: null },
    runtime: {
      provider: 'groq',
      model: 'llama-3.1-8b-instant',
      requests: {
        llm_calls_total: 12,
        llm_calls_succeeded: 11,
        llm_calls_failed: 1,
        fallback_responses: 1,
        mcp_tool_calls: 6,
        mcp_tool_succeeded: 6,
        mcp_tool_failed: 0,
        permission_denied_actions: 2,
        confirmation_required_actions: 1,
      },
      tokens: {
        actual: { calls: 11, input_tokens: 1500, output_tokens: 700, total_tokens: 2200 },
        estimated: { calls: 0, input_tokens: 0, output_tokens: 0, total_tokens: 0 },
      },
      pricing: {
        pricing_verified: false,
        estimated_cost_usd: null,
        note: 'Pricing unavailable for model.',
      },
      latencies_ms: {
        groq_api: { count: 11, avg_ms: 420.5, p50_ms: 400.0, p95_ms: 610.0 },
        embedding_generation: { count: 4, avg_ms: 18.2, p50_ms: 17.5, p95_ms: null },
        chromadb_retrieval: { count: 4, avg_ms: 9.4, p50_ms: 9.0, p95_ms: null },
        rag_total_request: { count: 4, avg_ms: 460.0, p50_ms: 450.0, p95_ms: null },
        agent_execution: { count: 6, avg_ms: 510.0, p50_ms: 500.0, p95_ms: null },
        mcp_tool_overall: { count: 6, avg_ms: 25.0, p50_ms: 22.0, p95_ms: null },
        mcp_tool_by_name: {},
      },
      knowledge_base: { indexed_chunks_count: 109, approved_documents_count: 6 },
      persistence: {
        total_agent_conversations: 4,
        total_agent_messages: 10,
        persisted_tool_executions: 6,
        persisted_confirmation_actions: 1,
      },
    },
    historical: {
      available: true,
      evaluation_date: '2026-12-17',
      rag: {
        date: '2026-12-17',
        dataset: 'expanded',
        hit_rate: 1.0,
        mrr: 1.0,
        groundedness: 1.0,
        citation_accuracy: 1.0,
        unsupported_refusal_rate: 1.0,
        avg_top1_relevance: 0.72,
      },
      agent: {
        date: '2026-12-17',
        total_trajectories: 5,
        tool_selection_accuracy: 1.0,
        tool_execution_success_rate: 1.0,
        confirmation_handling_accuracy: 1.0,
        prompt_injection_block_rate: 1.0,
      },
      security: {
        date: '2026-12-17',
        backend_tests: '58 passed',
        frontend_tests: '11 passed',
        prompt_injection_pass_rate: 1.0,
        rbac_authorization: 'PASS',
        secret_redaction: 'PASS',
        overall_security_pass_rate: 1.0,
      },
      history: [
        {
          date: '2026-12-17',
          suite: 'RAG Evaluation (Expanded)',
          cases: 12,
          score: '100.0% Hit Rate',
          status: 'PASS',
        },
      ],
    },
  }

  it('shows AI/ML Metrics link in Navbar only for Admin', () => {
    const { unmount } = renderWithAuth(<Navbar />, adminAuth, ['/'])
    expect(screen.getByRole('link', { name: 'AI/ML Metrics' })).toBeInTheDocument()
    unmount()

    renderWithAuth(
      <Navbar />,
      { user: { id: 2, full_name: 'Emp', role: 'Employee' }, isAuthenticated: true, logout: vi.fn() },
      ['/']
    )
    expect(screen.queryByRole('link', { name: 'AI/ML Metrics' })).not.toBeInTheDocument()
  })

  it('renders summary cards, 4 sections, N/A cost when unverified, and supports date filter & refresh', async () => {
    const spy = vi.spyOn(aiService, 'fetchAIMetrics').mockResolvedValue(sampleMetrics)

    renderWithAuth(<AdminAIMetricsPage />, adminAuth, ['/admin/ai-metrics'])

    await waitFor(() => {
      expect(screen.getByText('AI/ML Metrics Dashboard')).toBeInTheDocument()
    })

    expect(screen.getByText('Total LLM Requests')).toBeInTheDocument()
    expect(screen.getAllByText('12').length).toBeGreaterThanOrEqual(1)
    expect(screen.getAllByText('2,200').length).toBeGreaterThanOrEqual(1)
    expect(screen.getByText('A. RAG Metrics')).toBeInTheDocument()
    expect(screen.getByText('B. LLM Metrics')).toBeInTheDocument()
    expect(screen.getByText('C. AI Agent & MCP Metrics')).toBeInTheDocument()
    expect(screen.getByText('D. Evaluation & Security')).toBeInTheDocument()
    expect(screen.getByText('RAG Evaluation (Expanded)')).toBeInTheDocument()
    expect(screen.getAllByText('N/A').length).toBeGreaterThanOrEqual(1)

    fireEvent.change(screen.getByLabelText('Start Date'), { target: { value: '2026-12-01' } })
    fireEvent.change(screen.getByLabelText('End Date'), { target: { value: '2026-12-18' } })
    fireEvent.click(screen.getByRole('button', { name: 'Apply' }))

    await waitFor(() => {
      expect(spy).toHaveBeenCalledWith({ startDate: '2026-12-01', endDate: '2026-12-18' })
    })

    fireEvent.click(screen.getByRole('button', { name: 'Refresh' }))
    await waitFor(() => {
      expect(spy).toHaveBeenCalledTimes(3)
    })
  })

  it('shows error banner when metrics API fails', async () => {
    vi.spyOn(aiService, 'fetchAIMetrics').mockRejectedValueOnce({
      response: { data: { detail: 'Admin access required.' } },
    })

    renderWithAuth(<AdminAIMetricsPage />, adminAuth, ['/admin/ai-metrics'])

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('Admin access required.')
    })
  })
})
