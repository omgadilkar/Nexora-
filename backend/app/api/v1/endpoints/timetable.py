from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, require_role
from app.db.session import get_db
from app.models.academics import Section, Subject
from app.models.operations import TimetableSlot
from app.models.profiles import StaffProfile
from app.models.user import User
from app.schemas.operations import TimetableSlotCreate, TimetableSlotRead

router = APIRouter()

DAY_ORDER = {
    "MONDAY": 1,
    "TUESDAY": 2,
    "WEDNESDAY": 3,
    "THURSDAY": 4,
    "FRIDAY": 5,
    "SATURDAY": 6,
}


@router.post(
    "/",
    response_model=TimetableSlotRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Timetable Slot",
)
def create_timetable_slot(
    payload: TimetableSlotCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> TimetableSlot:
    """Schedule a subject period for a section with conflict detection (Admin only)."""
    section = db.query(Section).filter(Section.id == payload.section_id).first()
    if not section:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found")

    subject = db.query(Subject).filter(Subject.id == payload.subject_id).first()
    if not subject:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")

    if subject.class_id != section.class_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Subject does not belong to the section's class",
        )

    staff = db.query(StaffProfile).filter(StaffProfile.id == payload.staff_id).first()
    if not staff:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Staff profile not found"
        )

    # Check overlapping slot for the same section
    section_conflict = (
        db.query(TimetableSlot)
        .filter(
            TimetableSlot.section_id == payload.section_id,
            TimetableSlot.day_of_week == payload.day_of_week,
            TimetableSlot.start_time < payload.end_time,
            TimetableSlot.end_time > payload.start_time,
        )
        .first()
    )
    if section_conflict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Section already has an overlapping class in this time window",
        )

    # Check overlapping slot for the same teacher
    teacher_conflict = (
        db.query(TimetableSlot)
        .filter(
            TimetableSlot.staff_id == payload.staff_id,
            TimetableSlot.day_of_week == payload.day_of_week,
            TimetableSlot.start_time < payload.end_time,
            TimetableSlot.end_time > payload.start_time,
        )
        .first()
    )
    if teacher_conflict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Teacher is already scheduled for another class in this time window",
        )

    slot = TimetableSlot(**payload.model_dump())
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return slot


@router.get(
    "/section/{section_id}",
    response_model=List[TimetableSlotRead],
    summary="Get Weekly Timetable for Section",
)
def get_section_timetable(
    section_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[TimetableSlot]:
    """Retrieve weekly timetable slots for a section ordered by day and time."""
    slots = (
        db.query(TimetableSlot)
        .filter(TimetableSlot.section_id == section_id)
        .all()
    )
    return sorted(slots, key=lambda s: (DAY_ORDER.get(s.day_of_week, 99), s.start_time))


@router.get(
    "/teacher/{staff_id}",
    response_model=List[TimetableSlotRead],
    summary="Get Weekly Timetable for Teacher",
)
def get_teacher_timetable(
    staff_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN", "TEACHER"])),
) -> List[TimetableSlot]:
    """Retrieve weekly teaching timetable for a faculty member."""
    slots = (
        db.query(TimetableSlot)
        .filter(TimetableSlot.staff_id == staff_id)
        .all()
    )
    return sorted(slots, key=lambda s: (DAY_ORDER.get(s.day_of_week, 99), s.start_time))


@router.delete(
    "/{slot_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete Timetable Slot",
)
def delete_timetable_slot(
    slot_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
):
    """Remove a scheduled slot from the timetable (Admin only)."""
    slot = db.query(TimetableSlot).filter(TimetableSlot.id == slot_id).first()
    if not slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Timetable slot not found"
        )
    db.delete(slot)
    db.commit()
    return {"message": "Timetable slot deleted", "slot_id": slot_id}
