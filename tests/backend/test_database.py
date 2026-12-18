import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

# Ensure backend/ is importable when pytest runs from project root
BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db import session as db_session  # noqa: E402
from app.db.init_db import init_db  # noqa: E402
from app.db.session import create_db_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.employee import Employee  # noqa: E402
from app.schemas.employee import EmployeeCreate, EmployeeRead  # noqa: E402


@pytest.fixture()
def test_db(tmp_path: Path):
    """Provide an isolated temporary SQLite engine and session factory per test."""
    db_file = tmp_path / "test_seaguide.db"
    test_engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    TestSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
        class_=Session,
    )
    init_db(target_engine=test_engine)
    try:
        yield test_engine, TestSessionLocal
    finally:
        test_engine.dispose()


def test_database_connection_succeeds(test_db):
    test_engine, _ = test_db
    with test_engine.connect() as conn:
        result = conn.execute(text("SELECT 1")).scalar_one()
    assert result == 1


def test_tables_created_and_idempotent(test_db):
    test_engine, _ = test_db
    inspector = inspect(test_engine)
    assert "employees" in inspector.get_table_names()

    # Calling init_db again should not fail or duplicate tables
    init_db(target_engine=test_engine)
    assert inspect(test_engine).get_table_names().count("employees") == 1


def test_employee_table_expected_columns(test_db):
    test_engine, _ = test_db
    columns = {col["name"] for col in inspect(test_engine).get_columns("employees")}
    expected = {
        "id",
        "employee_id",
        "full_name",
        "email",
        "department",
        "is_active",
        "created_at",
    }
    assert expected.issubset(columns)


def test_insert_and_retrieve_employee(test_db):
    _, TestSessionLocal = test_db
    payload = EmployeeCreate(
        employee_id="EMP-001",
        full_name="Ada Lovelace",
        email="ada@seaguide.local",
        department="Engineering",
    )

    with TestSessionLocal() as db:
        employee = Employee(**payload.model_dump())
        db.add(employee)
        db.commit()
        db.refresh(employee)

        fetched = db.query(Employee).filter(Employee.employee_id == "EMP-001").one()
        serialized = EmployeeRead.model_validate(fetched)

    assert serialized.id is not None
    assert serialized.employee_id == "EMP-001"
    assert serialized.full_name == "Ada Lovelace"
    assert serialized.email == "ada@seaguide.local"
    assert serialized.department == "Engineering"
    assert serialized.is_active is True
    assert serialized.created_at is not None


def test_unique_employee_id_and_email_constraints(test_db):
    _, TestSessionLocal = test_db

    with TestSessionLocal() as db:
        db.add(
            Employee(
                employee_id="EMP-100",
                full_name="Grace Hopper",
                email="grace@seaguide.local",
                department="Engineering",
            )
        )
        db.commit()

        # Duplicate employee_id
        db.add(
            Employee(
                employee_id="EMP-100",
                full_name="Other Person",
                email="other@seaguide.local",
                department="Product",
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        # Duplicate email
        db.add(
            Employee(
                employee_id="EMP-101",
                full_name="Other Person",
                email="grace@seaguide.local",
                department="Product",
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_get_db_dependency_closes_session(monkeypatch, test_db):
    _, TestSessionLocal = test_db
    closed = {"value": False}

    class TrackedSession(Session):
        def close(self):
            closed["value"] = True
            super().close()

    TrackedSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_db[0],
        class_=TrackedSession,
    )
    monkeypatch.setattr(db_session, "SessionLocal", TrackedSessionLocal)

    gen = get_db()
    session = next(gen)
    assert isinstance(session, Session)
    assert closed["value"] is False

    with pytest.raises(StopIteration):
        next(gen)
    assert closed["value"] is True


def test_root_endpoint_works_with_lifespan(monkeypatch, test_db):
    test_engine, _ = test_db
    # Point app startup init_db to the temporary test engine so dev DB is untouched
    monkeypatch.setattr("app.main.init_db", lambda: init_db(target_engine=test_engine))

    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to SeaGuide Backend!",
        "status": "Running successfully",
    }
