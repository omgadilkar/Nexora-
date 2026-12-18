import datetime as dt
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator

DayOfWeek = Literal[
    "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"
]
AttendanceStatus = Literal["PRESENT", "ABSENT", "LATE", "EXCUSED"]


# --- Timetable Schemas ---
class TimetableSlotCreate(BaseModel):
    section_id: int
    subject_id: int
    staff_id: int
    day_of_week: DayOfWeek
    start_time: dt.time
    end_time: dt.time
    room_number: Optional[str] = Field(None, max_length=32, examples=["Room 201"])

    @model_validator(mode="after")
    def validate_times(self) -> "TimetableSlotCreate":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class TimetableSlotRead(BaseModel):
    id: int
    section_id: int
    subject_id: int
    staff_id: int
    day_of_week: str
    start_time: dt.time
    end_time: dt.time
    room_number: Optional[str] = None
    created_at: dt.datetime
    updated_at: dt.datetime

    model_config = ConfigDict(from_attributes=True)


# --- Attendance Schemas ---
class AttendanceEntryItem(BaseModel):
    student_id: int
    status: AttendanceStatus
    remarks: Optional[str] = Field(None, max_length=255)


class AttendanceMarkRequest(BaseModel):
    section_id: int
    date: dt.date
    period_number: int = Field(1, ge=1, le=12)
    recorded_by_staff_id: Optional[int] = Field(
        None,
        description="Required only if an Admin without a StaffProfile records attendance",
    )
    records: List[AttendanceEntryItem] = Field(..., min_length=1)


class AttendanceRecordRead(BaseModel):
    id: int
    session_id: int
    student_id: int
    status: str
    remarks: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class AttendanceSessionRead(BaseModel):
    id: int
    section_id: int
    recorded_by_id: int
    date: dt.date
    period_number: int
    created_at: dt.datetime
    records: List[AttendanceRecordRead]

    model_config = ConfigDict(from_attributes=True)


class StudentAttendanceSummary(BaseModel):
    student_id: int
    enrollment_number: str
    student_name: str
    total_sessions: int
    present_count: int
    late_count: int
    excused_count: int
    absent_count: int
    attendance_percentage: float
    is_at_risk: bool


class AtRiskStudentItem(BaseModel):
    student_id: int
    enrollment_number: str
    student_name: str
    section_id: int
    total_sessions: int
    attendance_percentage: float
