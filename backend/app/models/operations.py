import datetime as dt
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import Date, ForeignKey, Integer, String, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base_class import Base

if TYPE_CHECKING:
    from app.models.academics import Section, Subject
    from app.models.profiles import StaffProfile, StudentProfile


class TimetableSlot(Base):
    """Weekly class period schedule slot."""

    __tablename__ = "timetable_slots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    section_id: Mapped[int] = mapped_column(
        ForeignKey("sections.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    staff_id: Mapped[int] = mapped_column(
        ForeignKey("staff_profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    day_of_week: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    start_time: Mapped[dt.time] = mapped_column(Time, nullable=False)
    end_time: Mapped[dt.time] = mapped_column(Time, nullable=False)
    room_number: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    # Relationships
    section: Mapped["Section"] = relationship("Section")
    subject: Mapped["Subject"] = relationship("Subject")
    staff: Mapped["StaffProfile"] = relationship("StaffProfile")


class AttendanceSession(Base):
    """Daily roll call session conducted for a class section."""

    __tablename__ = "attendance_sessions"
    __table_args__ = (
        UniqueConstraint(
            "section_id", "date", "period_number", name="uq_attendance_session_slot"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    section_id: Mapped[int] = mapped_column(
        ForeignKey("sections.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    recorded_by_id: Mapped[int] = mapped_column(
        ForeignKey("staff_profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    date: Mapped[dt.date] = mapped_column(Date, nullable=False, index=True)
    period_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    # Relationships
    section: Mapped["Section"] = relationship("Section")
    recorded_by: Mapped["StaffProfile"] = relationship("StaffProfile")
    records: Mapped[List["AttendanceRecord"]] = relationship(
        "AttendanceRecord",
        back_populates="session",
        cascade="all, delete-orphan",
    )


class AttendanceRecord(Base):
    """Individual student attendance status within a roll call session."""

    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint(
            "session_id", "student_id", name="uq_attendance_session_student"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("attendance_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    student_id: Mapped[int] = mapped_column(
        ForeignKey("student_profiles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    remarks: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Relationships
    session: Mapped["AttendanceSession"] = relationship(
        "AttendanceSession", back_populates="records"
    )
    student: Mapped["StudentProfile"] = relationship("StudentProfile")
