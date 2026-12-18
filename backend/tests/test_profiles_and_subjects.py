import pytest
from starlette.testclient import TestClient
from app.main import app
from app.db.session import SessionLocal
from app.db.init_db import init_db
from app.models.academics import SchoolClass, Section, Subject, TeacherAllocation
from app.models.profiles import StaffProfile, StudentProfile
from app.models.user import User
from app.core.security import create_access_token

client = TestClient(app)


@pytest.fixture(scope="module")
def week3_context():
    """Ensure seed data exists and provide Admin, Teacher, and Student auth headers."""
    db = SessionLocal()
    init_db(db)

    admin = db.query(User).filter(User.email == "admin@nexora.internal").first()
    teacher = db.query(User).filter(User.email == "teacher@nexora.internal").first()
    student = db.query(User).filter(User.email == "student@nexora.internal").first()

    # Clean up previous test-created records so test suite is repeatable
    for email in ["new.student@nexora.internal", "new.teacher@nexora.internal"]:
        u = db.query(User).filter(User.email == email).first()
        if u:
            db.query(TeacherAllocation).filter(
                TeacherAllocation.staff_id.in_(
                    db.query(StaffProfile.id).filter(StaffProfile.user_id == u.id)
                )
            ).delete(synchronize_session=False)
            db.query(StudentProfile).filter(StudentProfile.user_id == u.id).delete()
            db.query(StaffProfile).filter(StaffProfile.user_id == u.id).delete()
            db.delete(u)
    db.query(Subject).filter(Subject.code == "CHEM-101").delete()
    db.commit()

    school_class = db.query(SchoolClass).filter(SchoolClass.name == "Grade 10").first()
    section = db.query(Section).filter(Section.class_id == school_class.id, Section.name == "A").first()

    res = {
        "admin": {"Authorization": f"Bearer {create_access_token(admin.id, 'ADMIN')}"},
        "teacher": {"Authorization": f"Bearer {create_access_token(teacher.id, 'TEACHER')}"},
        "student": {"Authorization": f"Bearer {create_access_token(student.id, 'STUDENT')}"},
        "class_id": school_class.id,
        "section_id": section.id,
        "seeded_student_id": db.query(StudentProfile)
        .filter(StudentProfile.user_id == student.id)
        .first()
        .id,
    }
    db.close()
    return res


def test_create_subject_and_teacher_allocation(week3_context):
    """Verify Day 12: Subject creation and teacher-subject-section allocation."""
    # 1. Create subject as Admin
    subj_res = client.post(
        "/api/v1/academics/subjects",
        headers=week3_context["admin"],
        json={
            "class_id": week3_context["class_id"],
            "name": "Chemistry",
            "code": "chem-101",
        },
    )
    assert subj_res.status_code == 201
    subj = subj_res.json()
    assert subj["code"] == "CHEM-101"

    # 2. Onboard new staff member (Day 15)
    staff_res = client.post(
        "/api/v1/staff/",
        headers=week3_context["admin"],
        json={
            "email": "new.teacher@nexora.internal",
            "password": "TeachPass123!",
            "first_name": "Elena",
            "last_name": "Rostova",
            "phone_number": "+1-555-0205",
            "employee_code": "emp-2026",
            "department": "Chemistry",
            "qualification": "Ph.D. Organic Chemistry",
            "date_of_joining": "2026-08-01",
        },
    )
    assert staff_res.status_code == 201
    staff_data = staff_res.json()
    assert staff_data["employee_code"] == "EMP-2026"
    assert staff_data["user"]["email"] == "new.teacher@nexora.internal"

    # 3. Allocate new teacher to Chemistry in Section A
    alloc_res = client.post(
        "/api/v1/academics/allocations",
        headers=week3_context["admin"],
        json={
            "staff_id": staff_data["id"],
            "subject_id": subj["id"],
            "section_id": week3_context["section_id"],
        },
    )
    assert alloc_res.status_code == 201
    assert alloc_res.json()["staff_id"] == staff_data["id"]


def test_student_lifecycle_search_and_rbac(week3_context):
    """Verify Days 13-14: Student enrollment, search, pagination, and RBAC."""
    # 1. Student cannot enroll another student
    forbidden = client.post(
        "/api/v1/students/",
        headers=week3_context["student"],
        json={
            "email": "new.student@nexora.internal",
            "password": "Pass12345!",
            "first_name": "Sophia",
            "last_name": "Chen",
            "section_id": week3_context["section_id"],
            "enrollment_number": "NEX-2026-999",
            "date_of_birth": "2011-09-12",
            "gender": "FEMALE",
            "guardian_name": "Wei Chen",
            "guardian_phone": "+1-555-0999",
        },
    )
    assert forbidden.status_code == 403

    # 2. Admin enrolls student
    create_res = client.post(
        "/api/v1/students/",
        headers=week3_context["admin"],
        json={
            "email": "new.student@nexora.internal",
            "password": "Pass12345!",
            "first_name": "Sophia",
            "last_name": "Chen",
            "section_id": week3_context["section_id"],
            "enrollment_number": "nex-2026-002",
            "date_of_birth": "2011-09-12",
            "gender": "FEMALE",
            "guardian_name": "Wei Chen",
            "guardian_phone": "+1-555-0999",
            "address": "742 Evergreen Terrace",
        },
    )
    assert create_res.status_code == 201
    student = create_res.json()
    assert student["enrollment_number"] == "NEX-2026-002"
    assert student["user"]["first_name"] == "Sophia"

    # 3. Teacher can search students by name
    search_res = client.get(
        "/api/v1/students/?search=Sophia",
        headers=week3_context["teacher"],
    )
    assert search_res.status_code == 200
    data = search_res.json()
    assert data["total"] >= 1
    assert data["items"][0]["user"]["first_name"] == "Sophia"

    # 4. Student cannot list all students, but can view own profile
    list_forbidden = client.get("/api/v1/students/", headers=week3_context["student"])
    assert list_forbidden.status_code == 403

    own_profile = client.get(
        f"/api/v1/students/{week3_context['seeded_student_id']}",
        headers=week3_context["student"],
    )
    assert own_profile.status_code == 200
    assert own_profile.json()["enrollment_number"] == "NEX-2026-001"

    other_profile = client.get(
        f"/api/v1/students/{student['id']}",
        headers=week3_context["student"],
    )
    assert other_profile.status_code == 403

    # 5. Admin updates and soft-deactivates student
    patch_res = client.patch(
        f"/api/v1/students/{student['id']}",
        headers=week3_context["admin"],
        json={"guardian_phone": "+1-555-8888"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["guardian_phone"] == "+1-555-8888"

    del_res = client.delete(
        f"/api/v1/students/{student['id']}",
        headers=week3_context["admin"],
    )
    assert del_res.status_code == 200


def test_staff_search_and_filter(week3_context):
    """Verify Day 15: Staff directory search and department filtering."""
    res = client.get(
        "/api/v1/staff/?department=Science",
        headers=week3_context["teacher"],
    )
    assert res.status_code == 200
    data = res.json()
    assert data["total"] >= 1
    assert any(s["employee_code"] == "EMP-1001" for s in data["items"])
