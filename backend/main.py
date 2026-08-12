from fastapi import FastAPI, Depends, HTTPException, File, UploadFile, Form, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict, Any
from dotenv import load_dotenv
import os
import json

from database import engine, get_db, Base
from models import User, UserRole, LoanProduct, LoanRequirement, Application, ApplicationStatus, UploadedDocument, ApplicationAuditLog, DocumentType
from seed_data import seed_data
from agents.loan_agent import LoanApplicationAgent
from agents.document_ocr import DocumentOCRService

load_dotenv()

# Initialize DB tables and seed data on startup
Base.metadata.create_all(bind=engine)
try:
    seed_data()
except Exception as e:
    print(f"Seed data notice: {e}")

app = FastAPI(title="Agentic Loan / Credit Application Assistant API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------------------------------------------------
# Request & Response Schemas
# --------------------------------------------------------------------------
class LoginRequest(BaseModel):
    email: str
    password: str

class MfaVerifyRequest(BaseModel):
    email: str
    mfa_code: str

class ApplicationCreateRequest(BaseModel):
    user_id: int
    product_id: int
    requested_amount: float
    tenor_months: int
    stated_monthly_income: float
    stated_monthly_debts: float = 0.0
    loan_purpose: Optional[str] = "General Personal Expense"

class UnderwriterDecisionRequest(BaseModel):
    decision: str # "APPROVED" or "REJECTED"
    rationale: str
    adverse_action_reason: Optional[str] = None

# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------
@app.get("/")
def read_root():
    return {"message": "Agentic Loan Assistant API Server Running", "status": "online"}

# --- Auth & MFA ---
@app.post("/api/auth/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user or user.password_hash != req.password:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    
    return {
        "mfa_required": True,
        "email": user.email,
        "message": f"MFA authentication code sent to user phone/email. Enter '123456' or any 6-digit code for demo verification."
    }

@app.post("/api/auth/verify-mfa")
def verify_mfa(req: MfaVerifyRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    
    if len(req.mfa_code) != 6 or not req.mfa_code.isdigit():
        raise HTTPException(status_code=400, detail="Invalid MFA code format. Enter a 6-digit OTP.")
    
    return {
        "token": f"mock-jwt-token-{user.id}-{user.role.value}",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role.value,
            "phone": user.phone
        }
    }

# --- Products & Requirements ---
@app.get("/api/loans/products")
def get_loan_products(db: Session = Depends(get_db)):
    products = db.query(LoanProduct).all()
    results = []
    for p in products:
        results.append({
            "id": p.id,
            "title": p.title,
            "category": p.category,
            "apr": p.apr,
            "min_amount": p.min_amount,
            "max_amount": p.max_amount,
            "max_tenor_months": p.max_tenor_months,
            "min_credit_score": p.min_credit_score,
            "max_dti_ratio": p.max_dti_ratio,
            "description": p.description,
            "features": json.loads(p.features_json) if p.features_json else []
        })
    return results

@app.get("/api/loans/products/{product_id}/requirements")
def get_product_requirements(product_id: int, db: Session = Depends(get_db)):
    reqs = db.query(LoanRequirement).filter(LoanRequirement.product_id == product_id).all()
    return [{
        "id": r.id,
        "product_id": r.product_id,
        "doc_type": r.doc_type.value,
        "title": r.title,
        "is_mandatory": r.is_mandatory,
        "description": r.description
    } for r in reqs]

# --- Applications & Agent Evaluation ---
@app.post("/api/applications/create")
def create_application(req: ApplicationCreateRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == req.user_id).first()
    product = db.query(LoanProduct).filter(LoanProduct.id == req.product_id).first()
    if not user or not product:
        raise HTTPException(status_code=404, detail="User or Loan Product not found.")

    new_app = Application(
        user_id=user.id,
        product_id=product.id,
        status=ApplicationStatus.DOCS_PENDING,
        requested_amount=req.requested_amount,
        tenor_months=req.tenor_months,
        stated_monthly_income=req.stated_monthly_income,
        stated_monthly_debts=req.stated_monthly_debts,
        loan_purpose=req.loan_purpose
    )
    db.add(new_app)
    db.commit()
    db.refresh(new_app)

    # Initial audit log
    audit = ApplicationAuditLog(
        application_id=new_app.id,
        event_type="APPLICATION_CREATED",
        tool_name="ApplicationIntakeStudio",
        summary=f"Application initialized for {product.title} (${req.requested_amount:,.2f}).",
        details_json=json.dumps(req.dict()),
        decision_factors_json=json.dumps({"stated_income": req.stated_monthly_income, "stated_debts": req.stated_monthly_debts})
    )
    db.add(audit)
    db.commit()

    return {"application_id": new_app.id, "status": new_app.status.value, "message": "Application created successfully."}

@app.post("/api/applications/{app_id}/upload-doc")
async def upload_document(
    app_id: int,
    doc_type: str = Form(...),
    file: Optional[UploadFile] = File(None),
    mock_content: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    app_obj = db.query(Application).filter(Application.id == app_id).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found.")

    file_name = file.filename if file else f"Uploaded_{doc_type}.pdf"
    content_str = mock_content or (await file.read()).decode("utf-8", errors="ignore") if file else f"Sample {doc_type} document text payload"

    # Run instant OCR validation preview
    ocr_result = DocumentOCRService.extract_document_data(doc_type, file_name, content_str)

    # Create document record
    doc_record = UploadedDocument(
        application_id=app_id,
        doc_type=DocumentType(doc_type),
        file_name=file_name,
        file_content_mock=content_str,
        status="VALIDATED" if ocr_result.get("legibility_score", 0) >= 70 else "NEEDS_REVIEW",
        extracted_data_json=json.dumps(ocr_result),
        verification_notes=f"Legibility score: {ocr_result.get('legibility_score')}%"
    )
    db.add(doc_record)

    # Log audit event
    audit = ApplicationAuditLog(
        application_id=app_id,
        event_type="DOC_UPLOADED",
        tool_name="GeminiOCRTool",
        summary=f"Uploaded and OCR parsed document: {file_name} ({doc_type}).",
        details_json=json.dumps(ocr_result),
        decision_factors_json=json.dumps({"legibility_score": ocr_result.get("legibility_score")})
    )
    db.add(audit)
    db.commit()

    return {
        "message": "Document uploaded and OCR analyzed.",
        "document_id": doc_record.id,
        "ocr_result": ocr_result
    }

@app.post("/api/applications/{app_id}/evaluate")
def evaluate_application(app_id: int, db: Session = Depends(get_db)):
    agent = LoanApplicationAgent(db)
    try:
        res = agent.evaluate_application(app_id)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent evaluation failed: {str(e)}")

@app.get("/api/applications/{app_id}")
def get_application_detail(app_id: int, db: Session = Depends(get_db)):
    app_obj = db.query(Application).filter(Application.id == app_id).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found.")

    docs = db.query(UploadedDocument).filter(UploadedDocument.application_id == app_id).all()
    audits = db.query(ApplicationAuditLog).filter(ApplicationAuditLog.application_id == app_id).order_by(ApplicationAuditLog.created_at.asc()).all()

    return {
        "id": app_obj.id,
        "user": {
            "id": app_obj.user.id,
            "full_name": app_obj.user.full_name,
            "email": app_obj.user.email,
            "phone": app_obj.user.phone
        },
        "product": {
            "id": app_obj.product.id,
            "title": app_obj.product.title,
            "category": app_obj.product.category,
            "apr": app_obj.product.apr,
            "max_dti_ratio": app_obj.product.max_dti_ratio,
            "min_credit_score": app_obj.product.min_credit_score
        },
        "status": app_obj.status.value,
        "requested_amount": app_obj.requested_amount,
        "tenor_months": app_obj.tenor_months,
        "stated_monthly_income": app_obj.stated_monthly_income,
        "stated_monthly_debts": app_obj.stated_monthly_debts,
        "loan_purpose": app_obj.loan_purpose,
        "verified_monthly_income": app_obj.verified_monthly_income,
        "calculated_dti": app_obj.calculated_dti,
        "credit_score": app_obj.credit_score,
        "risk_score": app_obj.risk_score,
        "pre_score_rationale": app_obj.pre_score_rationale,
        "underwriter_decision_rationale": app_obj.underwriter_decision_rationale,
        "adverse_action_reason": app_obj.adverse_action_reason,
        "created_at": app_obj.created_at.isoformat(),
        "updated_at": app_obj.updated_at.isoformat(),
        "documents": [{
            "id": d.id,
            "doc_type": d.doc_type.value,
            "file_name": d.file_name,
            "status": d.status,
            "extracted_data": json.loads(d.extracted_data_json) if d.extracted_data_json else {},
            "verification_notes": d.verification_notes
        } for d in docs],
        "audit_logs": [{
            "id": a.id,
            "event_type": a.event_type,
            "tool_name": a.tool_name,
            "summary": a.summary,
            "details": json.loads(a.details_json) if a.details_json else {},
            "decision_factors": json.loads(a.decision_factors_json) if a.decision_factors_json else {},
            "created_at": a.created_at.isoformat()
        } for a in audits]
    }

@app.get("/api/applications/user/{user_id}")
def get_user_applications(user_id: int, db: Session = Depends(get_db)):
    apps = db.query(Application).filter(Application.user_id == user_id).all()
    return [{
        "id": a.id,
        "product_title": a.product.title,
        "requested_amount": a.requested_amount,
        "status": a.status.value,
        "created_at": a.created_at.isoformat()
    } for a in apps]

# --- Underwriter Dashboard & Decisions ---
@app.get("/api/underwriter/applications")
def get_underwriter_queue(status_filter: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Application)
    if status_filter and status_filter != "ALL":
        query = query.filter(Application.status == status_filter)
    
    apps = query.order_by(Application.updated_at.desc()).all()
    results = []
    for a in apps:
        results.append({
            "id": a.id,
            "applicant_name": a.user.full_name,
            "applicant_email": a.user.email,
            "product_title": a.product.title,
            "requested_amount": a.requested_amount,
            "status": a.status.value,
            "calculated_dti": a.calculated_dti,
            "credit_score": a.credit_score,
            "risk_score": a.risk_score,
            "created_at": a.created_at.isoformat(),
            "updated_at": a.updated_at.isoformat()
        })
    return results

@app.post("/api/underwriter/applications/{app_id}/decision")
def record_underwriter_decision(app_id: int, req: UnderwriterDecisionRequest, db: Session = Depends(get_db)):
    app_obj = db.query(Application).filter(Application.id == app_id).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found.")

    new_status = ApplicationStatus.APPROVED if req.decision.upper() == "APPROVED" else ApplicationStatus.REJECTED
    app_obj.status = new_status
    app_obj.underwriter_decision_rationale = req.rationale
    if new_status == ApplicationStatus.REJECTED:
        app_obj.adverse_action_reason = req.adverse_action_reason or req.rationale

    # Immutable Audit Log for Underwriter Final Decision
    audit = ApplicationAuditLog(
        application_id=app_id,
        event_type="HUMAN_UNDERWRITER_SIGN_OFF",
        tool_name="UnderwriterCommandCenter",
        summary=f"Underwriter decision finalized: {new_status.value}. Rationale: {req.rationale}",
        details_json=json.dumps({"decision": new_status.value, "rationale": req.rationale}),
        decision_factors_json=json.dumps({"human_override": True, "adverse_notice": app_obj.adverse_action_reason})
    )
    db.add(audit)
    db.commit()
    db.refresh(app_obj)

    return {
        "message": f"Application {app_id} marked as {new_status.value}.",
        "application_id": app_id,
        "status": app_obj.status.value,
        "rationale": app_obj.underwriter_decision_rationale
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
