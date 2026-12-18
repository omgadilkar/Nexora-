from datetime import date
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base_class import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.academics import Section, TeacherAllocation


class StaffProfile(Base):
    """Faculty and administrative personnel profile linked to a user account."""

    __tablename__ = "staff_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    employee_code: Mapped[str] = mapped_column(
        String(32), unique=True, index=True, nullable=False
    )
    department: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    qualification: Mapped[str] = mapped_column(String(128), nullable=False)
    date_of_joining: Mapped[date] = mapped_column(Date, nullable=False)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="staff_profile")
    allocations: Mapped[List["TeacherAllocation"]] = relationship(
        "TeacherAllocation", back_populates="staff"
    )


class StudentProfile(Base):
    """Student demographic, guardian, and enrollment profile."""

    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    section_id: Mapped[int] = mapped_column(
        ForeignKey("sections.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    enrollment_number: Mapped[str] = mapped_column(
        String(32), unique=True, index=True, nullable=False
    )
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    gender: Mapped[str] = mapped_column(String(16), nullable=False)
    guardian_name: Mapped[str] = mapped_column(String(128), nullable=False)
    guardian_phone: Mapped[str] = mapped_column(String(20), nullable=False)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="student_profile")
    section: Mapped["Section"] = relationship("Section", back_populates="students")
