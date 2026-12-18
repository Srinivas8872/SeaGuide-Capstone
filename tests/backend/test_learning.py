import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import create_access_token, hash_password  # noqa: E402
from app.db.init_db import init_db  # noqa: E402
from app.db.session import create_db_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402


@pytest.fixture()
def learning_env(monkeypatch, tmp_path: Path):
    """Provide TestClient + isolated SQLite DB + pre-seeded HR, Admin, and Employee users."""
    db_file = tmp_path / "test_learning.db"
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
            full_name="HR Manager",
            email="hr@seaguide.local",
            hashed_password=hash_password("Password123!"),
            role=UserRole.HR,
        )
        admin_user = User(
            full_name="Admin User",
            email="admin@seaguide.local",
            hashed_password=hash_password("Password123!"),
            role=UserRole.ADMIN,
        )
        emp1 = User(
            full_name="Employee One",
            email="emp1@seaguide.local",
            hashed_password=hash_password("Password123!"),
            role=UserRole.EMPLOYEE,
        )
        emp2 = User(
            full_name="Employee Two",
            email="emp2@seaguide.local",
            hashed_password=hash_password("Password123!"),
            role=UserRole.EMPLOYEE,
        )
        db.add_all([hr_user, admin_user, emp1, emp2])
        db.commit()
        for u in (hr_user, admin_user, emp1, emp2):
            db.refresh(u)

        tokens = {
            "hr": create_access_token(str(hr_user.id), hr_user.role.value),
            "admin": create_access_token(str(admin_user.id), admin_user.role.value),
            "emp1": create_access_token(str(emp1.id), emp1.role.value),
            "emp2": create_access_token(str(emp2.id), emp2.role.value),
        }
        ids = {
            "hr": hr_user.id,
            "admin": admin_user.id,
            "emp1": emp1.id,
            "emp2": emp2.id,
        }

    try:
        with TestClient(app) as client:
            yield client, tokens, ids
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def _sample_module_payload(passing_score: int = 70, allow_retakes: bool = True, is_public: bool = False):
    return {
        "title": "Security & Onboarding 101",
        "description": "Essential onboarding module covering company policies and tooling.",
        "learning_objectives": ["Understand security basics", "Set up dev workstation"],
        "passing_score": passing_score,
        "is_published": True,
        "is_public_to_all": is_public,
        "theory_title": "Security Principles",
        "theory_content": "Never commit secrets or share credentials.",
        "hands_on_title": "Workstation Checklist",
        "hands_on_content": "Configure MFA and verify local environment.",
        "quiz": {
            "title": "Onboarding Assessment",
            "allow_retakes": allow_retakes,
            "questions": [
                {
                    "question_text": "Where should secrets be stored?",
                    "explanation": "Use environment variables, never source code.",
                    "order_index": 1,
                    "options": [
                        {"option_text": "In environment variables", "is_correct": True},
                        {"option_text": "In README.md", "is_correct": False},
                    ],
                },
                {
                    "question_text": "What is the default passing score?",
                    "explanation": "The default passing threshold is 70%.",
                    "order_index": 2,
                    "options": [
                        {"option_text": "70%", "is_correct": True},
                        {"option_text": "10%", "is_correct": False},
                    ],
                },
            ],
        },
    }


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_hr_and_admin_can_create_and_edit_module_employee_forbidden(learning_env):
    client, tokens, _ = learning_env

    # Employee cannot create module
    emp_res = client.post(
        "/api/learning/modules",
        json=_sample_module_payload(),
        headers=_auth(tokens["emp1"]),
    )
    assert emp_res.status_code == 403

    # HR creates module
    hr_res = client.post(
        "/api/learning/modules",
        json=_sample_module_payload(),
        headers=_auth(tokens["hr"]),
    )
    assert hr_res.status_code == 201
    mod_id = hr_res.json()["id"]
    assert hr_res.json()["passing_score"] == 70
    assert len(hr_res.json()["stages"]) == 2
    assert len(hr_res.json()["quiz"]["questions"]) == 2

    # Admin updates module passing score
    upd_res = client.put(
        f"/api/learning/modules/{mod_id}",
        json={"passing_score": 80, "title": "Security & Onboarding Updated"},
        headers=_auth(tokens["admin"]),
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["passing_score"] == 80
    assert upd_res.json()["title"] == "Security & Onboarding Updated"


def test_module_assignment_and_employee_access_isolation(learning_env):
    client, tokens, ids = learning_env

    mod = client.post(
        "/api/learning/modules",
        json=_sample_module_payload(is_public=False),
        headers=_auth(tokens["hr"]),
    ).json()
    mod_id = mod["id"]

    # Employee cannot assign
    assert (
        client.post(
            f"/api/learning/modules/{mod_id}/assign",
            json={"employee_ids": [ids["emp1"]]},
            headers=_auth(tokens["emp1"]),
        ).status_code
        == 403
    )

    # HR assigns to emp1 only
    assign_res = client.post(
        f"/api/learning/modules/{mod_id}/assign",
        json={"employee_ids": [ids["emp1"]]},
        headers=_auth(tokens["hr"]),
    )
    assert assign_res.status_code == 200

    # emp1 can access
    assert client.get(f"/api/learning/modules/{mod_id}", headers=_auth(tokens["emp1"])).status_code == 200
    # emp2 cannot access unassigned private module
    assert client.get(f"/api/learning/modules/{mod_id}", headers=_auth(tokens["emp2"])).status_code == 403
    assert len(client.get("/api/learning/modules/assigned", headers=_auth(tokens["emp2"])).json()) == 0


def test_sequential_workflow_quiz_scoring_retakes_and_completion(learning_env):
    client, tokens, ids = learning_env

    mod = client.post(
        "/api/learning/modules",
        json=_sample_module_payload(passing_score=70, allow_retakes=True),
        headers=_auth(tokens["hr"]),
    ).json()
    mod_id = mod["id"]

    client.post(
        f"/api/learning/modules/{mod_id}/assign",
        json={"employee_ids": [ids["emp1"]]},
        headers=_auth(tokens["hr"]),
    )

    # Hands-on and Quiz are locked before Theory
    assert client.get(f"/api/learning/modules/{mod_id}/hands-on", headers=_auth(tokens["emp1"])).status_code == 403
    assert client.get(f"/api/learning/modules/{mod_id}/quiz", headers=_auth(tokens["emp1"])).status_code == 403

    # Step 1: Fetch & complete Theory
    theory_res = client.get(f"/api/learning/modules/{mod_id}/theory", headers=_auth(tokens["emp1"]))
    assert theory_res.status_code == 200
    complete_theory = client.post(
        f"/api/learning/modules/{mod_id}/stages/theory/complete",
        headers=_auth(tokens["emp1"]),
    )
    assert complete_theory.status_code == 200
    assert complete_theory.json()["theory_completed"] is True

    # Quiz still locked until Hands-on is completed
    assert client.get(f"/api/learning/modules/{mod_id}/quiz", headers=_auth(tokens["emp1"])).status_code == 403

    # Step 2: Fetch & complete Hands-on
    hands_on_res = client.get(f"/api/learning/modules/{mod_id}/hands-on", headers=_auth(tokens["emp1"]))
    assert hands_on_res.status_code == 200
    complete_ho = client.post(
        f"/api/learning/modules/{mod_id}/stages/hands_on/complete",
        headers=_auth(tokens["emp1"]),
    )
    assert complete_ho.status_code == 200
    assert complete_ho.json()["hands_on_completed"] is True

    # Step 3: Fetch Quiz (ensure is_correct is never exposed)
    quiz_res = client.get(f"/api/learning/modules/{mod_id}/quiz", headers=_auth(tokens["emp1"]))
    assert quiz_res.status_code == 200
    quiz_data = quiz_res.json()
    for q in quiz_data["questions"]:
        for opt in q["options"]:
            assert "is_correct" not in opt

    # Attempt 1: 1/2 correct (50% < 70%) -> fail, module not completed
    hr_quiz = mod["quiz"]
    q1 = hr_quiz["questions"][0]
    q2 = hr_quiz["questions"][1]
    q1_correct = next(o["id"] for o in q1["options"] if o["is_correct"])
    q2_wrong = next(o["id"] for o in q2["options"] if not o["is_correct"])
    q2_correct = next(o["id"] for o in q2["options"] if o["is_correct"])

    fail_submit = client.post(
        f"/api/learning/modules/{mod_id}/quiz/submit",
        json={
            "answers": [
                {"question_id": q1["id"], "selected_option_id": q1_correct},
                {"question_id": q2["id"], "selected_option_id": q2_wrong},
            ]
        },
        headers=_auth(tokens["emp1"]),
    )
    assert fail_submit.status_code == 200
    assert fail_submit.json()["score"] == 50
    assert fail_submit.json()["passed"] is False
    assert fail_submit.json()["module_completed"] is False

    # Attempt 2 (Retake): 2/2 correct (100% >= 70%) -> pass, module completed
    pass_submit = client.post(
        f"/api/learning/modules/{mod_id}/quiz/submit",
        json={
            "answers": [
                {"question_id": q1["id"], "selected_option_id": q1_correct},
                {"question_id": q2["id"], "selected_option_id": q2_correct},
            ]
        },
        headers=_auth(tokens["emp1"]),
    )
    assert pass_submit.status_code == 200
    assert pass_submit.json()["score"] == 100
    assert pass_submit.json()["passed"] is True
    assert pass_submit.json()["module_completed"] is True

    # Progress overview shows 1 completed
    overview = client.get("/api/learning/progress", headers=_auth(tokens["emp1"])).json()
    assert overview["total_modules"] == 1
    assert overview["completed_modules"] == 1
    assert overview["pending_modules"] == 0

    # HR report reflects emp1 completion and attempts
    reports = client.get("/api/learning/hr/reports", headers=_auth(tokens["hr"])).json()
    assert len(reports) == 1
    assert reports[0]["employee_id"] == ids["emp1"]
    assert reports[0]["best_score"] == 100
    assert reports[0]["attempts_count"] == 2
    assert reports[0]["is_completed"] is True


def test_quiz_retake_disabled_blocks_second_attempt(learning_env):
    client, tokens, ids = learning_env

    mod = client.post(
        "/api/learning/modules",
        json=_sample_module_payload(passing_score=70, allow_retakes=False),
        headers=_auth(tokens["hr"]),
    ).json()
    mod_id = mod["id"]

    client.post(
        f"/api/learning/modules/{mod_id}/assign",
        json={"employee_ids": [ids["emp1"]]},
        headers=_auth(tokens["hr"]),
    )
    client.post(f"/api/learning/modules/{mod_id}/stages/theory/complete", headers=_auth(tokens["emp1"]))
    client.post(f"/api/learning/modules/{mod_id}/stages/hands_on/complete", headers=_auth(tokens["emp1"]))

    q1 = mod["quiz"]["questions"][0]
    q2 = mod["quiz"]["questions"][1]
    answers = [
        {"question_id": q1["id"], "selected_option_id": q1["options"][0]["id"]},
        {"question_id": q2["id"], "selected_option_id": q2["options"][0]["id"]},
    ]
    assert client.post(
        f"/api/learning/modules/{mod_id}/quiz/submit",
        json={"answers": answers},
        headers=_auth(tokens["emp1"]),
    ).status_code == 200

    second = client.post(
        f"/api/learning/modules/{mod_id}/quiz/submit",
        json={"answers": answers},
        headers=_auth(tokens["emp1"]),
    )
    assert second.status_code == 403


def test_hr_and_admin_can_view_individual_employee_quiz_results_and_attempt_details(learning_env):
    client, tokens, ids = learning_env

    mod = client.post(
        "/api/learning/modules",
        json=_sample_module_payload(passing_score=70, allow_retakes=True),
        headers=_auth(tokens["hr"]),
    ).json()
    mod_id = mod["id"]

    client.post(
        f"/api/learning/modules/{mod_id}/assign",
        json={"employee_ids": [ids["emp1"]]},
        headers=_auth(tokens["hr"]),
    )
    client.post(f"/api/learning/modules/{mod_id}/stages/theory/complete", headers=_auth(tokens["emp1"]))
    client.post(f"/api/learning/modules/{mod_id}/stages/hands_on/complete", headers=_auth(tokens["emp1"]))

    q1 = mod["quiz"]["questions"][0]
    q2 = mod["quiz"]["questions"][1]
    q1_correct = next(o["id"] for o in q1["options"] if o["is_correct"])
    q2_wrong = next(o["id"] for o in q2["options"] if not o["is_correct"])

    submit_res = client.post(
        f"/api/learning/modules/{mod_id}/quiz/submit",
        json={
            "answers": [
                {"question_id": q1["id"], "selected_option_id": q1_correct},
                {"question_id": q2["id"], "selected_option_id": q2_wrong},
            ]
        },
        headers=_auth(tokens["emp1"]),
    )
    assert submit_res.status_code == 200
    attempt_id = submit_res.json()["id"]

    # 1. HR can view employee results
    hr_results = client.get(
        f"/api/learning/hr/employees/{ids['emp1']}/results",
        headers=_auth(tokens["hr"]),
    )
    assert hr_results.status_code == 200
    body = hr_results.json()
    assert body["employee"]["id"] == ids["emp1"]
    assert "hashed_password" not in body["employee"]
    assert len(body["modules"]) == 1
    assert body["modules"][0]["attempts_count"] == 1
    assert body["modules"][0]["best_score"] == 50

    # 2. Admin can view module attempts and question-wise attempt details
    admin_attempts = client.get(
        f"/api/learning/hr/employees/{ids['emp1']}/modules/{mod_id}/attempts",
        headers=_auth(tokens["admin"]),
    )
    assert admin_attempts.status_code == 200
    assert len(admin_attempts.json()["attempts"]) == 1

    attempt_detail = client.get(
        f"/api/learning/hr/employees/{ids['emp1']}/attempts/{attempt_id}",
        headers=_auth(tokens["admin"]),
    )
    assert attempt_detail.status_code == 200
    detail_json = attempt_detail.json()
    assert detail_json["score"] == 50
    assert detail_json["passed"] is False
    assert len(detail_json["answers"]) == 2
    ans_by_q = {a["question_id"]: a for a in detail_json["answers"]}
    assert ans_by_q[q1["id"]]["is_correct"] is True
    assert ans_by_q[q2["id"]]["is_correct"] is False
    assert ans_by_q[q2["id"]]["correct_option_text"] == "70%"
    assert ans_by_q[q2["id"]]["explanation"] == "The default passing threshold is 70%."

    # 3. Employee receives 403 Forbidden on all HR result endpoints
    for url in (
        f"/api/learning/hr/employees/{ids['emp1']}/results",
        f"/api/learning/hr/employees/{ids['emp1']}/modules/{mod_id}/attempts",
        f"/api/learning/hr/employees/{ids['emp1']}/attempts/{attempt_id}",
    ):
        assert client.get(url, headers=_auth(tokens["emp1"])).status_code == 403
        assert client.get(url, headers=_auth(tokens["emp2"])).status_code == 403

    # 4. emp2 cannot view emp1's results through employee endpoint
    assert (
        client.get(
            f"/api/learning/modules/{mod_id}/quiz/results",
            headers=_auth(tokens["emp2"]),
        ).status_code
        == 403
    )

    # 5. Invalid / mismatched IDs handled safely with 404
    assert (
        client.get("/api/learning/hr/employees/99999/results", headers=_auth(tokens["hr"])).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/learning/hr/employees/{ids['emp2']}/modules/{mod_id}/attempts",
            headers=_auth(tokens["hr"]),
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/learning/hr/employees/{ids['emp1']}/modules/99999/attempts",
            headers=_auth(tokens["hr"]),
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/learning/hr/employees/{ids['emp2']}/attempts/{attempt_id}",
            headers=_auth(tokens["hr"]),
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/learning/hr/employees/{ids['emp1']}/attempts/99999",
            headers=_auth(tokens["hr"]),
        ).status_code
        == 404
    )
