# SeaGuide – Frontend Architecture

- **Framework:** React + Vite + Tailwind CSS + React Router + Axios (`frontend/src/`).
- **Routing & Guards:** `routes/AppRouter.jsx` with `ProtectedRoute.jsx` and `RoleRoute.jsx` (`Employee`, `HR`, `Admin`).
- **Auth State:** `context/AuthContext.jsx` + `context/useAuth.js`.
- **AI Interfaces:**
  - `components/FloatingAIAssistant.jsx` — Global RAG widget hidden on `/login`, `/register`, and `/agent` (`BUG-001` fix), using `components/SourcesList.jsx` for compact expandable citations.
  - `pages/AgentAssistantPage.jsx` — Full-width LangGraph + MCP chat interface with collapsible conversation history sidebar, mobile drawer, delete confirmation modal, `MarkdownMessage.jsx`, tool badges, `View JSON` / `Copy JSON`, and sensitive-action confirmation.
