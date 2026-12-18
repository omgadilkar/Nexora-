import sys
from datetime import date, time
from decimal import Decimal
from pathlib import Path
from sqlalchemy.orm import Session

# Ensure backend root is on sys.path
BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR))

from app.db.session import SessionLocal, engine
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
from app.models.operations import TimetableSlot
from app.models.exams import Examination, ExamSchedule
from app.models.fees import FeeStructure, StudentFee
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
    Populates standard system roles, starter accounts, and baseline academic structure.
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
    user_map = {}
    for user_data in INITIAL_USERS:
        user = db.query(User).filter(User.email == user_data["email"]).first()
        if not user:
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
            db.refresh(user)
        user_map[user.email] = user

    # 3. Seed Baseline Academic Year, Class, Section, Subjects
    year = db.query(AcademicYear).filter(AcademicYear.name == "2026-2027").first()
    if not year:
        year = AcademicYear(
            name="2026-2027",
            start_date=date(2026, 4, 1),
            end_date=date(2027, 3, 31),
            is_current=True,
        )
        db.add(year)
        db.commit()
        db.refresh(year)

    school_class = (
        db.query(SchoolClass)
        .filter(SchoolClass.academic_year_id == year.id, SchoolClass.name == "Grade 10")
        .first()
    )
    if not school_class:
        school_class = SchoolClass(
            academic_year_id=year.id,
            name="Grade 10",
            numerical_level=10,
        )
        db.add(school_class)
        db.commit()
        db.refresh(school_class)

    section = (
        db.query(Section)
        .filter(Section.class_id == school_class.id, Section.name == "A")
        .first()
    )
    if not section:
        section = Section(
            class_id=school_class.id,
            name="A",
            room_number="Room 201",
        )
        db.add(section)
        db.commit()
        db.refresh(section)

    physics = (
        db.query(Subject)
        .filter(Subject.class_id == school_class.id, Subject.code == "PHY-101")
        .first()
    )
    if not physics:
        physics = Subject(class_id=school_class.id, name="Physics", code="PHY-101")
        db.add(physics)
        db.commit()
        db.refresh(physics)

    # 4. Seed Default Teacher & Student Profiles
    teacher_user = user_map["teacher@nexora.internal"]
    staff_profile = (
        db.query(StaffProfile).filter(StaffProfile.user_id == teacher_user.id).first()
    )
    if not staff_profile:
        staff_profile = StaffProfile(
            user_id=teacher_user.id,
            employee_code="EMP-1001",
            department="Science",
            qualification="M.Sc. Physics",
            date_of_joining=date(2024, 6, 15),
        )
        db.add(staff_profile)
        db.commit()
        db.refresh(staff_profile)

    allocation = (
        db.query(TeacherAllocation)
        .filter(
            TeacherAllocation.staff_id == staff_profile.id,
            TeacherAllocation.subject_id == physics.id,
            TeacherAllocation.section_id == section.id,
        )
        .first()
    )
    if not allocation:
        db.add(
            TeacherAllocation(
                staff_id=staff_profile.id,
                subject_id=physics.id,
                section_id=section.id,
            )
        )
        db.commit()

    student_user = user_map["student@nexora.internal"]
    student_profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == student_user.id)
        .first()
    )
    if not student_profile:
        student_profile = StudentProfile(
            user_id=student_user.id,
            section_id=section.id,
            enrollment_number="NEX-2026-001",
            date_of_birth=date(2011, 5, 14),
            gender="MALE",
            guardian_name="Robert Hayes",
            guardian_phone="+1-555-0104",
            address="42 Oakwood Avenue",
        )
        db.add(student_profile)
        db.commit()

    # 5. Seed Baseline Monday Timetable Slot
    slot = (
        db.query(TimetableSlot)
        .filter(
            TimetableSlot.section_id == section.id,
            TimetableSlot.day_of_week == "MONDAY",
            TimetableSlot.start_time == time(9, 0),
        )
        .first()
    )
    if not slot:
        db.add(
            TimetableSlot(
                section_id=section.id,
                subject_id=physics.id,
                staff_id=staff_profile.id,
                day_of_week="MONDAY",
                start_time=time(9, 0),
                end_time=time(10, 0),
                room_number="Room 201",
            )
        )
        db.commit()

    # 6. Seed Baseline Examination & Fee Structure
    mid_term = (
        db.query(Examination)
        .filter(Examination.academic_year_id == year.id, Examination.name == "Mid-Term 2026")
        .first()
    )
    if not mid_term:
        mid_term = Examination(
            academic_year_id=year.id,
            name="Mid-Term 2026",
            term="TERM_1",
        )
        db.add(mid_term)
        db.commit()
        db.refresh(mid_term)

    exam_sched = (
        db.query(ExamSchedule)
        .filter(
            ExamSchedule.exam_id == mid_term.id,
            ExamSchedule.subject_id == physics.id,
            ExamSchedule.class_id == school_class.id,
        )
        .first()
    )
    if not exam_sched:
        db.add(
            ExamSchedule(
                exam_id=mid_term.id,
                subject_id=physics.id,
                class_id=school_class.id,
                exam_date=date(2026, 10, 15),
                start_time=time(10, 0),
                duration_minutes=120,
                maximum_marks=Decimal("100.00"),
                passing_marks=Decimal("35.00"),
            )
        )
        db.commit()

    tuition = (
        db.query(FeeStructure)
        .filter(
            FeeStructure.academic_year_id == year.id,
            FeeStructure.class_id == school_class.id,
            FeeStructure.name == "Tuition Fee Term 1",
        )
        .first()
    )
    if not tuition:
        tuition = FeeStructure(
            academic_year_id=year.id,
            class_id=school_class.id,
            name="Tuition Fee Term 1",
            amount=Decimal("1200.00"),
            due_date=date(2026, 9, 30),
        )
        db.add(tuition)
        db.commit()
        db.refresh(tuition)

    student_fee = (
        db.query(StudentFee)
        .filter(
            StudentFee.student_id == student_profile.id,
            StudentFee.fee_structure_id == tuition.id,
        )
        .first()
    )
    if not student_fee:
        db.add(
            StudentFee(
                student_id=student_profile.id,
                fee_structure_id=tuition.id,
                discount_amount=Decimal("0.00"),
                net_amount=Decimal("1200.00"),
                status="PENDING",
            )
        )
        db.commit()


if __name__ == "__main__":
    print("Initializing NEXORA Database Tables & Seed Fixtures...")
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        seed_initial_data(session)
        print("Database seeding completed successfully!")
        print("   - Default Admin: admin@nexora.internal (Pass: AdminPassword123!)")
        print("   - Default Teacher: teacher@nexora.internal (Pass: TeacherPassword123!)")
        print("   - Default Student: student@nexora.internal (Pass: StudentPassword123!)")
        print("   - Default Parent: parent@nexora.internal (Pass: ParentPassword123!)")
    finally:
        session.close()
