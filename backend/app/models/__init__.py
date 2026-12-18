"""SQLAlchemy ORM Models Package."""
from app.models.role import Role
from app.models.user import User
from app.models.academics import (
    AcademicYear,
    SchoolClass,
    Section,
    Subject,
    TeacherAllocation,
)
from app.models.profiles import StaffProfile, StudentProfile
from app.models.operations import (
    TimetableSlot,
    AttendanceSession,
    AttendanceRecord,
)

__all__ = [
    "Role",
    "User",
    "AcademicYear",
    "SchoolClass",
    "Section",
    "Subject",
    "TeacherAllocation",
    "StaffProfile",
    "StudentProfile",
    "TimetableSlot",
    "AttendanceSession",
    "AttendanceRecord",
]
