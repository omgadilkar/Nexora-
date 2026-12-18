from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload
from app.api.deps import require_role
from app.core.security import get_password_hash
from app.db.session import get_db
from app.models.profiles import StaffProfile
from app.models.role import Role
from app.models.user import User
from app.schemas.profiles import (
    StaffCreate,
    StaffPaginatedResponse,
    StaffRead,
    StaffUpdate,
)

router = APIRouter()


@router.post(
    "/",
    response_model=StaffRead,
    status_code=status.HTTP_201_CREATED,
    summary="Onboard New Staff / Faculty",
)
def create_staff(
    payload: StaffCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> StaffProfile:
    """Create a faculty user account (TEACHER role) and StaffProfile (Admin only)."""
    normalized_email = payload.email.strip().lower()
    if db.query(User).filter(User.email == normalized_email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email '{normalized_email}' is already registered",
        )

    normalized_code = payload.employee_code.strip().upper()
    if (
        db.query(StaffProfile)
        .filter(StaffProfile.employee_code == normalized_code)
        .first()
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Employee code '{normalized_code}' already exists",
        )

    teacher_role = db.query(Role).filter(Role.name == "TEACHER").first()
    if not teacher_role:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="TEACHER role is not initialized",
        )

    user = User(
        email=normalized_email,
        hashed_password=get_password_hash(payload.password),
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        phone_number=payload.phone_number,
        role_id=teacher_role.id,
        is_active=True,
    )
    db.add(user)
    db.flush()

    staff = StaffProfile(
        user_id=user.id,
        employee_code=normalized_code,
        department=payload.department.strip(),
        qualification=payload.qualification.strip(),
        date_of_joining=payload.date_of_joining,
    )
    db.add(staff)
    db.commit()
    db.refresh(staff)
    return (
        db.query(StaffProfile)
        .options(joinedload(StaffProfile.user))
        .filter(StaffProfile.id == staff.id)
        .first()
    )


@router.get(
    "/",
    response_model=StaffPaginatedResponse,
    summary="Search & List Staff / Faculty",
)
def list_staff(
    search: Optional[str] = Query(
        None, description="Search by name, email, or employee code"
    ),
    department: Optional[str] = Query(None, description="Filter by department"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN", "TEACHER"])),
) -> StaffPaginatedResponse:
    """List staff profiles with search, department filter, and pagination."""
    query = db.query(StaffProfile).join(StaffProfile.user).options(
        joinedload(StaffProfile.user)
    )

    if department:
        query = query.filter(StaffProfile.department.ilike(department.strip()))

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                User.first_name.ilike(term),
                User.last_name.ilike(term),
                User.email.ilike(term),
                StaffProfile.employee_code.ilike(term),
            )
        )

    total = query.count()
    items = (
        query.order_by(StaffProfile.employee_code.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return StaffPaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.get(
    "/{staff_id}",
    response_model=StaffRead,
    summary="Get Staff Profile",
)
def get_staff(
    staff_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN", "TEACHER"])),
) -> StaffProfile:
    """Retrieve a single staff profile by ID."""
    staff = (
        db.query(StaffProfile)
        .options(joinedload(StaffProfile.user))
        .filter(StaffProfile.id == staff_id)
        .first()
    )
    if not staff:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staff member not found",
        )
    return staff


@router.patch(
    "/{staff_id}",
    response_model=StaffRead,
    summary="Update Staff Profile",
)
def update_staff(
    staff_id: int,
    payload: StaffUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> StaffProfile:
    """Update staff profile or account status (Admin only)."""
    staff = (
        db.query(StaffProfile)
        .options(joinedload(StaffProfile.user))
        .filter(StaffProfile.id == staff_id)
        .first()
    )
    if not staff:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staff member not found",
        )

    update_data = payload.model_dump(exclude_unset=True)
    user_fields = {"first_name", "last_name", "phone_number", "is_active"}
    for field, value in update_data.items():
        if field in user_fields:
            setattr(staff.user, field, value)
        else:
            setattr(staff, field, value)

    db.commit()
    db.refresh(staff)
    return staff
