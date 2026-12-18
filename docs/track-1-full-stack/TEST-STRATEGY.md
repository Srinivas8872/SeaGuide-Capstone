# SeaGuide – Test Strategy (Track 1)

See [testing-strategy.md](../testing-strategy.md) for the project-wide testing pyramid:
1. **Backend Unit & Integration (`tests/backend/`):** Isolated `tmp_path` SQLite + ChromaDB fixtures; `GroqService` mocked for deterministic offline CI.
2. **Frontend Component & UI (`frontend/src/__tests__/SeaGuideUI.test.jsx`):** Vitest + React Testing Library + JSDOM.
3. **Static Analysis & Build:** ESLint (`npm run lint`) and Vite production bundle (`npm run build`).
4. **End-to-End Browser (`tests/e2e/test_e2e_workflows.py`):** Isolated Uvicorn (`:18000`) + Vite (`:15173`) + headless Chrome across `1366×768`, `768×1024`, and `375×812`.
