from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from app.api.deps import get_current_user, require_role
from app.db.session import get_db
from app.models.academics import Section
from app.models.operations import AttendanceRecord, AttendanceSession
from app.models.profiles import StaffProfile, StudentProfile
from app.models.user import User
from app.schemas.operations import (
    AtRiskStudentItem,
    AttendanceMarkRequest,
    AttendanceSessionRead,
    StudentAttendanceSummary,
)

router = APIRouter()


def _compute_student_summary(
    student: StudentProfile, records: List[AttendanceRecord]
) -> StudentAttendanceSummary:
    """Computes attendance counts, percentage, and <75% at-risk flag for a student."""
    total = len(records)
    present_count = sum(1 for r in records if r.status == "PRESENT")
    late_count = sum(1 for r in records if r.status == "LATE")
    excused_count = sum(1 for r in records if r.status == "EXCUSED")
    absent_count = sum(1 for r in records if r.status == "ABSENT")

    if total == 0:
        percentage = 100.0
    else:
        attended = present_count + late_count
        percentage = round((attended / total) * 100.0, 2)

    return StudentAttendanceSummary(
        student_id=student.id,
        enrollment_number=student.enrollment_number,
        student_name=f"{student.user.first_name} {student.user.last_name}",
        total_sessions=total,
        present_count=present_count,
        late_count=late_count,
        excused_count=excused_count,
        absent_count=absent_count,
        attendance_percentage=percentage,
        is_at_risk=(total > 0 and percentage < 75.0),
    )


@router.post(
    "/mark",
    response_model=AttendanceSessionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Mark Batch Class Attendance",
)
def mark_class_attendance(
    payload: AttendanceMarkRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["ADMIN", "TEACHER"])),
) -> AttendanceSession:
    """Record attendance for a class section, date, and period in a single batch."""
    section = db.query(Section).filter(Section.id == payload.section_id).first()
    if not section:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Section not found"
        )

    # Resolve staff ID of recorder
    staff_id = payload.recorded_by_staff_id
    if staff_id is None:
        if current_user.staff_profile:
            staff_id = current_user.staff_profile.id
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="recorded_by_staff_id is required when user has no staff profile",
            )
    else:
        staff = db.query(StaffProfile).filter(StaffProfile.id == staff_id).first()
        if not staff:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Staff profile not found"
            )

    # Prevent duplicate session for same section + date + period
    existing_session = (
        db.query(AttendanceSession)
        .filter(
            AttendanceSession.section_id == payload.section_id,
            AttendanceSession.date == payload.date,
            AttendanceSession.period_number == payload.period_number,
        )
        .first()
    )
    if existing_session:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Attendance already recorded for this section, date, and period",
        )

    # Validate student IDs belong to this section and have no duplicates
    seen_ids = set()
    for item in payload.records:
        if item.student_id in seen_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Duplicate student_id {item.student_id} in attendance payload",
            )
        seen_ids.add(item.student_id)

    valid_students = (
        db.query(StudentProfile.id)
        .filter(
            StudentProfile.id.in_(seen_ids),
            StudentProfile.section_id == payload.section_id,
        )
        .all()
    )
    valid_ids = {row[0] for row in valid_students}
    invalid_ids = seen_ids - valid_ids
    if invalid_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Student ID(s) {sorted(invalid_ids)} do not belong to section {payload.section_id}",
        )

    session_obj = AttendanceSession(
        section_id=payload.section_id,
        recorded_by_id=staff_id,
        date=payload.date,
        period_number=payload.period_number,
    )
    db.add(session_obj)
    db.flush()

    for item in payload.records:
        db.add(
            AttendanceRecord(
                session_id=session_obj.id,
                student_id=item.student_id,
                status=item.status,
                remarks=item.remarks,
            )
        )

    db.commit()
    return (
        db.query(AttendanceSession)
        .options(joinedload(AttendanceSession.records))
        .filter(AttendanceSession.id == session_obj.id)
        .first()
    )


@router.get(
    "/sessions",
    response_model=List[AttendanceSessionRead],
    summary="List Attendance Sessions",
)
def list_attendance_sessions(
    section_id: Optional[int] = Query(None, description="Filter by section ID"),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN", "TEACHER"])),
) -> List[AttendanceSession]:
    """List recorded attendance sessions with optional section and date range filters."""
    query = db.query(AttendanceSession).options(joinedload(AttendanceSession.records))
    if section_id is not None:
        query = query.filter(AttendanceSession.section_id == section_id)
    if date_from is not None:
        query = query.filter(AttendanceSession.date >= date_from)
    if date_to is not None:
        query = query.filter(AttendanceSession.date <= date_to)
    return query.order_by(AttendanceSession.date.desc(), AttendanceSession.period_number.asc()).all()


@router.get(
    "/student-summary/{student_id}",
    response_model=StudentAttendanceSummary,
    summary="Get Student Attendance Summary",
)
def get_student_attendance_summary(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StudentAttendanceSummary:
    """Compute cumulative attendance percentage and at-risk status for a student."""
    student = (
        db.query(StudentProfile)
        .options(joinedload(StudentProfile.user))
        .filter(StudentProfile.id == student_id)
        .first()
    )
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Student not found"
        )

    role_name = current_user.role.name if current_user.role else ""
    if role_name not in ("ADMIN", "TEACHER") and student.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this student's attendance",
        )

    records = (
        db.query(AttendanceRecord)
        .filter(AttendanceRecord.student_id == student_id)
        .all()
    )
    return _compute_student_summary(student, records)


@router.get(
    "/at-risk",
    response_model=List[AtRiskStudentItem],
    summary="List At-Risk Students (<75% Attendance)",
)
def list_at_risk_students(
    threshold: float = Query(75.0, ge=0.0, le=100.0),
    section_id: Optional[int] = Query(None, description="Filter by section ID"),
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN", "TEACHER"])),
) -> List[AtRiskStudentItem]:
    """Identify students whose cumulative attendance falls below the threshold."""
    student_query = db.query(StudentProfile).options(joinedload(StudentProfile.user))
    if section_id is not None:
        student_query = student_query.filter(StudentProfile.section_id == section_id)
    students = student_query.all()

    at_risk: List[AtRiskStudentItem] = []
    for student in students:
        records = (
            db.query(AttendanceRecord)
            .filter(AttendanceRecord.student_id == student.id)
            .all()
        )
        if not records:
            continue
        summary = _compute_student_summary(student, records)
        if summary.attendance_percentage < threshold:
            at_risk.append(
                AtRiskStudentItem(
                    student_id=student.id,
                    enrollment_number=student.enrollment_number,
                    student_name=summary.student_name,
                    section_id=student.section_id,
                    total_sessions=summary.total_sessions,
                    attendance_percentage=summary.attendance_percentage,
                )
            )

    return sorted(at_risk, key=lambda item: item.attendance_percentage)
