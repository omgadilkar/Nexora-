from datetime import date
import pytest
from starlette.testclient import TestClient
from app.main import app
from app.db.session import SessionLocal
from app.db.init_db import init_db
from app.models.academics import SchoolClass, Section, Subject
from app.models.operations import AttendanceRecord, AttendanceSession, TimetableSlot
from app.models.profiles import StaffProfile, StudentProfile
from app.models.user import User
from app.core.security import create_access_token

client = TestClient(app)


@pytest.fixture(scope="module")
def week4_context():
    """Prepare seeded teacher, student, class, section, and subject for Week 4 tests."""
    db = SessionLocal()
    init_db(db)

    admin = db.query(User).filter(User.email == "admin@nexora.internal").first()
    teacher = db.query(User).filter(User.email == "teacher@nexora.internal").first()
    student = db.query(User).filter(User.email == "student@nexora.internal").first()

    school_class = db.query(SchoolClass).filter(SchoolClass.name == "Grade 10").first()
    section = db.query(Section).filter(Section.class_id == school_class.id, Section.name == "A").first()
    subject = db.query(Subject).filter(Subject.class_id == school_class.id, Subject.code == "PHY-101").first()
    staff_profile = db.query(StaffProfile).filter(StaffProfile.user_id == teacher.id).first()
    student_profile = db.query(StudentProfile).filter(StudentProfile.user_id == student.id).first()

    # Clean up previous test-created timetable/attendance entries for repeatability
    db.query(TimetableSlot).filter(
        TimetableSlot.section_id == section.id,
        TimetableSlot.day_of_week == "TUESDAY",
    ).delete()
    sessions = (
        db.query(AttendanceSession)
        .filter(
            AttendanceSession.section_id == section.id,
            AttendanceSession.date >= date(2026, 12, 1),
        )
        .all()
    )
    for s in sessions:
        db.delete(s)
    db.commit()

    ctx = {
        "admin": {"Authorization": f"Bearer {create_access_token(admin.id, 'ADMIN')}"},
        "teacher": {"Authorization": f"Bearer {create_access_token(teacher.id, 'TEACHER')}"},
        "student": {"Authorization": f"Bearer {create_access_token(student.id, 'STUDENT')}"},
        "section_id": section.id,
        "subject_id": subject.id,
        "staff_id": staff_profile.id,
        "student_id": student_profile.id,
    }
    db.close()
    return ctx


def test_timetable_creation_and_conflict_detection(week4_context):
    """Verify Days 16-17: Timetable slot creation, conflict guard, and queries."""
    # 1. Student cannot create timetable slots
    forbidden = client.post(
        "/api/v1/timetable/",
        headers=week4_context["student"],
        json={
            "section_id": week4_context["section_id"],
            "subject_id": week4_context["subject_id"],
            "staff_id": week4_context["staff_id"],
            "day_of_week": "TUESDAY",
            "start_time": "10:00:00",
            "end_time": "11:00:00",
            "room_number": "Room 201",
        },
    )
    assert forbidden.status_code == 403

    # 2. Admin creates Tuesday 10:00-11:00 slot
    res = client.post(
        "/api/v1/timetable/",
        headers=week4_context["admin"],
        json={
            "section_id": week4_context["section_id"],
            "subject_id": week4_context["subject_id"],
            "staff_id": week4_context["staff_id"],
            "day_of_week": "TUESDAY",
            "start_time": "10:00:00",
            "end_time": "11:00:00",
            "room_number": "Room 201",
        },
    )
    assert res.status_code == 201
    slot_id = res.json()["id"]

    # 3. Overlapping slot in same section (10:30-11:30) should fail
    conflict = client.post(
        "/api/v1/timetable/",
        headers=week4_context["admin"],
        json={
            "section_id": week4_context["section_id"],
            "subject_id": week4_context["subject_id"],
            "staff_id": week4_context["staff_id"],
            "day_of_week": "TUESDAY",
            "start_time": "10:30:00",
            "end_time": "11:30:00",
            "room_number": "Room 202",
        },
    )
    assert conflict.status_code == 400
    assert "overlapping" in conflict.json()["detail"].lower()

    # 4. Student can view section timetable; teacher can view teacher timetable
    sec_tt = client.get(
        f"/api/v1/timetable/section/{week4_context['section_id']}",
        headers=week4_context["student"],
    )
    assert sec_tt.status_code == 200
    assert any(s["id"] == slot_id for s in sec_tt.json())

    teach_tt = client.get(
        f"/api/v1/timetable/teacher/{week4_context['staff_id']}",
        headers=week4_context["teacher"],
    )
    assert teach_tt.status_code == 200
    assert len(teach_tt.json()) >= 1


def test_attendance_marking_summary_and_at_risk(week4_context):
    """Verify Days 18-20: Batch attendance, duplicate prevention, percentage & <75% alerts."""
    # 1. Teacher marks Period 1 PRESENT on 2026-12-10
    mark1 = client.post(
        "/api/v1/attendance/mark",
        headers=week4_context["teacher"],
        json={
            "section_id": week4_context["section_id"],
            "date": "2026-12-10",
            "period_number": 1,
            "records": [
                {"student_id": week4_context["student_id"], "status": "PRESENT"}
            ],
        },
    )
    assert mark1.status_code == 201

    # 2. Duplicate attendance session for same section + date + period should fail
    dup = client.post(
        "/api/v1/attendance/mark",
        headers=week4_context["teacher"],
        json={
            "section_id": week4_context["section_id"],
            "date": "2026-12-10",
            "period_number": 1,
            "records": [
                {"student_id": week4_context["student_id"], "status": "ABSENT"}
            ],
        },
    )
    assert dup.status_code == 400

    # 3. Mark two more sessions ABSENT so attendance drops to 33.33% (<75%)
    for d in ["2026-12-11", "2026-12-12"]:
        r = client.post(
            "/api/v1/attendance/mark",
            headers=week4_context["teacher"],
            json={
                "section_id": week4_context["section_id"],
                "date": d,
                "period_number": 1,
                "records": [
                    {
                        "student_id": week4_context["student_id"],
                        "status": "ABSENT",
                        "remarks": "Unexcused absence",
                    }
                ],
            },
        )
        assert r.status_code == 201

    # 4. Student checks own attendance summary (1/3 = 33.33%, is_at_risk = True)
    summary = client.get(
        f"/api/v1/attendance/student-summary/{week4_context['student_id']}",
        headers=week4_context["student"],
    )
    assert summary.status_code == 200
    data = summary.json()
    assert data["total_sessions"] == 3
    assert data["present_count"] == 1
    assert data["absent_count"] == 2
    assert data["attendance_percentage"] == 33.33
    assert data["is_at_risk"] is True

    # 5. Teacher queries /at-risk endpoint (<75%)
    at_risk_res = client.get(
        f"/api/v1/attendance/at-risk?section_id={week4_context['section_id']}",
        headers=week4_context["teacher"],
    )
    assert at_risk_res.status_code == 200
    at_risk_list = at_risk_res.json()
    assert any(item["student_id"] == week4_context["student_id"] for item in at_risk_list)

    # 6. Student is forbidden from viewing global /at-risk list
    forbidden_risk = client.get(
        "/api/v1/attendance/at-risk", headers=week4_context["student"]
    )
    assert forbidden_risk.status_code == 403
