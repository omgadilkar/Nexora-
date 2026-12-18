import datetime as dt
from decimal import Decimal
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field

PaymentMethod = Literal["CASH", "BANK_TRANSFER", "ONLINE", "CARD"]


# --- Fee Structure Schemas ---
class FeeStructureCreate(BaseModel):
    academic_year_id: int
    class_id: int
    name: str = Field(..., min_length=2, max_length=128, examples=["Tuition Term 1"])
    amount: Decimal = Field(..., gt=0)
    due_date: dt.date


class FeeStructureRead(FeeStructureCreate):
    id: int
    created_at: dt.datetime
    updated_at: dt.datetime

    model_config = ConfigDict(from_attributes=True)


# --- Student Fee Assignment Schemas ---
class AssignFeeRequest(BaseModel):
    fee_structure_id: int
    student_id: Optional[int] = Field(
        None, description="Specify to assign to one student; omit to assign to entire class"
    )
    discount_amount: Decimal = Field(Decimal("0.00"), ge=0)


class FeePaymentRead(BaseModel):
    id: int
    student_fee_id: int
    receipt_number: str
    amount_paid: Decimal
    payment_method: str
    transaction_reference: Optional[str] = None
    payment_date: dt.datetime

    model_config = ConfigDict(from_attributes=True)


class StudentFeeItemRead(BaseModel):
    id: int
    student_id: int
    fee_structure_id: int
    fee_name: str
    due_date: dt.date
    gross_amount: float
    discount_amount: float
    net_amount: float
    amount_paid: float
    balance_due: float
    status: str
    payments: List[FeePaymentRead]


class StudentFeeLedgerResponse(BaseModel):
    student_id: int
    enrollment_number: str
    student_name: str
    total_billed: float
    total_paid: float
    total_outstanding: float
    items: List[StudentFeeItemRead]


# --- Record Payment Schemas ---
class RecordPaymentRequest(BaseModel):
    student_fee_id: int
    amount_paid: Decimal = Field(..., gt=0)
    payment_method: PaymentMethod
    transaction_reference: Optional[str] = Field(None, max_length=64)


class FeeInstitutionSummary(BaseModel):
    total_billed: float
    total_collected: float
    total_pending: float
    paid_invoices: int
    pending_invoices: int
