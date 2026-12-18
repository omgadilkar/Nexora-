from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, require_role
from app.db.session import get_db
from app.models.academics import (
    AcademicYear,
    SchoolClass,
    Section,
    Subject,
    TeacherAllocation,
)
from app.models.profiles import StaffProfile
from app.models.user import User
from app.schemas.academics import (
    AcademicYearCreate,
    AcademicYearRead,
    AcademicYearUpdate,
    SchoolClassCreate,
    SchoolClassRead,
    SectionCreate,
    SectionRead,
    SubjectCreate,
    SubjectRead,
    TeacherAllocationCreate,
    TeacherAllocationRead,
)

router = APIRouter()


# --- Academic Years ---
@router.post(
    "/academic-years",
    response_model=AcademicYearRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Academic Year",
)
def create_academic_year(
    payload: AcademicYearCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> AcademicYear:
    """Create a new academic year (Admin only)."""
    existing = db.query(AcademicYear).filter(AcademicYear.name == payload.name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Academic year '{payload.name}' already exists",
        )

    if payload.is_current:
        db.query(AcademicYear).update({AcademicYear.is_current: False})

    year = AcademicYear(**payload.model_dump())
    db.add(year)
    db.commit()
    db.refresh(year)
    return year


@router.get(
    "/academic-years",
    response_model=List[AcademicYearRead],
    summary="List Academic Years",
)
def list_academic_years(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[AcademicYear]:
    """List all academic years ordered by start date descending."""
    return db.query(AcademicYear).order_by(AcademicYear.start_date.desc()).all()


@router.patch(
    "/academic-years/{year_id}",
    response_model=AcademicYearRead,
    summary="Update Academic Year",
)
def update_academic_year(
    year_id: int,
    payload: AcademicYearUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> AcademicYear:
    """Update academic year details or set it as current (Admin only)."""
    year = db.query(AcademicYear).filter(AcademicYear.id == year_id).first()
    if not year:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Academic year not found",
        )

    update_data = payload.model_dump(exclude_unset=True)
    new_start = update_data.get("start_date", year.start_date)
    new_end = update_data.get("end_date", year.end_date)
    if new_end <= new_start:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="end_date must be after start_date",
        )

    if update_data.get("is_current"):
        db.query(AcademicYear).filter(AcademicYear.id != year_id).update(
            {AcademicYear.is_current: False}
        )

    for field, value in update_data.items():
        setattr(year, field, value)

    db.commit()
    db.refresh(year)
    return year


# --- Classes ---
@router.post(
    "/classes",
    response_model=SchoolClassRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Class / Grade Level",
)
def create_class(
    payload: SchoolClassCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> SchoolClass:
    """Create a class within an academic year (Admin only)."""
    year = db.query(AcademicYear).filter(AcademicYear.id == payload.academic_year_id).first()
    if not year:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Academic year not found",
        )

    duplicate = (
        db.query(SchoolClass)
        .filter(
            SchoolClass.academic_year_id == payload.academic_year_id,
            SchoolClass.name == payload.name,
        )
        .first()
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Class '{payload.name}' already exists in this academic year",
        )

    school_class = SchoolClass(**payload.model_dump())
    db.add(school_class)
    db.commit()
    db.refresh(school_class)
    return school_class


@router.get(
    "/classes",
    response_model=List[SchoolClassRead],
    summary="List Classes",
)
def list_classes(
    academic_year_id: Optional[int] = Query(None, description="Filter by academic year ID"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[SchoolClass]:
    """List classes, optionally filtered by academic year."""
    query = db.query(SchoolClass)
    if academic_year_id is not None:
        query = query.filter(SchoolClass.academic_year_id == academic_year_id)
    return query.order_by(SchoolClass.numerical_level.asc()).all()


# --- Sections ---
@router.post(
    "/sections",
    response_model=SectionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Section",
)
def create_section(
    payload: SectionCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> Section:
    """Create a section inside a class (Admin only)."""
    school_class = db.query(SchoolClass).filter(SchoolClass.id == payload.class_id).first()
    if not school_class:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Class not found",
        )

    duplicate = (
        db.query(Section)
        .filter(Section.class_id == payload.class_id, Section.name == payload.name)
        .first()
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Section '{payload.name}' already exists in this class",
        )

    section = Section(**payload.model_dump())
    db.add(section)
    db.commit()
    db.refresh(section)
    return section


@router.get(
    "/sections",
    response_model=List[SectionRead],
    summary="List Sections",
)
def list_sections(
    class_id: Optional[int] = Query(None, description="Filter by class ID"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Section]:
    """List sections, optionally filtered by class ID."""
    query = db.query(Section)
    if class_id is not None:
        query = query.filter(Section.class_id == class_id)
    return query.order_by(Section.name.asc()).all()


# --- Subjects ---
@router.post(
    "/subjects",
    response_model=SubjectRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Subject",
)
def create_subject(
    payload: SubjectCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> Subject:
    """Create a subject assigned to a class level (Admin only)."""
    school_class = db.query(SchoolClass).filter(SchoolClass.id == payload.class_id).first()
    if not school_class:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Class not found",
        )

    normalized_code = payload.code.strip().upper()
    duplicate = (
        db.query(Subject)
        .filter(Subject.class_id == payload.class_id, Subject.code == normalized_code)
        .first()
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Subject code '{normalized_code}' already exists for this class",
        )

    subject = Subject(
        class_id=payload.class_id,
        name=payload.name.strip(),
        code=normalized_code,
    )
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return subject


@router.get(
    "/subjects",
    response_model=List[SubjectRead],
    summary="List Subjects",
)
def list_subjects(
    class_id: Optional[int] = Query(None, description="Filter by class ID"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Subject]:
    """List subjects, optionally filtered by class ID."""
    query = db.query(Subject)
    if class_id is not None:
        query = query.filter(Subject.class_id == class_id)
    return query.order_by(Subject.code.asc()).all()


# --- Teacher Subject Allocations ---
@router.post(
    "/allocations",
    response_model=TeacherAllocationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Allocate Teacher to Subject and Section",
)
def create_teacher_allocation(
    payload: TeacherAllocationCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> TeacherAllocation:
    """Assign a faculty member to teach a subject in a section (Admin only)."""
    staff = db.query(StaffProfile).filter(StaffProfile.id == payload.staff_id).first()
    if not staff:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Staff profile not found")

    subject = db.query(Subject).filter(Subject.id == payload.subject_id).first()
    if not subject:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")

    section = db.query(Section).filter(Section.id == payload.section_id).first()
    if not section:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found")

    if subject.class_id != section.class_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Subject does not belong to the section's class",
        )

    duplicate = (
        db.query(TeacherAllocation)
        .filter(
            TeacherAllocation.staff_id == payload.staff_id,
            TeacherAllocation.subject_id == payload.subject_id,
            TeacherAllocation.section_id == payload.section_id,
        )
        .first()
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This teacher is already allocated to this subject and section",
        )

    allocation = TeacherAllocation(**payload.model_dump())
    db.add(allocation)
    db.commit()
    db.refresh(allocation)
    return allocation


@router.get(
    "/allocations",
    response_model=List[TeacherAllocationRead],
    summary="List Teacher Subject Allocations",
)
def list_teacher_allocations(
    staff_id: Optional[int] = Query(None, description="Filter by staff profile ID"),
    section_id: Optional[int] = Query(None, description="Filter by section ID"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[TeacherAllocation]:
    """List teacher-subject-section allocations."""
    query = db.query(TeacherAllocation)
    if staff_id is not None:
        query = query.filter(TeacherAllocation.staff_id == staff_id)
    if section_id is not None:
        query = query.filter(TeacherAllocation.section_id == section_id)
    return query.all()
