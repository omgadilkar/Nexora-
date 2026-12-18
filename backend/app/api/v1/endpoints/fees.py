from decimal import Decimal
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from app.api.deps import get_current_user, require_role
from app.db.session import get_db
from app.models.academics import AcademicYear, SchoolClass, Section
from app.models.fees import FeePayment, FeeStructure, StudentFee
from app.models.profiles import StudentProfile
from app.models.user import User
from app.schemas.fees import (
    AssignFeeRequest,
    FeeInstitutionSummary,
    FeePaymentRead,
    FeeStructureCreate,
    FeeStructureRead,
    RecordPaymentRequest,
    StudentFeeItemRead,
    StudentFeeLedgerResponse,
)

router = APIRouter()


def _generate_receipt_number(db: Session, year_num: int) -> str:
    """Generates a unique sequential receipt number such as REC-2026-0001."""
    count = db.query(FeePayment).count() + 1
    while True:
        candidate = f"REC-{year_num}-{count:04d}"
        if not db.query(FeePayment).filter(FeePayment.receipt_number == candidate).first():
            return candidate
        count += 1


def _build_fee_item(sf: StudentFee) -> StudentFeeItemRead:
    paid = sum((p.amount_paid for p in sf.payments), Decimal("0.00"))
    balance = max(sf.net_amount - paid, Decimal("0.00"))
    return StudentFeeItemRead(
        id=sf.id,
        student_id=sf.student_id,
        fee_structure_id=sf.fee_structure_id,
        fee_name=sf.fee_structure.name,
        due_date=sf.fee_structure.due_date,
        gross_amount=float(sf.fee_structure.amount),
        discount_amount=float(sf.discount_amount),
        net_amount=float(sf.net_amount),
        amount_paid=float(paid),
        balance_due=float(balance),
        status=sf.status,
        payments=[FeePaymentRead.model_validate(p) for p in sf.payments],
    )


# --- Fee Structures ---
@router.post(
    "/structures",
    response_model=FeeStructureRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Fee Structure",
)
def create_fee_structure(
    payload: FeeStructureCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> FeeStructure:
    """Define a class fee category and tariff (Admin only)."""
    if not db.query(AcademicYear).filter(AcademicYear.id == payload.academic_year_id).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Academic year not found")

    if not db.query(SchoolClass).filter(SchoolClass.id == payload.class_id).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")

    fs = FeeStructure(**payload.model_dump())
    db.add(fs)
    db.commit()
    db.refresh(fs)
    return fs


@router.get(
    "/structures",
    response_model=List[FeeStructureRead],
    summary="List Fee Structures",
)
def list_fee_structures(
    class_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[FeeStructure]:
    """List institutional fee structures."""
    query = db.query(FeeStructure)
    if class_id is not None:
        query = query.filter(FeeStructure.class_id == class_id)
    return query.order_by(FeeStructure.due_date.asc()).all()


# --- Assign Fees to Student(s) ---
@router.post(
    "/assign",
    response_model=List[StudentFeeItemRead],
    status_code=status.HTTP_201_CREATED,
    summary="Assign Fee Structure to Student or Entire Class",
)
def assign_fee(
    payload: AssignFeeRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> List[StudentFeeItemRead]:
    """Assign a fee structure to an individual student or all students in the target class."""
    fs = db.query(FeeStructure).filter(FeeStructure.id == payload.fee_structure_id).first()
    if not fs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Fee structure not found"
        )

    if payload.discount_amount > fs.amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Discount amount cannot exceed fee amount",
        )

    if payload.student_id is not None:
        student = db.query(StudentProfile).filter(StudentProfile.id == payload.student_id).first()
        if not student:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
        target_students = [student]
    else:
        target_students = (
            db.query(StudentProfile)
            .join(StudentProfile.section)
            .filter(Section.class_id == fs.class_id)
            .all()
        )
        if not target_students:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No enrolled students found in this class",
            )

    net = fs.amount - payload.discount_amount
    initial_status = "PAID" if net == Decimal("0.00") else "PENDING"
    created_ids: List[int] = []

    for student in target_students:
        existing = (
            db.query(StudentFee)
            .filter(
                StudentFee.student_id == student.id,
                StudentFee.fee_structure_id == fs.id,
            )
            .first()
        )
        if existing:
            continue
        sf = StudentFee(
            student_id=student.id,
            fee_structure_id=fs.id,
            discount_amount=payload.discount_amount,
            net_amount=net,
            status=initial_status,
        )
        db.add(sf)
        db.flush()
        created_ids.append(sf.id)

    db.commit()
    if not created_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Fee structure is already assigned to the target student(s)",
        )

    created_fees = (
        db.query(StudentFee)
        .options(
            joinedload(StudentFee.fee_structure),
            joinedload(StudentFee.payments),
        )
        .filter(StudentFee.id.in_(created_ids))
        .all()
    )
    return [_build_fee_item(sf) for sf in created_fees]


