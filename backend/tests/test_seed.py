import pytest
from starlette.testclient import TestClient
from app.main import app
from app.db.session import SessionLocal
from app.db.init_db import init_db
from app.models.role import Role
from app.models.user import User

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_seed():
    """Initializes and seeds database fixtures before tests run."""
    db = SessionLocal()
    init_db(db)
    db.close()


def test_seed_roles_exist():
    """Verify all 4 core roles were seeded."""
    db = SessionLocal()
    try:
        roles = db.query(Role).all()
        role_names = [r.name for r in roles]
        assert "ADMIN" in role_names
        assert "TEACHER" in role_names
        assert "STUDENT" in role_names
        assert "PARENT" in role_names
    finally:
        db.close()


def test_seed_users_exist():
    """Verify default seeded user accounts exist in database."""
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.email == "admin@nexora.internal").first()
        teacher = db.query(User).filter(User.email == "teacher@nexora.internal").first()
        student = db.query(User).filter(User.email == "student@nexora.internal").first()
        parent = db.query(User).filter(User.email == "parent@nexora.internal").first()

        assert admin is not None
        assert admin.role.name == "ADMIN"

        assert teacher is not None
        assert teacher.role.name == "TEACHER"

        assert student is not None
        assert student.role.name == "STUDENT"

        assert parent is not None
        assert parent.role.name == "PARENT"
    finally:
        db.close()


def test_admin_seed_login():
    """Verify default admin can authenticate via login endpoint."""
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "admin@nexora.internal", "password": "AdminPassword123!"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_student_seed_login():
    """Verify default student can authenticate via login endpoint."""
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "student@nexora.internal", "password": "StudentPassword123!"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
