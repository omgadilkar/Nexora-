import datetime as dt
from decimal import Decimal
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import Date, ForeignKey, Integer, Numeric, String, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base_class import Base

if TYPE_CHECKING:
    from app.models.academics import AcademicYear, SchoolClass, Subject
    from app.models.profiles import StudentProfile


class Examination(Base):
    """Formal evaluation event (e.g., Mid-Term 2026, Annual Finals)."""

    __tablename__ = "examinations"
    __table_args__ = (
        UniqueConstraint("academic_year_id", "name", name="uq_exam_year_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    academic_year_id: Mapped[int] = mapped_column(
        ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    term: Mapped[str] = mapped_column(String(32), nullable=False)

    # Relationships
    academic_year: Mapped["AcademicYear"] = relationship("AcademicYear")
    schedules: Mapped[List["ExamSchedule"]] = relationship(
        "ExamSchedule", back_populates="examination"
    )


class ExamSchedule(Base):
    """Subject-specific examination schedule and marking boundaries."""

    __tablename__ = "exam_schedules"
    __table_args__ = (
        UniqueConstraint(
            "exam_id", "subject_id", "class_id", name="uq_exam_subject_class"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    exam_id: Mapped[int] = mapped_column(
        ForeignKey("examinations.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    class_id: Mapped[int] = mapped_column(
        ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    exam_date: Mapped[dt.date] = mapped_column(Date, nullable=False)
    start_time: Mapped[dt.time] = mapped_column(Time, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    maximum_marks: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    passing_marks: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)

    # Relationships
    examination: Mapped["Examination"] = relationship(
        "Examination", back_populates="schedules"
    )
    subject: Mapped["Subject"] = relationship("Subject")
    school_class: Mapped["SchoolClass"] = relationship("SchoolClass")
    results: Mapped[List["ExamResult"]] = relationship(
        "ExamResult", back_populates="schedule"
    )


class ExamResult(Base):
    """Student marks and computed grade for an exam paper."""

    __tablename__ = "exam_results"
    __table_args__ = (
        UniqueConstraint(
            "exam_schedule_id", "student_id", name="uq_exam_schedule_student"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    exam_schedule_id: Mapped[int] = mapped_column(
        ForeignKey("exam_schedules.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    student_id: Mapped[int] = mapped_column(
        ForeignKey("student_profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    marks_obtained: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    grade: Mapped[str] = mapped_column(String(8), nullable=False)
    remarks: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Relationships
    schedule: Mapped["ExamSchedule"] = relationship(
        "ExamSchedule", back_populates="results"
    )
    student: Mapped["StudentProfile"] = relationship("StudentProfile")