# --- Student Dues Ledger ---
@router.get(
    "/student-dues/{student_id}",
    response_model=StudentFeeLedgerResponse,
    summary="Get Student Fee Ledger & Receipts",
)
def get_student_dues(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StudentFeeLedgerResponse:
    """View fee bills, payment history, and remaining dues for a student."""
    student = (
        db.query(StudentProfile)
        .options(joinedload(StudentProfile.user))
        .filter(StudentProfile.id == student_id)
        .first()
    )
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    role_name = current_user.role.name if current_user.role else ""
    if role_name != "ADMIN" and student.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this student's fee ledger",
        )

    fees = (
        db.query(StudentFee)
        .options(
            joinedload(StudentFee.fee_structure),
            joinedload(StudentFee.payments),
        )
        .filter(StudentFee.student_id == student_id)
        .all()
    )

    items = [_build_fee_item(sf) for sf in fees]
    total_billed = round(sum(i.net_amount for i in items), 2)
    total_paid = round(sum(i.amount_paid for i in items), 2)
    total_outstanding = round(sum(i.balance_due for i in items), 2)

    return StudentFeeLedgerResponse(
        student_id=student.id,
        enrollment_number=student.enrollment_number,
        student_name=f"{student.user.first_name} {student.user.last_name}",
        total_billed=total_billed,
        total_paid=total_paid,
        total_outstanding=total_outstanding,
        items=items,
    )


# --- Record Payment & Issue Receipt ---
@router.post(
    "/payments",
    response_model=FeePaymentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record Fee Payment & Generate Receipt",
)
def record_fee_payment(
    payload: RecordPaymentRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> FeePayment:
    """Record a payment against a student fee invoice and issue a unique receipt (Admin only)."""
    sf = (
        db.query(StudentFee)
        .options(joinedload(StudentFee.payments), joinedload(StudentFee.fee_structure))
        .filter(StudentFee.id == payload.student_fee_id)
        .first()
    )
    if not sf:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Student fee invoice not found"
        )

    already_paid = sum((p.amount_paid for p in sf.payments), Decimal("0.00"))
    remaining = sf.net_amount - already_paid
    if remaining <= Decimal("0.00"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This fee invoice is already paid in full",
        )

    if payload.amount_paid > remaining:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Payment ({payload.amount_paid}) exceeds remaining balance ({remaining})",
        )

    receipt_no = _generate_receipt_number(db, sf.fee_structure.due_date.year)
    payment = FeePayment(
        student_fee_id=sf.id,
        receipt_number=receipt_no,
        amount_paid=payload.amount_paid,
        payment_method=payload.payment_method,
        transaction_reference=payload.transaction_reference,
    )
    db.add(payment)

    new_paid_total = already_paid + payload.amount_paid
    sf.status = "PAID" if new_paid_total >= sf.net_amount else "PARTIAL"

    db.commit()
    db.refresh(payment)
    return payment


# --- Institution Fee Summary ---
@router.get(
    "/summary",
    response_model=FeeInstitutionSummary,
    summary="Get Institution Fee Summary",
)
def get_fee_summary(
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["ADMIN"])),
) -> FeeInstitutionSummary:
    """Compute institution-wide billed, collected, and pending fees (Admin only)."""
    fees = db.query(StudentFee).options(joinedload(StudentFee.payments)).all()
    total_billed = Decimal("0.00")
    total_collected = Decimal("0.00")
    paid_invoices = 0
    pending_invoices = 0

    for sf in fees:
        total_billed += sf.net_amount
        paid = sum((p.amount_paid for p in sf.payments), Decimal("0.00"))
        total_collected += paid
        if sf.status == "PAID":
            paid_invoices += 1
        else:
            pending_invoices += 1

    total_pending = max(total_billed - total_collected, Decimal("0.00"))
    return FeeInstitutionSummary(
        total_billed=float(total_billed),
        total_collected=float(total_collected),
        total_pending=float(total_pending),
        paid_invoices=paid_invoices,
        pending_invoices=pending_invoices,
    )
