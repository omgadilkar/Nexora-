from datetime import date
from typing import List, Optional
from sqlalchemy import Boolean, Date, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base_class import Base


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
