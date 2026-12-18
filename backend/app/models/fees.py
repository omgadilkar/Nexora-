import datetime as dt
from decimal import Decimal
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base_class import Base

if TYPE_CHECKING:
    from app.models.academics import AcademicYear, SchoolClass
    from app.models.profiles import StudentProfile


class FeeStructure(Base):
    """Institutional fee category and tariff defined per class and academic year."""

    __tablename__ = "fee_structures"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    academic_year_id: Mapped[int] = mapped_column(
        ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    class_id: Mapped[int] = mapped_column(
        ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    due_date: Mapped[dt.date] = mapped_column(Date, nullable=False)

    # Relationships
    academic_year: Mapped["AcademicYear"] = relationship("AcademicYear")
    school_class: Mapped["SchoolClass"] = relationship("SchoolClass")
    student_fees: Mapped[List["StudentFee"]] = relationship(
        "StudentFee", back_populates="fee_structure"
    )


class StudentFee(Base):
    """Individual student billing ledger item."""

    __tablename__ = "student_fees"
    __table_args__ = (
        UniqueConstraint(
            "student_id", "fee_structure_id", name="uq_student_fee_structure"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("student_profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    fee_structure_id: Mapped[int] = mapped_column(
        ForeignKey("fee_structures.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    net_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), default="PENDING", nullable=False, index=True
    )

    # Relationships
    student: Mapped["StudentProfile"] = relationship("StudentProfile")
    fee_structure: Mapped["FeeStructure"] = relationship(
        "FeeStructure", back_populates="student_fees"
    )
    payments: Mapped[List["FeePayment"]] = relationship(
        "FeePayment", back_populates="student_fee"
    )


class FeePayment(Base):
    """Immutable financial payment transaction and generated receipt."""

    __tablename__ = "fee_payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_fee_id: Mapped[int] = mapped_column(
        ForeignKey("student_fees.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    receipt_number: Mapped[str] = mapped_column(
        String(32), unique=True, index=True, nullable=False
    )
    amount_paid: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    payment_method: Mapped[str] = mapped_column(String(32), nullable=False)
    transaction_reference: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True
    )
    payment_date: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), server_default=func.now(), nullable=False
    )

    # Relationships
    student_fee: Mapped["StudentFee"] = relationship(
        "StudentFee", back_populates="payments"
    )
