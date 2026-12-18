from decimal import Decimal
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from app.api.deps import get_current_user, require_role
from app.db.session import get_db
from app.models.academics import AcademicYear, SchoolClass, Subject
from app.models.exams import ExamResult, ExamSchedule, Examination
from app.models.profiles import StudentProfile
from app.models.user import User
from app.schemas.exams import (
    BatchMarksRequest,
    ExamResultRead,
    ExamScheduleCreate,
    ExamScheduleRead,
    ExaminationCreate,
    ExaminationRead,
    ReportCardSubjectItem,
    StudentReportCard,
)

router = APIRouter()


def compute_letter_grade(
    marks: Decimal, max_marks: Decimal, pass_marks: Decimal
) -> str:
    """Computes standardized letter grade from obtained vs maximum marks."""
    if marks < pass_marks:
        return "F"
    pct = float((marks / max_marks) * 100) if max_marks > 0 else 0.0
    if pct >= 90.0:
        return "A+"
    if pct >= 80.0:
        return "A"
    if pct >= 70.0:
        return "B+"
    if pct >= 60.0:
        return "B"
    if pct >= 50.0:
        return "C"
    return "D"


def compute_gpa(percentage: float, passed: bool) -> float:
    """Converts overall percentage to a 4.0 GPA scale."""
    if not passed:
        return 0.0
    if percentage >= 90.0:
        return 4.0
    if percentage >= 80.0:
        return 3.7
    if percentage >= 70.0:
        return 3.3
    if percentage >= 60.0:
        return 3.0
    if percentage >= 50.0:
        return 2.5
    return 2.0


# --- Examinations ---
@router.post(
    "/",
    response_model=ExaminationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Examination",
)
def create_examination(
    payload: ExaminationCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> Examination:
    """Create a formal examination event within an academic year (Admin only)."""
    year = db.query(AcademicYear).filter(AcademicYear.id == payload.academic_year_id).first()
    if not year:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Academic year not found"
        )

    dup = (
        db.query(Examination)
        .filter(
            Examination.academic_year_id == payload.academic_year_id,
            Examination.name == payload.name,
        )
        .first()
    )
    if dup:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Examination '{payload.name}' already exists for this academic year",
        )

    exam = Examination(**payload.model_dump())
    db.add(exam)
    db.commit()
    db.refresh(exam)
    return exam


@router.get(
    "/",
    response_model=List[ExaminationRead],
    summary="List Examinations",
)
def list_examinations(
    academic_year_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Examination]:
    """List scheduled examinations."""
    query = db.query(Examination)
    if academic_year_id is not None:
        query = query.filter(Examination.academic_year_id == academic_year_id)
    return query.order_by(Examination.id.desc()).all()


# --- Exam Schedules ---
@router.post(
    "/schedules",
    response_model=ExamScheduleRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Exam Schedule Paper",
)
def create_exam_schedule(
    payload: ExamScheduleCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> ExamSchedule:
    """Schedule a subject exam paper for a class grade (Admin only)."""
    exam = db.query(Examination).filter(Examination.id == payload.exam_id).first()
    if not exam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Examination not found")

    school_class = db.query(SchoolClass).filter(SchoolClass.id == payload.class_id).first()
    if not school_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")

    subject = db.query(Subject).filter(Subject.id == payload.subject_id).first()
    if not subject:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")

    if subject.class_id != payload.class_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Subject does not belong to the specified class",
        )

    dup = (
        db.query(ExamSchedule)
        .filter(
            ExamSchedule.exam_id == payload.exam_id,
            ExamSchedule.subject_id == payload.subject_id,
            ExamSchedule.class_id == payload.class_id,
        )
        .first()
    )
    if dup:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Exam schedule already exists for this exam, class, and subject",
        )

    schedule = ExamSchedule(**payload.model_dump())
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    return schedule


