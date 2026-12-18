from datetime import date
import pytest
from starlette.testclient import TestClient
from app.main import app
from app.db.session import SessionLocal
from app.db.init_db import init_db
from app.models.academics import AcademicYear, SchoolClass, Subject
from app.models.exams import ExamResult, ExamSchedule, Examination
from app.models.fees import FeePayment, FeeStructure, StudentFee
from app.models.profiles import StudentProfile
from app.models.user import User
from app.core.security import create_access_token

client = TestClient(app)


@pytest.fixture(scope="module")
def week5_context():
    """Prepare seeded data and clean previous Week 5 test records."""
    db = SessionLocal()
    init_db(db)

    admin = db.query(User).filter(User.email == "admin@nexora.internal").first()
    teacher = db.query(User).filter(User.email == "teacher@nexora.internal").first()
    student = db.query(User).filter(User.email == "student@nexora.internal").first()

    year = db.query(AcademicYear).filter(AcademicYear.name == "2026-2027").first()
    school_class = db.query(SchoolClass).filter(SchoolClass.name == "Grade 10").first()
    physics = db.query(Subject).filter(Subject.class_id == school_class.id, Subject.code == "PHY-101").first()
    student_profile = db.query(StudentProfile).filter(StudentProfile.user_id == student.id).first()

    # Clean up test-only exam/fee entries if re-run
    test_exam = db.query(Examination).filter(Examination.name == "Annual Finals 2026 Test").first()
    if test_exam:
        scheds = db.query(ExamSchedule).filter(ExamSchedule.exam_id == test_exam.id).all()
        for sc in scheds:
            db.query(ExamResult).filter(ExamResult.exam_schedule_id == sc.id).delete()
            db.delete(sc)
        db.delete(test_exam)

    test_fs = db.query(FeeStructure).filter(FeeStructure.name == "Science Lab Fee Test").first()
    if test_fs:
        sfs = db.query(StudentFee).filter(StudentFee.fee_structure_id == test_fs.id).all()
        for sf in sfs:
            db.query(FeePayment).filter(FeePayment.student_fee_id == sf.id).delete()
            db.delete(sf)
        db.delete(test_fs)

    db.commit()

    ctx = {
        "admin": {"Authorization": f"Bearer {create_access_token(admin.id, 'ADMIN')}"},
        "teacher": {"Authorization": f"Bearer {create_access_token(teacher.id, 'TEACHER')}"},
        "student": {"Authorization": f"Bearer {create_access_token(student.id, 'STUDENT')}"},
        "year_id": year.id,
        "class_id": school_class.id,
        "subject_id": physics.id,
        "student_id": student_profile.id,
    }
    db.close()
    return ctx


def test_examination_marks_and_report_card(week5_context):
    """Verify Days 21-23: Exam creation, schedule, batch marks entry, and report card."""
    # 1. Admin creates Examination
    exam_res = client.post(
        "/api/v1/exams/",
        headers=week5_context["admin"],
        json={
            "academic_year_id": week5_context["year_id"],
            "name": "Annual Finals 2026 Test",
            "term": "ANNUAL",
        },
    )
    assert exam_res.status_code == 201
    exam_id = exam_res.json()["id"]

    # 2. Invalid schedule (passing_marks > maximum_marks) fails with 422
    bad_sched = client.post(
        "/api/v1/exams/schedules",
        headers=week5_context["admin"],
        json={
            "exam_id": exam_id,
            "subject_id": week5_context["subject_id"],
            "class_id": week5_context["class_id"],
            "exam_date": "2027-02-15",
            "start_time": "09:00:00",
            "duration_minutes": 180,
            "maximum_marks": 100,
            "passing_marks": 120,
        },
    )
    assert bad_sched.status_code == 422

    # 3. Valid schedule
    sched_res = client.post(
        "/api/v1/exams/schedules",
        headers=week5_context["admin"],
        json={
            "exam_id": exam_id,
            "subject_id": week5_context["subject_id"],
            "class_id": week5_context["class_id"],
            "exam_date": "2027-02-15",
            "start_time": "09:00:00",
            "duration_minutes": 180,
            "maximum_marks": 100,
            "passing_marks": 35,
        },
    )
    assert sched_res.status_code == 201
    sched_id = sched_res.json()["id"]

    # 4. Marks exceeding maximum_marks rejected
    too_high = client.post(
        "/api/v1/exams/marks/batch",
        headers=week5_context["teacher"],
        json={
            "exam_schedule_id": sched_id,
            "entries": [{"student_id": week5_context["student_id"], "marks_obtained": 105}],
        },
    )
    assert too_high.status_code == 400

    # 5. Teacher enters valid marks (92/100 -> A+)
    marks_res = client.post(
        "/api/v1/exams/marks/batch",
        headers=week5_context["teacher"],
        json={
            "exam_schedule_id": sched_id,
            "entries": [
                {
                    "student_id": week5_context["student_id"],
                    "marks_obtained": 92,
                    "remarks": "Excellent analytical skills",
                }
            ],
        },
    )
    assert marks_res.status_code == 201
    assert marks_res.json()[0]["grade"] == "A+"

    # 6. Student views own compiled Report Card
    rc_res = client.get(
        f"/api/v1/exams/report-card/{week5_context['student_id']}?exam_id={exam_id}",
        headers=week5_context["student"],
    )
    assert rc_res.status_code == 200
    rc = rc_res.json()
    assert rc["percentage"] == 92.0
    assert rc["gpa"] == 4.0
    assert rc["overall_grade"] == "A+"
    assert rc["passed"] is True


