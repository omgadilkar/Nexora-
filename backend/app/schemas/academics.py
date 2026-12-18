from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator


# --- Academic Year Schemas ---
class AcademicYearBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=32, examples=["2026-2027"])
    start_date: date
    end_date: date
    is_current: bool = False

    @model_validator(mode="after")
    def check_dates(self) -> "AcademicYearBase":
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class AcademicYearCreate(AcademicYearBase):
    pass


class AcademicYearUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=32)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_current: Optional[bool] = None


class AcademicYearRead(AcademicYearBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Class Schemas ---
class SchoolClassBase(BaseModel):
    academic_year_id: int
    name: str = Field(..., min_length=1, max_length=64, examples=["Grade 10"])
    numerical_level: int = Field(..., ge=1, le=20, examples=[10])


class SchoolClassCreate(SchoolClassBase):
    pass


class SchoolClassUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=64)
    numerical_level: Optional[int] = Field(None, ge=1, le=20)


class SchoolClassRead(SchoolClassBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Section Schemas ---
class SectionBase(BaseModel):
    class_id: int
    name: str = Field(..., min_length=1, max_length=16, examples=["A"])
    room_number: Optional[str] = Field(None, max_length=32, examples=["Room 201"])


class SectionCreate(SectionBase):
    pass


class SectionUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=16)
    room_number: Optional[str] = Field(None, max_length=32)


class SectionRead(SectionBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Subject Schemas ---
class SubjectBase(BaseModel):
    class_id: int
    name: str = Field(..., min_length=1, max_length=128, examples=["Physics"])
    code: str = Field(..., min_length=2, max_length=32, examples=["PHY-101"])


class SubjectCreate(SubjectBase):
    pass


class SubjectRead(SubjectBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Teacher Subject Allocation Schemas ---
class TeacherAllocationBase(BaseModel):
    staff_id: int
    subject_id: int
    section_id: int


class TeacherAllocationCreate(TeacherAllocationBase):
    pass


class TeacherAllocationRead(TeacherAllocationBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
