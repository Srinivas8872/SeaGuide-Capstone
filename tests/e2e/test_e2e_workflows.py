import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"
PYTHON_EXE = BACKEND_DIR / ".venv" / "Scripts" / "python.exe"


def _wait_for_url(url: str, timeout: float = 60.0, log_path: Path | None = None) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(url, timeout=2.0)
            if r.status_code < 500:
                return
        except Exception:
            pass
        time.sleep(0.5)
    log_tail = ""
    if log_path and log_path.exists():
        log_tail = f"\n--- {log_path.name} ---\n" + log_path.read_text(encoding="utf-8", errors="replace")[-2000:]
    raise RuntimeError(f"Server at {url} did not become ready within {timeout}s{log_tail}")


@pytest.fixture(scope="module")
def e2e_servers(tmp_path_factory):
    """Start isolated Uvicorn backend (temp SQLite DB) and Vite preview frontend."""
    tmp_dir = tmp_path_factory.mktemp("e2e_db")
    db_file = tmp_dir / "e2e_seaguide.db"
    chroma_dir = tmp_dir / "chroma"

    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"
    env["CHROMA_PERSIST_DIRECTORY"] = str(chroma_dir)
    env["GROQ_API_KEY"] = "your-groq-api-key-here"  # Force deterministic fallback, never call live Groq
    env["SECRET_KEY"] = "e2e-test-secret-key-not-for-prod"
    env["CORS_ORIGINS"] = '["http://127.0.0.1:15173","http://localhost:15173"]'
    env["VITE_API_BASE_URL"] = "http://127.0.0.1:18000"
    env["PYTHONPATH"] = str(BACKEND_DIR)

    # Seed isolated E2E users
    seed_code = (
        "from app.core.config import get_settings; "
        "from app.db.init_db import init_db; "
        "from app.db.session import SessionLocal; "
        "from app.models.user import User, UserRole; "
        "from app.core.security import hash_password; "
        "print('SEED_DB_URL=', get_settings().database_url); "
        "init_db(); "
        "db = SessionLocal(); "
        "db.add_all(["
        "User(full_name='E2E Admin', email='admin@e2e.local', hashed_password=hash_password('AdminPass123!'), role=UserRole.ADMIN),"
        "User(full_name='E2E HR', email='hr@e2e.local', hashed_password=hash_password('HrPass123!'), role=UserRole.HR),"
        "User(full_name='E2E Employee', email='emp@e2e.local', hashed_password=hash_password('EmpPass123!'), role=UserRole.EMPLOYEE)"
        "]); "
        "db.commit(); "
        "print('SEED_USERS=', [u.email for u in db.query(User).all()]); "
        "db.close()"
    )
    res = subprocess.run([str(PYTHON_EXE), "-c", seed_code], cwd=str(BACKEND_DIR), env=env, check=True, capture_output=True, text=True)
    print(res.stdout)

    uvicorn_log = Path(tmp_dir) / "uvicorn.log"
    uvicorn_log_f = uvicorn_log.open("w", encoding="utf-8")
    backend_proc = subprocess.Popen(
        [str(PYTHON_EXE), "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "18000"],
        cwd=str(BACKEND_DIR),
        env=env,
        stdout=uvicorn_log_f,
        stderr=subprocess.STDOUT,
    )
    vite_log = Path(tmp_dir) / "vite.log"
    vite_log_f = vite_log.open("w", encoding="utf-8")
    frontend_proc = subprocess.Popen(
        ["cmd", "/c", "npm", "run", "dev", "--", "--host", "127.0.0.1", "--port", "15173", "--bypass-lock"],
        cwd=str(FRONTEND_DIR),
        env=env,
        stdout=vite_log_f,
        stderr=subprocess.STDOUT,
    )

    try:
        _wait_for_url("http://127.0.0.1:18000/", timeout=90.0, log_path=uvicorn_log)
        _wait_for_url("http://127.0.0.1:15173/", timeout=90.0, log_path=vite_log)
        check_login = httpx.post(
            "http://127.0.0.1:18000/api/auth/login",
            json={"email": "admin@e2e.local", "password": "AdminPass123!"},
            timeout=5.0,
        )
        assert check_login.status_code == 200, f"Backend login check failed: {check_login.status_code} {check_login.text}"
        yield "http://127.0.0.1:15173"
    finally:
        backend_proc.terminate()
        frontend_proc.terminate()
        backend_proc.wait(timeout=5)
        frontend_proc.wait(timeout=5)
        uvicorn_log_f.close()
        vite_log_f.close()


def _login_ui(page, base_url: str, role: str, email: str, password: str) -> None:
    page.goto(f"{base_url}/login")
    page.locator("fieldset button", has_text=role).first.click()
    page.get_by_label("Email Address").fill(email)
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_role("button", name=f"Sign In as {role}").click()


def test_e2e_admin_hr_employee_and_ai_agent_workflows(e2e_servers):
    base_url = e2e_servers

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)

        # 1. Admin Workflow
        admin_ctx = browser.new_context(viewport={"width": 1366, "height": 768})
        admin_page = admin_ctx.new_page()
        _login_ui(admin_page, base_url, "Admin", "admin@e2e.local", "AdminPass123!")
        try:
            admin_page.get_by_text("Admin Dashboard").wait_for(timeout=15000)
        except Exception as exc:
            raise AssertionError(
                f"Admin login failed. URL={admin_page.url}, BODY={admin_page.locator('body').inner_text()}"
            ) from exc
        assert "/admin" in admin_page.url
        admin_page.get_by_text("E2E Employee").wait_for()
        admin_ctx.close()

        # 2. HR Workflow: Create module + Assign to E2E Employee
        hr_ctx = browser.new_context(viewport={"width": 1366, "height": 768})
        hr_page = hr_ctx.new_page()
        _login_ui(hr_page, base_url, "HR", "hr@e2e.local", "HrPass123!")
        hr_page.wait_for_url(f"{base_url}/hr/learning")
        hr_page.get_by_role("link", name="+ Create Module").click()
        hr_page.wait_for_url(f"{base_url}/hr/learning/new")

        # Fill module fields
        inputs = hr_page.locator("form input[type='text']")
        inputs.nth(0).fill("E2E Security Module")
        hr_page.locator("form textarea").nth(0).fill("Complete security onboarding for E2E.")
        hr_page.locator("form textarea").nth(1).fill("Understand security rules")
        hr_page.locator("form textarea").nth(2).fill("Theory: Always protect secrets.")
        hr_page.locator("form textarea").nth(3).fill("Hands-on: Verify workstation.")

        # Fill 1st manual question
        hr_page.get_by_placeholder("Question prompt").fill("Should secrets be protected?")
        hr_page.get_by_placeholder("Option 1").fill("Yes")
        hr_page.get_by_placeholder("Option 2").fill("No")
        hr_page.get_by_role("button", name="Create Module").click()
        hr_page.wait_for_url(f"{base_url}/hr/learning")
        hr_page.get_by_text("E2E Security Module").wait_for()

        # Assign module to E2E Employee
        hr_page.get_by_role("link", name="Assign Employees").first.click()
        hr_page.get_by_text("E2E Employee").click()
        hr_page.get_by_role("button", name="Assign Selected").click()
        hr_page.wait_for_url(f"{base_url}/hr/learning")

        # Visit HR Attendance & HR Timesheets
        hr_page.goto(f"{base_url}/hr/attendance")
        hr_page.get_by_text("HR Attendance & Work Overview").wait_for()
        hr_page.goto(f"{base_url}/hr/timesheets")
        hr_page.get_by_text("HR Daily Timesheet Review").wait_for()
        hr_ctx.close()

        # 3. Employee Workflow + AI Agent + Mobile 375px responsiveness
        emp_ctx = browser.new_context(viewport={"width": 375, "height": 812})
        emp_page = emp_ctx.new_page()
        _login_ui(emp_page, base_url, "Employee", "emp@e2e.local", "EmpPass123!")
        emp_page.wait_for_url(f"{base_url}/learning")

        # Verify mobile viewport has no horizontal overflow
        overflow = emp_page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        assert overflow is False

        # Verify Employee cannot access Admin page
        emp_page.goto(f"{base_url}/admin")
        emp_page.wait_for_url(f"{base_url}/learning")

        # Complete Theory -> Hands-on -> Quiz
        emp_page.get_by_role("link", name="Open Module").first.click()
        emp_page.get_by_role("link", name="Start Theory").click()
        emp_page.get_by_role("button", name="Mark Theory as Completed").click()
        emp_page.get_by_role("button", name="Mark Hands-on as Completed").click()
        emp_page.get_by_text("Yes").click()
        emp_page.get_by_role("button", name="Submit Quiz").click()
        emp_page.get_by_text("Passed").wait_for()

        # Attendance workflow: Start Work -> Start Break -> End Break -> End Work
        emp_page.goto(f"{base_url}/attendance")
        emp_page.get_by_role("button", name="Start Work").click()
        emp_page.get_by_role("button", name="Start Break").wait_for()
        emp_page.get_by_role("button", name="Start Break").click()
        emp_page.get_by_role("button", name="End Break").wait_for()
        emp_page.get_by_role("button", name="End Break").click()
        emp_page.get_by_role("button", name="End Work").wait_for()
        emp_page.get_by_role("button", name="End Work").click()
        emp_page.get_by_text("Work session completed.").wait_for()

        # AI Agent workflow (375x812 mobile): Ask -> View JSON -> Reload -> Reopen -> Continue -> Delete (Cancel + Confirm)
        emp_page.goto(f"{base_url}/agent")
        emp_page.get_by_placeholder("Ask SeaGuide Agent...").fill("Show my learning progress")
        emp_page.get_by_role("button", name="Send").click()
        emp_page.get_by_text("Your Learning Progress", exact=True).wait_for()

        emp_page.get_by_role("button", name="View JSON").click()
        emp_page.get_by_text('"total_modules": 1').wait_for()
        emp_page.get_by_role("button", name="Text View").click()
        emp_page.get_by_text("Your Learning Progress", exact=True).wait_for()

        # Refresh browser -> open mobile history drawer -> conversation remains available
        emp_page.reload()
        emp_page.get_by_role("button", name="Open conversation history").click()
        mobile_drawer = emp_page.get_by_role("complementary", name="Mobile conversation history")
        mobile_drawer.get_by_text("Show my learning progress").wait_for()

        # Open previous conversation -> messages restored -> continue same conversation
        mobile_drawer.get_by_text("Show my learning progress").click()
        emp_page.get_by_text("Your Learning Progress", exact=True).wait_for()

        emp_page.get_by_placeholder("Ask SeaGuide Agent...").fill("Show my attendance summary")
        emp_page.get_by_role("button", name="Send").click()
        emp_page.get_by_text("Attendance Summary", exact=False).wait_for()

        # Delete confirmation -> Cancel keeps conversation -> Confirm permanently deletes it
        emp_page.get_by_role("button", name="Open conversation history").click()
        mobile_drawer.get_by_role("button", name="Delete conversation Show my learning progress").click()
        emp_page.get_by_text("Delete conversation?").wait_for()
        emp_page.get_by_role("button", name="Cancel").click()
        assert emp_page.get_by_text("Delete conversation?").count() == 0
        mobile_drawer.get_by_text("Show my learning progress").wait_for()

        mobile_drawer.get_by_role("button", name="Delete conversation Show my learning progress").click()
        emp_page.get_by_role("button", name="Delete Conversation", exact=True).click()
        emp_page.get_by_text("Conversation deleted.").wait_for()

        # Sensitive action confirmation banner
        emp_page.get_by_placeholder("Ask SeaGuide Agent...").fill("Please request HR assistance for onboarding")
        emp_page.get_by_role("button", name="Send").click()
        emp_page.get_by_role("button", name="Confirm & Execute").wait_for()

        # Floating AI Assistance on authenticated mobile page -> open, ask, close
        emp_page.goto(f"{base_url}/learning")
        emp_page.get_by_role("button", name="Ask AI Assistance").click()
        emp_page.get_by_role("dialog", name="AI Assistance").wait_for()
        emp_page.get_by_placeholder("Ask me anything...").fill("What is in E2E Security Module?")
        emp_page.get_by_role("button", name="Send").click()
        emp_page.get_by_role("dialog", name="AI Assistance").get_by_text("Grounded Context").or_(
            emp_page.get_by_role("dialog", name="AI Assistance").get_by_text("Insufficient Context")
        ).wait_for(timeout=15000)
        emp_page.get_by_role("button", name="Close AI Assistance").click()
        assert emp_page.get_by_role("dialog", name="AI Assistance").count() == 0

        emp_ctx.close()

        # Desktop 1366x768: HR user cannot see Employee's conversations in sidebar
        hr_agent_ctx = browser.new_context(viewport={"width": 1366, "height": 768})
        hr_agent_page = hr_agent_ctx.new_page()
        _login_ui(hr_agent_page, base_url, "HR", "hr@e2e.local", "HrPass123!")
        hr_agent_page.wait_for_url(f"{base_url}/hr/learning")
        hr_agent_page.goto(f"{base_url}/agent")
        hr_sidebar = hr_agent_page.get_by_role("complementary", name="Conversation history")
        hr_sidebar.get_by_text("Previous Conversations").wait_for()
        hr_sidebar.get_by_text("No previous conversations yet.").wait_for()
        hr_agent_ctx.close()

        # Tablet 768x1024: verify no horizontal overflow and usable Agent + Learning UI
        tablet_ctx = browser.new_context(viewport={"width": 768, "height": 1024})
        tablet_page = tablet_ctx.new_page()
        _login_ui(tablet_page, base_url, "Employee", "emp@e2e.local", "EmpPass123!")
        tablet_page.wait_for_url(f"{base_url}/learning")
        assert tablet_page.evaluate("document.documentElement.scrollWidth > window.innerWidth") is False
        tablet_page.goto(f"{base_url}/agent")
        tablet_page.get_by_role("button", name="Open conversation history").wait_for()
        assert tablet_page.evaluate("document.documentElement.scrollWidth > window.innerWidth") is False
        tablet_ctx.close()

        # Absent on public login and registration pages
        anon_ctx = browser.new_context(viewport={"width": 1366, "height": 768})
        anon_page = anon_ctx.new_page()
        anon_page.goto(f"{base_url}/login")
        anon_page.get_by_role("button", name="Sign In as Employee").wait_for()
        assert anon_page.get_by_role("button", name="Ask AI Assistance").count() == 0
        anon_page.goto(f"{base_url}/register")
        anon_page.get_by_text("Create your Employee account").wait_for()
        assert anon_page.get_by_role("button", name="Ask AI Assistance").count() == 0
        anon_ctx.close()
        browser.close()
