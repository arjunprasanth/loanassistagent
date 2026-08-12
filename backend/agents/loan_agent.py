import json
import os
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session

from models import Application, ApplicationStatus, LoanProduct, UploadedDocument, ApplicationAuditLog
from agents.bureau_service import ExternalBureauService
from agents.document_ocr import DocumentOCRService

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_core.messages import HumanMessage
except ImportError:
    ChatGoogleGenerativeAI = None

class LoanApplicationAgent:
    """
    Agentic AI Loan Assessment Engine.
    Orchestrates OCR data extraction, income reconciliation, external credit bureau pulls,
    DTI calculation, ECOA compliant explanation generation, and intelligent routing.
    """

    def __init__(self, db: Session):
        self.db = db

    def evaluate_application(self, application_id: int) -> Dict[str, Any]:
        app: Application = self.db.query(Application).filter(Application.id == application_id).first()
        if not app:
            raise ValueError(f"Application ID {application_id} not found.")

        product: LoanProduct = app.product
        user = app.user

        # Clear existing logs for fresh run
        self.db.query(ApplicationAuditLog).filter(ApplicationAuditLog.application_id == app.id).delete()
        self.db.commit()

        # Step 1: Document Collection & OCR Validation
        doc_result = self._validate_and_extract_docs(app, product)

        # Step 2: Income Reconciliation
        income_result = self._reconcile_income(app, doc_result["verified_monthly_income"])

        # Step 3: External Bureau & Fraud Pulls
        bureau_result = ExternalBureauService.fetch_credit_score(user.full_name, user.email)
        fraud_result = ExternalBureauService.check_fraud_database(user.full_name, user.phone or "")
        kyc_result = ExternalBureauService.verify_identity_kyc(user.full_name, user.email)

        # Audit log for External Bureau
        bureau_audit = ApplicationAuditLog(
            application_id=app.id,
            event_type="BUREAU_PULL",
            tool_name="Experian & FraudAPI",
            summary=f"Credit Score: {bureau_result['credit_score']} ({bureau_result['score_rating']}). Fraud Check: {fraud_result['status']}.",
            details_json=json.dumps({"credit_bureau": bureau_result, "fraud_check": fraud_result, "kyc": kyc_result}),
            decision_factors_json=json.dumps({"credit_score": bureau_result['credit_score'], "min_required": product.min_credit_score, "passed": bureau_result['credit_score'] >= product.min_credit_score})
        )
        self.db.add(bureau_audit)

        # Step 4: Pre-scoring & DTI Calculation
        verified_income = income_result["verified_income"]
        credit_score = bureau_result["credit_score"]

        # Calculate estimated monthly payment for requested loan (approximate monthly payment with APR)
        monthly_rate = (product.apr / 100.0) / 12.0
        n_months = app.tenor_months
        if monthly_rate > 0:
            est_monthly_payment = app.requested_amount * (monthly_rate * (1 + monthly_rate)**n_months) / (((1 + monthly_rate)**n_months) - 1)
        else:
            est_monthly_payment = app.requested_amount / n_months

        total_monthly_debts = (app.stated_monthly_debts or 0.0) + est_monthly_payment
        calculated_dti = (total_monthly_debts / verified_income * 100.0) if verified_income > 0 else 999.0

        # Risk scoring calculation (0 = lowest risk, 100 = highest risk)
        dti_risk = max(0, min(50, (calculated_dti / product.max_dti_ratio) * 35))
        credit_risk = max(0, min(50, ((850 - credit_score) / (850 - product.min_credit_score)) * 35))
        income_discrepancy_risk = 30 if income_result["has_discrepancy"] else 0
        fraud_risk = 50 if fraud_result["fraud_risk_flag"] else 0

        total_risk_score = min(100, int(dti_risk + credit_risk + income_discrepancy_risk + fraud_risk))

        # Check eligibility criteria
        dti_passed = calculated_dti <= product.max_dti_ratio
        credit_passed = credit_score >= product.min_credit_score
        fraud_passed = not fraud_result["fraud_risk_flag"]
        docs_passed = doc_result["all_mandatory_present"]

        # Step 5: Explanation Generation (ECOA Compliant)
        rationale, adverse_reason = self._generate_ecoa_explanation(
            app=app,
            product=product,
            credit_score=credit_score,
            calculated_dti=calculated_dti,
            verified_income=verified_income,
            dti_passed=dti_passed,
            credit_passed=credit_passed,
            fraud_passed=fraud_passed,
            income_discrepancy=income_result["has_discrepancy"]
        )

        # Step 6: Intelligent Routing
        if docs_passed and dti_passed and credit_passed and fraud_passed and not income_result["has_discrepancy"]:
            final_status = ApplicationStatus.AUTO_CLEARED
            routing_summary = "Auto-cleared application for expedited underwriter sign-off."
        else:
            final_status = ApplicationStatus.ESCALATED_UNDERWRITING
            routing_summary = "Escalated application to Underwriter queue due to risk flags or eligibility thresholds."

        # Audit log for Eligibility & Routing
        routing_audit = ApplicationAuditLog(
            application_id=app.id,
            event_type="ROUTING_DECISION",
            tool_name="LangGraphEligibilityEngine",
            summary=f"Decision: {final_status.value}. DTI: {calculated_dti:.1f}% (Max: {product.max_dti_ratio}%). Risk Score: {total_risk_score}/100.",
            details_json=json.dumps({
                "calculated_dti": round(calculated_dti, 2),
                "est_monthly_payment": round(est_monthly_payment, 2),
                "verified_income": round(verified_income, 2),
                "credit_score": credit_score,
                "risk_score": total_risk_score,
                "final_status": final_status.value
            }),
            decision_factors_json=json.dumps({
                "docs_passed": docs_passed,
                "dti_passed": dti_passed,
                "credit_passed": credit_passed,
                "fraud_passed": fraud_passed,
                "income_matched": not income_result["has_discrepancy"]
            })
        )
        self.db.add(routing_audit)

        # Update application state
        app.status = final_status
        app.verified_monthly_income = verified_income
        app.calculated_dti = round(calculated_dti, 2)
        app.credit_score = credit_score
        app.risk_score = total_risk_score
        app.pre_score_rationale = rationale
        app.adverse_action_reason = adverse_reason

        self.db.commit()
        self.db.refresh(app)

        return {
            "application_id": app.id,
            "status": app.status.value,
            "calculated_dti": app.calculated_dti,
            "credit_score": app.credit_score,
            "risk_score": app.risk_score,
            "verified_income": app.verified_monthly_income,
            "rationale": app.pre_score_rationale,
            "adverse_action_reason": app.adverse_action_reason
        }

    def _validate_and_extract_docs(self, app: Application, product: LoanProduct) -> Dict[str, Any]:
        docs = app.documents
        reqs = product.requirements

        uploaded_types = {d.doc_type for d in docs}
        mandatory_types = {r.doc_type for r in reqs if r.is_mandatory}

        missing_mandatory = mandatory_types - uploaded_types
        all_mandatory_present = len(missing_mandatory) == 0

        verified_monthly_income = app.stated_monthly_income
        ocr_extracted_records = []

        for doc in docs:
            extracted = DocumentOCRService.extract_document_data(doc.doc_type.value, doc.file_name, doc.file_content_mock)
            doc.extracted_data_json = json.dumps(extracted)

            fields = extracted.get("extracted_fields", {})
            if fields.get("extracted_monthly_income"):
                verified_monthly_income = float(fields["extracted_monthly_income"])

            ocr_extracted_records.append({
                "doc_type": doc.doc_type.value,
                "file_name": doc.file_name,
                "legibility": extracted.get("legibility_score", 100),
                "extracted": fields
            })

        self.db.commit()

        # Create audit log
        audit = ApplicationAuditLog(
            application_id=app.id,
            event_type="DOC_VALIDATION",
            tool_name="GeminiOCRTool",
            summary=f"Processed {len(docs)} document(s). All mandatory documents uploaded: {all_mandatory_present}.",
            details_json=json.dumps({"ocr_records": ocr_extracted_records, "missing_types": list(missing_mandatory)}),
            decision_factors_json=json.dumps({"mandatory_complete": all_mandatory_present})
        )
        self.db.add(audit)
        self.db.commit()

        return {
            "all_mandatory_present": all_mandatory_present,
            "verified_monthly_income": verified_monthly_income,
            "missing_mandatory": list(missing_mandatory)
        }

    def _reconcile_income(self, app: Application, verified_income: float) -> Dict[str, Any]:
        stated = app.stated_monthly_income
        diff = abs(verified_income - stated)
        diff_pct = (diff / stated * 100.0) if stated > 0 else 0.0

        # Discrepancy flagged if verified income is > 15% lower than stated income
        has_discrepancy = verified_income < (stated * 0.85)

        audit = ApplicationAuditLog(
            application_id=app.id,
            event_type="INCOME_RECONCILIATION",
            tool_name="IncomeVerificationAgent",
            summary=f"Stated Income: ${stated:,.2f}/mo vs Verified: ${verified_income:,.2f}/mo (Variance: {diff_pct:.1f}%).",
            details_json=json.dumps({"stated": stated, "verified": verified_income, "diff_pct": round(diff_pct, 2)}),
            decision_factors_json=json.dumps({"has_discrepancy": has_discrepancy})
        )
        self.db.add(audit)
        self.db.commit()

        return {
            "stated_income": stated,
            "verified_income": verified_income,
            "has_discrepancy": has_discrepancy
        }

    def _generate_ecoa_explanation(self, app: Application, product: LoanProduct, credit_score: int, calculated_dti: float, verified_income: float, dti_passed: bool, credit_passed: bool, fraud_passed: bool, income_discrepancy: bool) -> Tuple[str, Optional[str]]:
        api_key = os.environ.get("GOOGLE_API_KEY")

        if api_key and ChatGoogleGenerativeAI:
            try:
                llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=api_key, temperature=0.2)
                prompt = f"""
                You are an ECOA (Equal Credit Opportunity Act) & Fair Lending Compliance Officer drafting an auditable loan pre-score assessment rationale.

                Loan Product: {product.title}
                Requested Amount: ${app.requested_amount:,.2f}
                Stated Income: ${app.stated_monthly_income:,.2f}/mo
                Verified Income: ${verified_income:,.2f}/mo
                Calculated Debt-to-Income (DTI): {calculated_dti:.1f}% (Max Threshold: {product.max_dti_ratio}%)
                Credit Bureau Score: {credit_score} (Min Required: {product.min_credit_score})
                Passed DTI Check: {dti_passed}
                Passed Credit Check: {credit_passed}
                Passed Fraud Check: {fraud_passed}
                Income Discrepancy Flag: {income_discrepancy}

                Task:
                Write a 2-3 sentence clear, objective, auditable rationale explaining why this application was auto-cleared or escalated for underwriter review.
                Do NOT use protected class characteristics (race, gender, age, marital status). Base solely on capacity, collateral, and creditworthiness.
                If any eligibility factor failed, include a 1-sentence specific Adverse Action statement outlining the exact primary key decision factor.

                Format output as JSON:
                {{
                   "rationale": "<string>",
                   "adverse_action_reason": "<string or null>"
                }}
                """
                res = llm.invoke([HumanMessage(content=prompt)])
                text = res.content.strip()
                if text.startswith("```json"): text = text[7:]
                if text.endswith("```"): text = text[:-3]
                parsed = json.loads(text.strip())
                return parsed.get("rationale", ""), parsed.get("adverse_action_reason")
            except Exception as e:
                print(f"Gemini explanation generation fallback: {e}")

        # Deterministic ECOA explanation generator
        reasons = []
        if not credit_passed:
            reasons.append(f"Credit score of {credit_score} is below the minimum product threshold of {product.min_credit_score}.")
        if not dti_passed:
            reasons.append(f"Calculated Debt-to-Income ratio of {calculated_dti:.1f}% exceeds the maximum limit of {product.max_dti_ratio:.1f}%.")
        if income_discrepancy:
            reasons.append(f"Verified monthly income (${verified_income:,.2f}) is significantly lower than stated monthly income (${app.stated_monthly_income:,.2f}).")
        if not fraud_passed:
            reasons.append("Identity or fraud risk flags require manual underwriter verification.")

        if not reasons:
            rationale = f"Application recommended for expedited underwriter approval. Calculated DTI is {calculated_dti:.1f}% (within {product.max_dti_ratio}% threshold), verified monthly income is ${verified_income:,.2f}, and credit score of {credit_score} meets product requirements."
            adverse_reason = None
        else:
            rationale = f"Application escalated for underwriter evaluation due to eligibility exceptions: {' '.join(reasons)}"
            adverse_reason = f"Primary decision factor(s): {' '.join(reasons)}"

        return rationale, adverse_reason
