from datetime import date
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import Boolean, Date, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base_class import Base

if TYPE_CHECKING:
    from app.models.profiles import StaffProfile, StudentProfile


class AcademicYear(Base):
    """Institution operational calendar year (e.g., 2026-2027)."""

    __tablename__ = "academic_years"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    classes: Mapped[List["SchoolClass"]] = relationship(
        "SchoolClass", back_populates="academic_year"
    )


class SchoolClass(Base):
    """Grade or standard level within an academic year (e.g., Grade 10)."""

    __tablename__ = "classes"
    __table_args__ = (
        UniqueConstraint("academic_year_id", "name", name="uq_class_year_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    academic_year_id: Mapped[int] = mapped_column(
        ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    numerical_level: Mapped[int] = mapped_column(Integer, nullable=False)

    # Relationships
    academic_year: Mapped["AcademicYear"] = relationship(
        "AcademicYear", back_populates="classes"
    )
    sections: Mapped[List["Section"]] = relationship(
        "Section", back_populates="school_class"
    )
    subjects: Mapped[List["Subject"]] = relationship(
        "Subject", back_populates="school_class"
    )


class Section(Base):
    """Class subdivision for capacity and roster management (e.g., Section A)."""

    __tablename__ = "sections"
    __table_args__ = (
        UniqueConstraint("class_id", "name", name="uq_section_class_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    class_id: Mapped[int] = mapped_column(
        ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(16), nullable=False)
    room_number: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    # Relationships
    school_class: Mapped["SchoolClass"] = relationship(
        "SchoolClass", back_populates="sections"
    )
    students: Mapped[List["StudentProfile"]] = relationship(
        "StudentProfile", back_populates="section"
    )
    teacher_allocations: Mapped[List["TeacherAllocation"]] = relationship(
        "TeacherAllocation", back_populates="section"
    )


class Subject(Base):
    """Curricular subject taught within a specific class grade."""

    __tablename__ = "subjects"
    __table_args__ = (
        UniqueConstraint("class_id", "code", name="uq_subject_class_code"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    class_id: Mapped[int] = mapped_column(
        ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)

    # Relationships
    school_class: Mapped["SchoolClass"] = relationship(
        "SchoolClass", back_populates="subjects"
    )
    teacher_allocations: Mapped[List["TeacherAllocation"]] = relationship(
        "TeacherAllocation", back_populates="subject"
    )


class TeacherAllocation(Base):
    """Assigns a faculty member to teach a specific subject within a section."""

    __tablename__ = "teacher_subject_allocations"
    __table_args__ = (
        UniqueConstraint(
            "staff_id", "subject_id", "section_id", name="uq_teacher_subject_section"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    staff_id: Mapped[int] = mapped_column(
        ForeignKey("staff_profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    section_id: Mapped[int] = mapped_column(
        ForeignKey("sections.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    # Relationships
    staff: Mapped["StaffProfile"] = relationship(
        "StaffProfile", back_populates="allocations"
    )
    subject: Mapped["Subject"] = relationship(
        "Subject", back_populates="teacher_allocations"
    )
    section: Mapped["Section"] = relationship(
        "Section", back_populates="teacher_allocations"
    )
