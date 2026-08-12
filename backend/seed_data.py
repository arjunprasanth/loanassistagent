import json
from database import engine, SessionLocal, Base
from models import User, UserRole, LoanProduct, LoanRequirement, DocumentType, Application, ApplicationStatus, ApplicationAuditLog, UploadedDocument

def init_db():
    Base.metadata.create_all(bind=engine)

def seed_data():
    init_db()
    db = SessionLocal()
    try:
        # Check if users already exist
        if db.query(User).count() > 0:
            print("Database already seeded.")
            return

        print("Seeding database...")

        # 1. Users
        applicant = User(
            email="applicant@bank.com",
            password_hash="password123",
            full_name="Alex Morgan",
            phone="+1 (555) 234-5678",
            role=UserRole.APPLICANT,
            mfa_enabled=True,
            mfa_secret="JBSWY3DPEHPK3PXP"
        )
        underwriter = User(
            email="underwriter@bank.com",
            password_hash="password123",
            full_name="Sarah Jenkins (Senior Underwriter)",
            phone="+1 (555) 987-6543",
            role=UserRole.UNDERWRITER,
            mfa_enabled=True,
            mfa_secret="KNSXG4TBNFZXGYL3"
        )
        db.add_all([applicant, underwriter])
        db.commit()

        # 2. Loan Products
        p1 = LoanProduct(
            title="Personal Express Loan",
            category="Personal",
            apr=8.5,
            min_amount=1000.0,
            max_amount=35000.0,
            max_tenor_months=60,
            min_credit_score=640,
            max_dti_ratio=40.0,
            description="Fast personal financing for debt consolidation, major purchases, or emergency expenses with fixed monthly payments.",
            features_json=json.dumps(["No prepayment penalty", "Instant pre-qualification", "Same-day funding potential"])
        )
        p2 = LoanProduct(
            title="Auto Advantage Loan",
            category="Auto",
            apr=5.9,
            min_amount=5000.0,
            max_amount=75000.0,
            max_tenor_months=72,
            min_credit_score=620,
            max_dti_ratio=45.0,
            description="Competitive rate auto financing for new or used vehicles with streamlined online verification.",
            features_json=json.dumps(["Low interest rates", "Up to 100% financing", "Flexible 36-72 month terms"])
        )
        p3 = LoanProduct(
            title="Prime Home Mortgage",
            category="Mortgage",
            apr=6.2,
            min_amount=100000.0,
            max_amount=1200000.0,
            max_tenor_months=360,
            min_credit_score=680,
            max_dti_ratio=36.0,
            description="Fixed and adjustable rate home mortgages designed for home purchases or primary residence refinancing.",
            features_json=json.dumps(["30-Year Fixed Term", "ECOA Compliant Underwriting", "Dedicated Loan Specialist"])
        )
        p4 = LoanProduct(
            title="Small Business Growth Credit",
            category="Business",
            apr=9.2,
            min_amount=20000.0,
            max_amount=500000.0,
            max_tenor_months=120,
            min_credit_score=660,
            max_dti_ratio=42.0,
            description="Capital loan for small business expansion, equipment procurement, and working capital boost.",
            features_json=json.dumps(["Working capital support", "Structured repayment schedules", "Custom collateral evaluation"])
        )
        db.add_all([p1, p2, p3, p4])
        db.commit()

        # 3. Loan Requirements
        reqs = [
            # Personal
            LoanRequirement(product_id=p1.id, doc_type=DocumentType.ID_PROOF, title="Government Issued ID", is_mandatory=True, description="Driver's License, Passport, or State ID card (Front & Back)"),
            LoanRequirement(product_id=p1.id, doc_type=DocumentType.INCOME_STUB, title="Recent Pay Stub", is_mandatory=True, description="Most recent pay stub within last 30 days showing year-to-date income"),
            LoanRequirement(product_id=p1.id, doc_type=DocumentType.BANK_STATEMENT, title="Bank Statements (2 Months)", is_mandatory=True, description="Last 60 days bank statements showing primary income deposits"),

            # Auto
            LoanRequirement(product_id=p2.id, doc_type=DocumentType.ID_PROOF, title="Government Issued ID", is_mandatory=True, description="Valid Driver's License"),
            LoanRequirement(product_id=p2.id, doc_type=DocumentType.INCOME_STUB, title="Proof of Income", is_mandatory=True, description="Recent pay stub or W-2 form"),
            LoanRequirement(product_id=p2.id, doc_type=DocumentType.BANK_STATEMENT, title="Bank Statement", is_mandatory=True, description="Recent bank statement proving active checking account"),

            # Mortgage
            LoanRequirement(product_id=p3.id, doc_type=DocumentType.ID_PROOF, title="Government Issued ID", is_mandatory=True, description="Passport or State Photo ID"),
            LoanRequirement(product_id=p3.id, doc_type=DocumentType.INCOME_STUB, title="2 Years W-2 / Paystubs", is_mandatory=True, description="Recent 30-day paystubs and last 2 years W-2 statements"),
            LoanRequirement(product_id=p3.id, doc_type=DocumentType.BANK_STATEMENT, title="3 Months Bank Statements", is_mandatory=True, description="Complete bank statements for checking, savings, or investment accounts"),
            LoanRequirement(product_id=p3.id, doc_type=DocumentType.TAX_RETURN, title="2 Years Federal Tax Returns", is_mandatory=True, description="Signed federal tax returns (Form 1040) with all schedules"),

            # Business
            LoanRequirement(product_id=p4.id, doc_type=DocumentType.ID_PROOF, title="Owner Government ID", is_mandatory=True, description="Valid photo ID of primary business owner (>20% stake)"),
            LoanRequirement(product_id=p4.id, doc_type=DocumentType.BANK_STATEMENT, title="6 Months Business Bank Statements", is_mandatory=True, description="Official business bank statement showing revenue flow"),
            LoanRequirement(product_id=p4.id, doc_type=DocumentType.TAX_RETURN, title="Business & Personal Tax Returns", is_mandatory=True, description="Most recent 2 years business federal tax returns"),
        ]
        db.add_all(reqs)
        db.commit()

        # 4. Seed a sample application for testing
        demo_app = Application(
            user_id=applicant.id,
            product_id=p1.id,
            status=ApplicationStatus.AUTO_CLEARED,
            requested_amount=15000.0,
            tenor_months=36,
            stated_monthly_income=7500.0,
            stated_monthly_debts=1200.0,
            loan_purpose="Debt Consolidation",
            verified_monthly_income=7650.0,
            calculated_dti=21.1,
            credit_score=745,
            risk_score=15, # low risk
            pre_score_rationale="Approved for expedited underwriter sign-off. Verified monthly income ($7,650.00) exceeds stated income ($7,500.00). Calculated DTI is 21.1% (well within 40.0% max limit). Credit bureau score is 745 (above 640 minimum threshold). No fraud flags detected.",
            underwriter_decision_rationale=None,
            adverse_action_reason=None
        )
        db.add(demo_app)
        db.commit()

        # Seed audit log for demo app
        audit1 = ApplicationAuditLog(
            application_id=demo_app.id,
            event_type="DOC_VALIDATION",
            tool_name="GeminiOCRTool",
            summary="Validated Paystub and Bank Statement. Verified Monthly Gross Income: $7,650.00.",
            details_json=json.dumps({"stated_income": 7500, "verified_income": 7650, "discrepancy_pct": +2.0}),
            decision_factors_json=json.dumps({"paystub_legibility": "100%", "name_match": "MATCH", "employer": "TechCorp Global"})
        )
        audit2 = ApplicationAuditLog(
            application_id=demo_app.id,
            event_type="BUREAU_PULL",
            tool_name="ExperianCreditAPI",
            summary="Retrieved credit bureau score (745) and zero derogatory marks.",
            details_json=json.dumps({"bureau": "Experian", "credit_score": 745, "open_lines": 6, "delinquencies_30d": 0}),
            decision_factors_json=json.dumps({"credit_threshold": 640, "passed": True})
        )
        audit3 = ApplicationAuditLog(
            application_id=demo_app.id,
            event_type="ROUTING_DECISION",
            tool_name="LangGraphOrchestrator",
            summary="Auto-cleared application for expedited human underwriter approval.",
            details_json=json.dumps({"dti": 21.1, "max_dti": 40.0, "risk_tier": "LOW"}),
            decision_factors_json=json.dumps({"auto_cleared": True, "escalated": False})
        )
        db.add_all([audit1, audit2, audit3])
        db.commit()

        print("Database successfully seeded!")
    finally:
        db.close()

if __name__ == "__main__":
    seed_data()
