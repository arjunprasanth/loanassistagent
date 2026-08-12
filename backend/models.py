from datetime import datetime
import json
from typing import List, Optional
from sqlalchemy import String, Integer, Float, Boolean, Text, ForeignKey, DateTime, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from database import Base

class UserRole(str, enum.Enum):
    APPLICANT = "APPLICANT"
    UNDERWRITER = "UNDERWRITER"

class ApplicationStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    DOCS_PENDING = "DOCS_PENDING"
    PROCESSING = "PROCESSING"
    AUTO_CLEARED = "AUTO_CLEARED"
    ESCALATED_UNDERWRITING = "ESCALATED_UNDERWRITING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"

class DocumentType(str, enum.Enum):
    ID_PROOF = "ID_PROOF"
    INCOME_STUB = "INCOME_STUB"
    BANK_STATEMENT = "BANK_STATEMENT"
    TAX_RETURN = "TAX_RETURN"

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    role: Mapped[UserRole] = mapped_column(SQLEnum(UserRole), default=UserRole.APPLICANT, nullable=False)
    mfa_secret: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    applications: Mapped[List["Application"]] = relationship("Application", back_populates="user")

class LoanProduct(Base):
    __tablename__ = "loan_products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False) # e.g. Personal, Auto, Mortgage, Business
    apr: Mapped[float] = mapped_column(Float, nullable=False) # e.g. 7.5
    min_amount: Mapped[float] = mapped_column(Float, nullable=False)
    max_amount: Mapped[float] = mapped_column(Float, nullable=False)
    max_tenor_months: Mapped[int] = mapped_column(Integer, nullable=False)
    min_credit_score: Mapped[int] = mapped_column(Integer, nullable=False) # e.g. 620
    max_dti_ratio: Mapped[float] = mapped_column(Float, nullable=False) # e.g. 43.0
    description: Mapped[str] = mapped_column(Text, nullable=False)
    features_json: Mapped[str] = mapped_column(Text, default="[]")

    requirements: Mapped[List["LoanRequirement"]] = relationship("LoanRequirement", back_populates="product")
    applications: Mapped[List["Application"]] = relationship("Application", back_populates="product")

class LoanRequirement(Base):
    __tablename__ = "loan_requirements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(Integer, ForeignKey("loan_products.id"), nullable=False)
    doc_type: Mapped[DocumentType] = mapped_column(SQLEnum(DocumentType), nullable=False)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    product: Mapped["LoanProduct"] = relationship("LoanProduct", back_populates="requirements")

class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(Integer, ForeignKey("loan_products.id"), nullable=False)
    status: Mapped[ApplicationStatus] = mapped_column(SQLEnum(ApplicationStatus), default=ApplicationStatus.DRAFT)
    
    requested_amount: Mapped[float] = mapped_column(Float, nullable=False)
    tenor_months: Mapped[int] = mapped_column(Integer, nullable=False)
    stated_monthly_income: Mapped[float] = mapped_column(Float, nullable=False)
    stated_monthly_debts: Mapped[float] = mapped_column(Float, default=0.0)
    loan_purpose: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    verified_monthly_income: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    calculated_dti: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    credit_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    risk_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True) # 0-100 scale

    pre_score_rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    underwriter_decision_rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    adverse_action_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user: Mapped["User"] = relationship("User", back_populates="applications")
    product: Mapped["LoanProduct"] = relationship("LoanProduct", back_populates="applications")
    documents: Mapped[List["UploadedDocument"]] = relationship("UploadedDocument", back_populates="application")
    audit_logs: Mapped[List["ApplicationAuditLog"]] = relationship("ApplicationAuditLog", back_populates="application")

class UploadedDocument(Base):
    __tablename__ = "uploaded_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[int] = mapped_column(Integer, ForeignKey("applications.id"), nullable=False)
    doc_type: Mapped[DocumentType] = mapped_column(SQLEnum(DocumentType), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_content_mock: Mapped[Optional[str]] = mapped_column(Text, nullable=True) # Text content for mock OCR
    status: Mapped[str] = mapped_column(String(50), default="VALIDATED")
    extracted_data_json: Mapped[str] = mapped_column(Text, default="{}")
    verification_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    application: Mapped["Application"] = relationship("Application", back_populates="documents")

class ApplicationAuditLog(Base):
    __tablename__ = "application_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[int] = mapped_column(Integer, ForeignKey("applications.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False) # e.g. DOC_VALIDATION, BUREAU_PULL, ELIGIBILITY_PRECHECK, ROUTING_DECISION
    tool_name: Mapped[str] = mapped_column(String(100), nullable=False) # e.g. GeminiOCRTool, CreditBureauAPI, RuleEngine
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    decision_factors_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    application: Mapped["Application"] = relationship("Application", back_populates="audit_logs")
