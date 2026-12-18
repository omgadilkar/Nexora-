from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.deps import require_role
from app.db.session import get_db
from app.models.academics import SchoolClass
from app.models.fees import FeePayment, StudentFee
from app.models.operations import AttendanceRecord
from app.models.profiles import StaffProfile, StudentProfile
from app.models.user import User

router = APIRouter()


@router.get(
    "/dashboard-metrics",
    summary="Get Executive Dashboard KPIs",
)
def get_dashboard_metrics(
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN", "TEACHER"])),
):
    """Aggregates real-time institution KPIs for the Web ERP Dashboard."""
    total_students = db.query(StudentProfile).count()
    total_staff = db.query(StaffProfile).count()
    active_classes = db.query(SchoolClass).count()

    # Attendance rate across all recorded entries
    records = db.query(AttendanceRecord).all()
    if records:
        attended = sum(1 for r in records if r.status in ("PRESENT", "LATE"))
        attendance_rate = round((attended / len(records)) * 100.0, 2)
    else:
        attendance_rate = 100.0

    # At-risk count (<75% attendance)
    students = db.query(StudentProfile).all()
    at_risk_count = 0
    for st in students:
        st_records = [r for r in records if r.student_id == st.id]
        if st_records:
            st_att = sum(1 for r in st_records if r.status in ("PRESENT", "LATE"))
            if (st_att / len(st_records)) * 100.0 < 75.0:
                at_risk_count += 1

    # Financial metrics
    all_fees = db.query(StudentFee).all()
    all_payments = db.query(FeePayment).all()
    total_billed = sum((float(f.net_amount) for f in all_fees), 0.0)
    total_collected = sum((float(p.amount_paid) for p in all_payments), 0.0)
    total_pending = round(max(total_billed - total_collected, 0.0), 2)

    return {
        "total_students": total_students,
        "total_staff": total_staff,
        "active_classes": active_classes,
        "attendance_rate": attendance_rate,
        "at_risk_students_count": at_risk_count,
        "total_fees_collected": round(total_collected, 2),
        "total_fees_pending": total_pending,
    }
