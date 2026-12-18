from fastapi import APIRouter
from app.api.v1.endpoints import (
    health,
    auth,
    academics,
    students,
    staff,
    timetable,
    attendance,
    exams,
    fees,
    reports,
)

api_router = APIRouter()

# Register modular sub-routers
api_router.include_router(health.router, prefix="/health", tags=["System Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(academics.router, prefix="/academics", tags=["Academics & Structure"])
api_router.include_router(students.router, prefix="/students", tags=["Student Management"])
api_router.include_router(staff.router, prefix="/staff", tags=["Staff & Faculty"])
api_router.include_router(timetable.router, prefix="/timetable", tags=["Timetable & Scheduling"])
api_router.include_router(attendance.router, prefix="/attendance", tags=["Attendance Engine"])
api_router.include_router(exams.router, prefix="/exams", tags=["Examinations & Report Cards"])
api_router.include_router(fees.router, prefix="/fees", tags=["Fee Management & Receipts"])
api_router.include_router(reports.router, prefix="/reports", tags=["Reports & Dashboard KPIs"])
