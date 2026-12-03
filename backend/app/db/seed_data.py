import sys
from pathlib import Path
from sqlalchemy.orm import Session

# Ensure backend root is on sys.path
BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR))

from app.db.session import SessionLocal
from app.db.base_class import Base
from app.db.session import engine
from app.models.role import Role
from app.models.user import User
from app.core.security import get_password_hash

# Standard roles to initialize
INITIAL_ROLES = [
    {
        "name": "ADMIN",
        "description": "System administrator with full institution-level privileges",
    },
    {
        "name": "TEACHER",
        "description": "Academic faculty responsible for attendance, grading, and assignments",
    },
    {
        "name": "STUDENT",
        "description": "Enrolled student with access to timetable, grades, and submissions",
    },
    {
        "name": "PARENT",
        "description": "Guardian monitoring student attendance, reports, and fee dues",
    },
]

# Default seed user accounts
INITIAL_USERS = [
    {
        "email": "admin@nexora.internal",
        "password": "AdminPassword123!",
        "first_name": "Marcus",
        "last_name": "Vance",
        "phone_number": "+1-555-0101",
        "role_name": "ADMIN",
    },
    {
        "email": "teacher@nexora.internal",
        "password": "TeacherPassword123!",
        "first_name": "Sarah",
        "last_name": "Jenkins",
        "phone_number": "+1-555-0102",
        "role_name": "TEACHER",
    },
    {
        "email": "student@nexora.internal",
        "password": "StudentPassword123!",
        "first_name": "Alexander",
        "last_name": "Hayes",
        "phone_number": "+1-555-0103",
        "role_name": "STUDENT",
    },
    {
        "email": "parent@nexora.internal",
        "password": "ParentPassword123!",
        "first_name": "Robert",
        "last_name": "Hayes",
        "phone_number": "+1-555-0104",
        "role_name": "PARENT",
    },
]


def seed_initial_data(db: Session) -> None:
    """
    Populates standard system roles and initial default starter accounts.
    Safe to run repeatedly; skips entities that already exist.
    """
    # 1. Seed Roles
    role_map = {}
    for role_data in INITIAL_ROLES:
        role = db.query(Role).filter(Role.name == role_data["name"]).first()
        if not role:
            role = Role(name=role_data["name"], description=role_data["description"])
            db.add(role)
            db.commit()
            db.refresh(role)
        role_map[role.name] = role.id

    # 2. Seed Users
    for user_data in INITIAL_USERS:
        existing_user = db.query(User).filter(User.email == user_data["email"]).first()
        if not existing_user:
            role_id = role_map[user_data["role_name"]]
            user = User(
                email=user_data["email"],
                hashed_password=get_password_hash(user_data["password"]),
                first_name=user_data["first_name"],
                last_name=user_data["last_name"],
                phone_number=user_data["phone_number"],
                role_id=role_id,
                is_active=True,
            )
            db.add(user)
            db.commit()


if __name__ == "__main__":
    print("🚀 Initializing NEXORA Database Tables & Seed Fixtures...")
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        seed_initial_data(session)
        print("✅ Database seeding completed successfully!")
        print("   - Default Admin: admin@nexora.internal (Pass: AdminPassword123!)")
        print("   - Default Teacher: teacher@nexora.internal (Pass: TeacherPassword123!)")
        print("   - Default Student: student@nexora.internal (Pass: StudentPassword123!)")
        print("   - Default Parent: parent@nexora.internal (Pass: ParentPassword123!)")
    finally:
        session.close()
