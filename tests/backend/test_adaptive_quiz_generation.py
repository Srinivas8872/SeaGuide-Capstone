import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.llm.groq_client import AIServiceUnavailableError  # noqa: E402
from app.ai.quiz.generator import AIQuizGenerator  # noqa: E402
from app.core.security import create_access_token, hash_password  # noqa: E402
from app.db.init_db import init_db  # noqa: E402
from app.db.session import create_db_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402
from app.modules.learning.models import LearningModule, LearningStage, Quiz, StageType  # noqa: E402


class AdaptiveFakeGroq:
    """Mock GroqService returning adaptive question structures."""

    def __init__(self, mode: str = "valid") -> None:
        self.mode = mode
        self.prompts: list[str] = []

    def is_configured(self) -> bool:
        return self.mode != "unconfigured"

    def chat_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> str:
        self.prompts.append(user_prompt)
        if self.mode == "unconfigured":
            raise AIServiceUnavailableError("Groq API key is not configured.")
        if self.mode == "malformed":
            return "{not valid json"
        if self.mode == "two_correct":
            return json.dumps(
                {
                    "title": "Bad Quiz",
                    "questions": [
                        {
                            "question_text": "Two correct options?",
                            "question_type": "single_select_mcq",
                            "difficulty": "easy",
                            "options": [
                                {"option_text": "A", "is_correct": True},
                                {"option_text": "B", "is_correct": True},
                                {"option_text": "C", "is_correct": False},
                                {"option_text": "D", "is_correct": False},
                            ],
                        }
                    ],
                }
            )

        questions = []
        for idx in range(1, 6):
            q_type = "true_false" if idx == 5 else ("scenario_mcq" if idx % 2 == 0 else "single_select_mcq")
            opts = (
                [
                    {"option_text": "True", "is_correct": True},
                    {"option_text": "False", "is_correct": False},
                ]
                if q_type == "true_false"
                else [
                    {"option_text": f"Option A {idx}", "is_correct": True},
                    {"option_text": f"Option B {idx}", "is_correct": False},
                    {"option_text": f"Option C {idx}", "is_correct": False},
                    {"option_text": f"Option D {idx}", "is_correct": False},
                ]
            )
            questions.append(
                {
                    "question_text": f"Question {idx} grounded in theory & hands-on?",
                    "question_type": q_type,
                    "difficulty": "hard" if idx == 4 else ("easy" if idx == 1 else "medium"),
                    "topic": "Core Concepts",
                    "explanation": "Derived directly from module content.",
                    "order_index": idx,
                    "options": opts,
                }
            )
        return json.dumps({"title": "Adaptive Quiz", "questions": questions})


@pytest.fixture()
def adaptive_env(monkeypatch, tmp_path: Path):
    db_file = tmp_path / "test_adaptive_quiz.db"
    test_engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    TestSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
        class_=Session,
    )
    init_db(target_engine=test_engine)

    def override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr("app.main.init_db", lambda: init_db(target_engine=test_engine))
    app.dependency_overrides[get_db] = override_get_db

    with TestSessionLocal() as db:
        hr_user = User(
            full_name="HR Lead",
            email="hr@seaguide.local",
            hashed_password=hash_password("Password123!"),
            role=UserRole.HR,
        )
        emp_user = User(
            full_name="Employee One",
            email="emp@seaguide.local",
            hashed_password=hash_password("Password123!"),
            role=UserRole.EMPLOYEE,
        )
        db.add_all([hr_user, emp_user])
        db.flush()

        mod = LearningModule(
            title="API Security",
            description="Learn JWT and input validation.",
            learning_objectives=["Validate inputs", "Protect JWT secrets"],
            passing_score=70,
            is_published=True,
            is_public_to_all=True,
            created_by=hr_user.id,
        )
        mod.stages.append(
            LearningStage(
                stage_type=StageType.THEORY,
                title="JWT Theory",
                content="Always validate JWT signatures and never store secrets in source code.",
                order_index=1,
            )
        )
        mod.stages.append(
            LearningStage(
                stage_type=StageType.HANDS_ON,
                title="JWT Hands-on",
                content="Configure SECRET_KEY in .env and verify /api/auth/me rejects tampered tokens.",
                order_index=2,
            )
        )
        db.add(mod)
        db.commit()
        db.refresh(mod)

        tokens = {
            "hr": create_access_token(str(hr_user.id), hr_user.role.value),
            "emp": create_access_token(str(emp_user.id), emp_user.role.value),
        }
        ids = {"mod": mod.id}

    try:
        with TestClient(app) as client:
            yield client, TestSessionLocal, tokens, ids
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_adaptive_difficulties_inline_generation_and_validation(adaptive_env, monkeypatch):
    client, _, tokens, ids = adaptive_env
    fake_llm = AdaptiveFakeGroq(mode="valid")
    monkeypatch.setattr("app.ai.router.get_quiz_generator", lambda: AIQuizGenerator(llm_service=fake_llm))

    # All 4 difficulty modes work
    for diff in ("easy", "medium", "hard", "mixed"):
        res = client.post(
            "/api/ai/quiz/generate",
            json={
                "module_id": ids["mod"],
                "question_count": 5,
                "difficulty": diff,
            },
            headers=_auth(tokens["hr"]),
        )
        assert res.status_code == 201
        body = res.json()
        assert body["difficulty"] == diff
        assert body["question_count"] == 5
        assert body["status"] == "Pending"
        assert "question_type" in body["questions_json"][0]
        assert "topic" in body["questions_json"][0]

    # Inline creation (module_id=None) with Theory + Hands-on works and returns preview draft
    inline_res = client.post(
        "/api/ai/quiz/generate",
        json={
            "title": "New Module",
            "theory_content": "Detailed theory content for new module.",
            "hands_on_content": "Detailed hands-on lab instructions for new module.",
            "question_count": 5,
            "difficulty": "mixed",
        },
        headers=_auth(tokens["hr"]),
    )
    assert inline_res.status_code == 201
    assert inline_res.json()["id"] == 0
    assert inline_res.json()["status"] == "Pending"

    # Question count out of range (0 or 20) rejected
    assert (
        client.post(
            "/api/ai/quiz/generate",
            json={"module_id": ids["mod"], "question_count": 20, "difficulty": "easy"},
            headers=_auth(tokens["hr"]),
        ).status_code
        == 422
    )

    # Insufficient content rejected with 400
    assert (
        client.post(
            "/api/ai/quiz/generate",
            json={"theory_content": "short", "hands_on_content": "short", "question_count": 5, "difficulty": "easy"},
            headers=_auth(tokens["hr"]),
        ).status_code
        == 400
    )

    # Employee cannot generate quiz
    assert (
        client.post(
            "/api/ai/quiz/generate",
            json={"module_id": ids["mod"], "question_count": 5, "difficulty": "easy"},
            headers=_auth(tokens["emp"]),
        ).status_code
        == 403
    )


