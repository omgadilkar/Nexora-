from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload
from app.api.deps import get_current_user, require_role
from app.core.security import get_password_hash
from app.db.session import get_db
from app.models.academics import Section
from app.models.profiles import StudentProfile
from app.models.role import Role
from app.models.user import User
from app.schemas.profiles import (
    StudentCreate,
    StudentPaginatedResponse,
    StudentRead,
    StudentUpdate,
)

router = APIRouter()


@router.post(
    "/",
    response_model=StudentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Enroll New Student",
)
def create_student(
    payload: StudentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> StudentProfile:
    """Create a student authentication account and academic profile (Admin only)."""
    normalized_email = payload.email.strip().lower()
    if db.query(User).filter(User.email == normalized_email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email '{normalized_email}' is already registered",
        )

    normalized_enrollment = payload.enrollment_number.strip().upper()
    if (
        db.query(StudentProfile)
        .filter(StudentProfile.enrollment_number == normalized_enrollment)
        .first()
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Enrollment number '{normalized_enrollment}' already exists",
        )

    section = db.query(Section).filter(Section.id == payload.section_id).first()
    if not section:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target section not found",
        )

    student_role = db.query(Role).filter(Role.name == "STUDENT").first()
    if not student_role:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="STUDENT role is not initialized",
        )

    user = User(
        email=normalized_email,
        hashed_password=get_password_hash(payload.password),
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        phone_number=payload.phone_number,
        role_id=student_role.id,
        is_active=True,
    )
    db.add(user)
    db.flush()

    student = StudentProfile(
        user_id=user.id,
        section_id=payload.section_id,
        enrollment_number=normalized_enrollment,
        date_of_birth=payload.date_of_birth,
        gender=payload.gender,
        guardian_name=payload.guardian_name.strip(),
        guardian_phone=payload.guardian_phone.strip(),
        address=payload.address,
    )
    db.add(student)
    db.commit()
    db.refresh(student)
    return (
        db.query(StudentProfile)
        .options(joinedload(StudentProfile.user))
        .filter(StudentProfile.id == student.id)
        .first()
    )


@router.get(
    "/",
    response_model=StudentPaginatedResponse,
    summary="Search & List Students",
)
def list_students(
    search: Optional[str] = Query(
        None, description="Search by name, email, or enrollment number"
    ),
    section_id: Optional[int] = Query(None, description="Filter by section ID"),
    class_id: Optional[int] = Query(None, description="Filter by class ID"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN", "TEACHER"])),
) -> StudentPaginatedResponse:
    """List students with search, class/section filters, and pagination (Admin & Teacher)."""
    query = db.query(StudentProfile).join(StudentProfile.user).options(
        joinedload(StudentProfile.user)
    )

    if section_id is not None:
        query = query.filter(StudentProfile.section_id == section_id)

    if class_id is not None:
        query = query.join(StudentProfile.section).filter(Section.class_id == class_id)

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                User.first_name.ilike(term),
                User.last_name.ilike(term),
                User.email.ilike(term),
                StudentProfile.enrollment_number.ilike(term),
            )
        )

    total = query.count()
    items = (
        query.order_by(StudentProfile.enrollment_number.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return StudentPaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.get(
    "/{student_id}",
    response_model=StudentRead,
    summary="Get Student Profile",
)
def get_student(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StudentProfile:
    """Retrieve a single student profile (Admin, Teacher, or the Student themselves)."""
    student = (
        db.query(StudentProfile)
        .options(joinedload(StudentProfile.user))
        .filter(StudentProfile.id == student_id)
        .first()
    )
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found",
        )

    role_name = current_user.role.name if current_user.role else ""
    if role_name not in ("ADMIN", "TEACHER") and student.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this student profile",
        )

    return student


@router.patch(
    "/{student_id}",
    response_model=StudentRead,
    summary="Update Student Profile",
)
def update_student(
    student_id: int,
    payload: StudentUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> StudentProfile:
    """Update student profile or user contact details (Admin only)."""
    student = (
        db.query(StudentProfile)
        .options(joinedload(StudentProfile.user))
        .filter(StudentProfile.id == student_id)
        .first()
    )
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found",
        )

    update_data = payload.model_dump(exclude_unset=True)
    if "section_id" in update_data:
        section = db.query(Section).filter(Section.id == update_data["section_id"]).first()
        if not section:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Target section not found",
            )

    user_fields = {"first_name", "last_name", "phone_number", "is_active"}
    for field, value in update_data.items():
        if field in user_fields:
            setattr(student.user, field, value)
        else:
            setattr(student, field, value)

    db.commit()
    db.refresh(student)
    return student


@router.delete(
    "/{student_id}",
    status_code=status.HTTP_200_OK,
    summary="Deactivate Student Account",
)
def deactivate_student(
    student_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
):
    """Soft-deactivate a student user account while preserving historical records (Admin only)."""
    student = (
        db.query(StudentProfile)
        .options(joinedload(StudentProfile.user))
        .filter(StudentProfile.id == student_id)
        .first()
    )
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found",
        )

    student.user.is_active = False
    db.commit()
    return {"message": "Student account deactivated", "student_id": student_id}