@router.get(
    "/schedules",
    response_model=List[ExamScheduleRead],
    summary="List Exam Schedules",
)
def list_exam_schedules(
    exam_id: Optional[int] = Query(None),
    class_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[ExamSchedule]:
    """List exam paper schedules filtered by exam or class."""
    query = db.query(ExamSchedule)
    if exam_id is not None:
        query = query.filter(ExamSchedule.exam_id == exam_id)
    if class_id is not None:
        query = query.filter(ExamSchedule.class_id == class_id)
    return query.order_by(ExamSchedule.exam_date.asc(), ExamSchedule.start_time.asc()).all()


# --- Batch Marks Entry ---
@router.post(
    "/marks/batch",
    response_model=List[ExamResultRead],
    status_code=status.HTTP_201_CREATED,
    summary="Batch Enter or Update Exam Marks",
)
def enter_batch_marks(
    payload: BatchMarksRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN", "TEACHER"])),
) -> List[ExamResult]:
    """Record or update marks for multiple students on an exam schedule (Admin & Teacher)."""
    schedule = (
        db.query(ExamSchedule)
        .filter(ExamSchedule.id == payload.exam_schedule_id)
        .first()
    )
    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Exam schedule not found"
        )

    seen_ids = set()
    for entry in payload.entries:
        if entry.student_id in seen_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Duplicate student_id {entry.student_id} in marks payload",
            )
        seen_ids.add(entry.student_id)

        if entry.marks_obtained > schedule.maximum_marks:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Marks ({entry.marks_obtained}) cannot exceed maximum marks "
                    f"({schedule.maximum_marks}) for student {entry.student_id}"
                ),
            )

    students = (
        db.query(StudentProfile)
        .options(joinedload(StudentProfile.section))
        .filter(StudentProfile.id.in_(seen_ids))
        .all()
    )
    student_map = {s.id: s for s in students}
    missing = seen_ids - set(student_map.keys())
    if missing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student ID(s) {sorted(missing)} not found",
        )

    for s in students:
        if s.section.class_id != schedule.class_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Student {s.id} is not enrolled in class {schedule.class_id}",
            )

    saved_results: List[ExamResult] = []
    for entry in payload.entries:
        grade = compute_letter_grade(
            entry.marks_obtained, schedule.maximum_marks, schedule.passing_marks
        )
        existing = (
            db.query(ExamResult)
            .filter(
                ExamResult.exam_schedule_id == schedule.id,
                ExamResult.student_id == entry.student_id,
            )
            .first()
        )
        if existing:
            existing.marks_obtained = entry.marks_obtained
            existing.grade = grade
            existing.remarks = entry.remarks
            saved_results.append(existing)
        else:
            res = ExamResult(
                exam_schedule_id=schedule.id,
                student_id=entry.student_id,
                marks_obtained=entry.marks_obtained,
                grade=grade,
                remarks=entry.remarks,
            )
            db.add(res)
            saved_results.append(res)

    db.commit()
    for r in saved_results:
        db.refresh(r)
    return saved_results


# --- Report Card Generator ---
@router.get(
    "/report-card/{student_id}",
    response_model=StudentReportCard,
    summary="Generate Student Report Card",
)
def get_student_report_card(
    student_id: int,
    exam_id: int = Query(..., description="Examination ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StudentReportCard:
    """Compile subject marks, GPA, overall grade, and pass/fail status for a student."""
    student = (
        db.query(StudentProfile)
        .options(joinedload(StudentProfile.user))
        .filter(StudentProfile.id == student_id)
        .first()
    )
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    role_name = current_user.role.name if current_user.role else ""
    if role_name not in ("ADMIN", "TEACHER") and student.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this student's report card",
        )

    exam = db.query(Examination).filter(Examination.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Examination not found")

    results = (
        db.query(ExamResult)
        .join(ExamResult.schedule)
        .options(joinedload(ExamResult.schedule).joinedload(ExamSchedule.subject))
        .filter(
            ExamResult.student_id == student_id,
            ExamSchedule.exam_id == exam_id,
        )
        .all()
    )
    if not results:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No exam results found for this student in the selected examination",
        )

    subject_items: List[ReportCardSubjectItem] = []
    total_obtained = Decimal("0.00")
    total_maximum = Decimal("0.00")
    all_passed = True

    for r in results:
        sched = r.schedule
        passed_subject = r.marks_obtained >= sched.passing_marks
        if not passed_subject:
            all_passed = False
        total_obtained += r.marks_obtained
        total_maximum += sched.maximum_marks
        subject_items.append(
            ReportCardSubjectItem(
                subject_name=sched.subject.name,
                subject_code=sched.subject.code,
                marks_obtained=float(r.marks_obtained),
                maximum_marks=float(sched.maximum_marks),
                passing_marks=float(sched.passing_marks),
                grade=r.grade,
                passed=passed_subject,
                remarks=r.remarks,
            )
        )

    pct = round(float((total_obtained / total_maximum) * 100), 2) if total_maximum > 0 else 0.0
    overall_grade = compute_letter_grade(
        total_obtained,
        total_maximum,
        Decimal("0.00") if all_passed else total_maximum + Decimal("1.00"),
    )
    gpa = compute_gpa(pct, all_passed)

    return StudentReportCard(
        student_id=student.id,
        enrollment_number=student.enrollment_number,
        student_name=f"{student.user.first_name} {student.user.last_name}",
        exam_id=exam.id,
        exam_name=exam.name,
        subjects=subject_items,
        total_obtained=float(total_obtained),
        total_maximum=float(total_maximum),
        percentage=pct,
        gpa=gpa,
        overall_grade=overall_grade,
        passed=all_passed,
    )
