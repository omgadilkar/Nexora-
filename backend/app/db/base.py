# Central model registry for Alembic and SQLAlchemy
from app.db.base_class import Base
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

__all__ = [
    "Base",
    "Role",
    "User",
    "AcademicYear",
    "SchoolClass",
    "Section",
    "Subject",
    "TeacherAllocation",
    "StaffProfile",
    "StudentProfile",
]