def test_invalid_ai_output_unconfigured_groq_and_edit_approve_flow(adaptive_env, monkeypatch):
    client, TestSessionLocal, tokens, ids = adaptive_env

    # Missing Groq config -> 503
    monkeypatch.setattr(
        "app.ai.router.get_quiz_generator",
        lambda: AIQuizGenerator(llm_service=AdaptiveFakeGroq(mode="unconfigured")),
    )
    assert (
        client.post(
            "/api/ai/quiz/generate",
            json={"module_id": ids["mod"], "question_count": 5, "difficulty": "medium"},
            headers=_auth(tokens["hr"]),
        ).status_code
        == 503
    )

    # Malformed / two-correct-options output -> 422
    for bad_mode in ("malformed", "two_correct"):
        monkeypatch.setattr(
            "app.ai.router.get_quiz_generator",
            lambda m=bad_mode: AIQuizGenerator(llm_service=AdaptiveFakeGroq(mode=m)),
        )
        assert (
            client.post(
                "/api/ai/quiz/generate",
                json={"module_id": ids["mod"], "question_count": 5, "difficulty": "medium"},
                headers=_auth(tokens["hr"]),
            ).status_code
            == 422
        )

    # Generate valid draft -> edit -> approve -> verify Quiz published
    monkeypatch.setattr(
        "app.ai.router.get_quiz_generator",
        lambda: AIQuizGenerator(llm_service=AdaptiveFakeGroq(mode="valid")),
    )
    draft = client.post(
        "/api/ai/quiz/generate",
        json={"module_id": ids["mod"], "question_count": 5, "difficulty": "hard"},
        headers=_auth(tokens["hr"]),
    ).json()

    with TestSessionLocal() as db:
        assert db.execute(select(Quiz).where(Quiz.module_id == ids["mod"])).scalar_one_or_none() is None

    edited_questions = draft["questions_json"][:2]
    edited_questions[0]["question_text"] = "Edited HR Question 1"
    app_res = client.post(
        f"/api/ai/quiz/drafts/{draft['id']}/approve",
        json={
            "review_notes": "Edited and approved",
            "edited_quiz": {
                "title": "Approved Adaptive Quiz",
                "allow_retakes": True,
                "questions": edited_questions,
            },
        },
        headers=_auth(tokens["hr"]),
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "Approved"

    with TestSessionLocal() as db:
        quiz = db.execute(select(Quiz).where(Quiz.module_id == ids["mod"])).scalar_one_or_none()
        assert quiz is not None
        assert quiz.title == "Approved Adaptive Quiz"
        assert len(quiz.questions) == 2
        assert quiz.questions[0].question_text == "Edited HR Question 1"


def test_groq_client_error_mapping_and_redaction(monkeypatch):
    import httpx
    import pytest
    from groq import (
        APIConnectionError,
        APITimeoutError,
        AuthenticationError,
        NotFoundError,
        RateLimitError,
    )
    from app.ai.llm.groq_client import AIServiceUnavailableError, GroqService

    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    fake_secret = "gsk_test_secret_value_should_never_leak_123456"

    cases = [
        (
            NotFoundError(
                "model_not_found",
                response=httpx.Response(404, request=req),
                body={"error": {"message": "not found"}},
            ),
            "404",
        ),
        (
            AuthenticationError(
                f"bad key {fake_secret}",
                response=httpx.Response(401, request=req),
                body=None,
            ),
            "401",
        ),
        (
            RateLimitError(
                "rate limited",
                response=httpx.Response(429, request=req),
                body=None,
            ),
            "429",
        ),
        (APITimeoutError(request=req), "timed out"),
        (APIConnectionError(request=req), "network or connection error"),
    ]

    for exc_obj, expected_substr in cases:
        class _FailingCompletions:
            def create(self, **kwargs):
                raise exc_obj

        class _FailingChat:
            completions = _FailingCompletions()

        class _FailingGroq:
            def __init__(self, **kwargs):
                self.chat = _FailingChat()

        monkeypatch.setattr("app.ai.llm.groq_client.Groq", _FailingGroq)
        svc = GroqService(api_key=fake_secret, model="openai/gpt-oss-20b", timeout_seconds=10.0)
        with pytest.raises(AIServiceUnavailableError) as err:
            svc.chat_completion("sys", "usr")
        msg = str(err.value)
        assert expected_substr in msg
        assert fake_secret not in msg
