import datetime as dt
from decimal import Decimal
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator

ExamTerm = Literal["TERM_1", "TERM_2", "ANNUAL"]


# --- Examination Schemas ---
class ExaminationCreate(BaseModel):
    academic_year_id: int
    name: str = Field(..., min_length=2, max_length=128, examples=["Mid-Term 2026"])
    term: ExamTerm


class ExaminationRead(ExaminationCreate):
    id: int
    created_at: dt.datetime
    updated_at: dt.datetime

    model_config = ConfigDict(from_attributes=True)


# --- Exam Schedule Schemas ---
class ExamScheduleCreate(BaseModel):
    exam_id: int
    subject_id: int
    class_id: int
    exam_date: dt.date
    start_time: dt.time
    duration_minutes: int = Field(..., ge=15, le=360)
    maximum_marks: Decimal = Field(..., gt=0, le=500)
    passing_marks: Decimal = Field(..., ge=0)

    @model_validator(mode="after")
    def validate_marks(self) -> "ExamScheduleCreate":
        if self.passing_marks > self.maximum_marks:
            raise ValueError("passing_marks cannot exceed maximum_marks")
        return self


class ExamScheduleRead(ExamScheduleCreate):
    id: int
    created_at: dt.datetime
    updated_at: dt.datetime

    model_config = ConfigDict(from_attributes=True)


# --- Batch Marks Entry ---
class MarkEntryItem(BaseModel):
    student_id: int
    marks_obtained: Decimal = Field(..., ge=0)
    remarks: Optional[str] = Field(None, max_length=255)


class BatchMarksRequest(BaseModel):
    exam_schedule_id: int
    entries: List[MarkEntryItem] = Field(..., min_length=1)


class ExamResultRead(BaseModel):
    id: int
    exam_schedule_id: int
    student_id: int
    marks_obtained: Decimal
    grade: str
    remarks: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# --- Report Card Schemas ---
class ReportCardSubjectItem(BaseModel):
    subject_name: str
    subject_code: str
    marks_obtained: float
    maximum_marks: float
    passing_marks: float
    grade: str
    passed: bool
    remarks: Optional[str] = None


class StudentReportCard(BaseModel):
    student_id: int
    enrollment_number: str
    student_name: str
    exam_id: int
    exam_name: str
    subjects: List[ReportCardSubjectItem]
    total_obtained: float
    total_maximum: float
    percentage: float
    gpa: float
    overall_grade: str
    passed: bool
