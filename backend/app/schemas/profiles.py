from datetime import date, datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserSummary(BaseModel):
    """Embedded user account summary for student/staff profile responses."""
    id: int
    email: EmailStr
    first_name: str
    last_name: str
    phone_number: Optional[str] = None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# --- Staff / Faculty Schemas ---
class StaffCreate(BaseModel):
    """Creates both an authentication User (TEACHER role) and a StaffProfile."""
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    first_name: str = Field(..., min_length=1, max_length=64)
    last_name: str = Field(..., min_length=1, max_length=64)
    phone_number: Optional[str] = Field(None, max_length=20)
    employee_code: str = Field(..., min_length=2, max_length=32, examples=["EMP-1001"])
    department: str = Field(..., min_length=2, max_length=64, examples=["Science"])
    qualification: str = Field(..., min_length=2, max_length=128, examples=["M.Sc. Physics"])
    date_of_joining: date


class StaffUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=64)
    last_name: Optional[str] = Field(None, min_length=1, max_length=64)
    phone_number: Optional[str] = Field(None, max_length=20)
    department: Optional[str] = Field(None, min_length=2, max_length=64)
    qualification: Optional[str] = Field(None, min_length=2, max_length=128)
    is_active: Optional[bool] = None


class StaffRead(BaseModel):
    id: int
    user_id: int
    employee_code: str
    department: str
    qualification: str
    date_of_joining: date
    created_at: datetime
    updated_at: datetime
    user: UserSummary

    model_config = ConfigDict(from_attributes=True)


class StaffPaginatedResponse(BaseModel):
    total: int
    skip: int
    limit: int
    items: List[StaffRead]


# --- Student Schemas ---
class StudentCreate(BaseModel):
    """Creates both an authentication User (STUDENT role) and a StudentProfile."""
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    first_name: str = Field(..., min_length=1, max_length=64)
    last_name: str = Field(..., min_length=1, max_length=64)
    phone_number: Optional[str] = Field(None, max_length=20)
    section_id: int
    enrollment_number: str = Field(..., min_length=2, max_length=32, examples=["NEX-2026-001"])
    date_of_birth: date
    gender: Literal["MALE", "FEMALE", "OTHER"]
    guardian_name: str = Field(..., min_length=2, max_length=128)
    guardian_phone: str = Field(..., min_length=5, max_length=20)
    address: Optional[str] = None


class StudentUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=64)
    last_name: Optional[str] = Field(None, min_length=1, max_length=64)
    phone_number: Optional[str] = Field(None, max_length=20)
    section_id: Optional[int] = None
    guardian_name: Optional[str] = Field(None, min_length=2, max_length=128)
    guardian_phone: Optional[str] = Field(None, min_length=5, max_length=20)
    address: Optional[str] = None
    is_active: Optional[bool] = None


class StudentRead(BaseModel):
    id: int
    user_id: int
    section_id: int
    enrollment_number: str
    date_of_birth: date
    gender: str
    guardian_name: str
    guardian_phone: str
    address: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    user: UserSummary

    model_config = ConfigDict(from_attributes=True)


class StudentPaginatedResponse(BaseModel):
    total: int
    skip: int
    limit: int
    items: List[StudentRead]
