# Central model registry for Alembic and SQLAlchemy
from app.db.base_class import Base
from app.models.role import Role
from app.models.user import User
from app.models.academics import AcademicYear, SchoolClass, Section

__all__ = ["Base", "Role", "User", "AcademicYear", "SchoolClass", "Section"]