def test_fee_structure_assignment_and_payments(week5_context):
    """Verify Days 24-25: Fee creation, assignment, partial/full payments & receipts."""
    # 1. Admin creates Fee Structure ($500)
    fs_res = client.post(
        "/api/v1/fees/structures",
        headers=week5_context["admin"],
        json={
            "academic_year_id": week5_context["year_id"],
            "class_id": week5_context["class_id"],
            "name": "Science Lab Fee Test",
            "amount": 500.00,
            "due_date": "2026-11-30",
        },
    )
    assert fs_res.status_code == 201
    fs_id = fs_res.json()["id"]

    # 2. Assign with $50 scholarship discount (net = $450)
    assign_res = client.post(
        "/api/v1/fees/assign",
        headers=week5_context["admin"],
        json={
            "fee_structure_id": fs_id,
            "student_id": week5_context["student_id"],
            "discount_amount": 50.00,
        },
    )
    assert assign_res.status_code == 201
    sf = assign_res.json()[0]
    sf_id = sf["id"]
    assert sf["net_amount"] == 450.0
    assert sf["status"] == "PENDING"

    # 3. Record partial payment ($200) -> status becomes PARTIAL
    pay1 = client.post(
        "/api/v1/fees/payments",
        headers=week5_context["admin"],
        json={
            "student_fee_id": sf_id,
            "amount_paid": 200.00,
            "payment_method": "ONLINE",
            "transaction_reference": "TXN-998811",
        },
    )
    assert pay1.status_code == 201
    assert pay1.json()["receipt_number"].startswith("REC-2026-")

    # 4. Overpayment ($300 when only $250 remains) rejected
    overpay = client.post(
        "/api/v1/fees/payments",
        headers=week5_context["admin"],
        json={
            "student_fee_id": sf_id,
            "amount_paid": 300.00,
            "payment_method": "CASH",
        },
    )
    assert overpay.status_code == 400

    # 5. Pay remaining $250 -> status becomes PAID
    pay2 = client.post(
        "/api/v1/fees/payments",
        headers=week5_context["admin"],
        json={
            "student_fee_id": sf_id,
            "amount_paid": 250.00,
            "payment_method": "CARD",
        },
    )
    assert pay2.status_code == 201

    # 6. Student checks ledger -> sees both receipts and 0 balance on this invoice
    ledger = client.get(
        f"/api/v1/fees/student-dues/{week5_context['student_id']}",
        headers=week5_context["student"],
    )
    assert ledger.status_code == 200
    target_item = next(i for i in ledger.json()["items"] if i["id"] == sf_id)
    assert target_item["status"] == "PAID"
    assert target_item["balance_due"] == 0.0
    assert len(target_item["payments"]) == 2


def test_dashboard_metrics_kpis(week5_context):
    """Verify executive dashboard KPI aggregation endpoint."""
    res = client.get("/api/v1/reports/dashboard-metrics", headers=week5_context["admin"])
    assert res.status_code == 200
    data = res.json()
    assert data["total_students"] >= 1
    assert data["total_staff"] >= 1
    assert data["active_classes"] >= 1
    assert data["total_fees_collected"] >= 450.0
