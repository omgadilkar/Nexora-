import pytest
from starlette.testclient import TestClient
from app.main import app
from app.db.session import SessionLocal
from app.db.init_db import init_db
from app.models.academics import AcademicYear, SchoolClass, Section
from app.models.user import User
from app.core.security import create_access_token

client = TestClient(app)


@pytest.fixture(scope="module")
def auth_headers():
    """Initialize database seed users and return Admin/Student authorization headers."""
    db = SessionLocal()
    init_db(db)

    admin = db.query(User).filter(User.email == "admin@nexora.internal").first()
    student = db.query(User).filter(User.email == "student@nexora.internal").first()

    admin_token = create_access_token(subject=admin.id, role="ADMIN")
    student_token = create_access_token(subject=student.id, role="STUDENT")

    # Clean up previous test academic records if re-run locally
    db.query(Section).filter(Section.name == "A-TEST").delete()
    db.query(SchoolClass).filter(SchoolClass.name == "Grade 10 Test").delete()
    db.query(AcademicYear).filter(AcademicYear.name == "2026-2027-TEST").delete()
    db.commit()
    db.close()

    return {
        "admin": {"Authorization": f"Bearer {admin_token}"},
        "student": {"Authorization": f"Bearer {student_token}"},
    }


def test_student_cannot_create_academic_year(auth_headers):
    """Verify RBAC blocks non-admin users from creating academic years."""
    response = client.post(
        "/api/v1/academics/academic-years",
        headers=auth_headers["student"],
        json={
            "name": "2026-2027-TEST",
            "start_date": "2026-04-01",
            "end_date": "2027-03-31",
            "is_current": True,
        },
    )
    assert response.status_code == 403


def test_create_academic_hierarchy(auth_headers):
    """Verify Admin can create AcademicYear -> SchoolClass -> Section and filter queries."""
    # 1. Create Academic Year
    year_res = client.post(
        "/api/v1/academics/academic-years",
        headers=auth_headers["admin"],
        json={
            "name": "2026-2027-TEST",
            "start_date": "2026-04-01",
            "end_date": "2027-03-31",
            "is_current": True,
        },
    )
    assert year_res.status_code == 201
    year_data = year_res.json()
    year_id = year_data["id"]
    assert year_data["is_current"] is True

    # 2. Create Class linked to Academic Year
    class_res = client.post(
        "/api/v1/academics/classes",
        headers=auth_headers["admin"],
        json={
            "academic_year_id": year_id,
            "name": "Grade 10 Test",
            "numerical_level": 10,
        },
    )
    assert class_res.status_code == 201
    class_id = class_res.json()["id"]

    # 3. Duplicate class in same academic year should fail
    dup_class = client.post(
        "/api/v1/academics/classes",
        headers=auth_headers["admin"],
        json={
            "academic_year_id": year_id,
            "name": "Grade 10 Test",
            "numerical_level": 10,
        },
    )
    assert dup_class.status_code == 400

    # 4. Create Section linked to Class
    sec_res = client.post(
        "/api/v1/academics/sections",
        headers=auth_headers["admin"],
        json={
            "class_id": class_id,
            "name": "A-TEST",
            "room_number": "Room 204",
        },
    )
    assert sec_res.status_code == 201
    assert sec_res.json()["room_number"] == "Room 204"

    # 5. Student can read classes and sections
    list_classes = client.get(
        f"/api/v1/academics/classes?academic_year_id={year_id}",
        headers=auth_headers["student"],
    )
    assert list_classes.status_code == 200
    assert any(c["id"] == class_id for c in list_classes.json())

    list_sections = client.get(
        f"/api/v1/academics/sections?class_id={class_id}",
        headers=auth_headers["student"],
    )
    assert list_sections.status_code == 200
    assert len(list_sections.json()) == 1
    assert list_sections.json()[0]["name"] == "A-TEST"


def test_invalid_academic_year_dates(auth_headers):
    """Verify Pydantic rejects end_date before start_date."""
    res = client.post(
        "/api/v1/academics/academic-years",
        headers=auth_headers["admin"],
        json={
            "name": "2028-INVALID",
            "start_date": "2028-05-01",
            "end_date": "2028-01-01",
            "is_current": False,
        },
    )
    assert res.status_code == 422
