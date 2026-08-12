import random
import time
from typing import Dict, Any

class ExternalBureauService:
    """
    Simulates real-world financial external API calls:
    - Experian / Equifax / CIBIL Credit Bureaus
    - Fraud & Anti-Money Laundering (AML/OFAC) Databases
    - Identity & KYC Verification Services
    """

    @staticmethod
    def fetch_credit_score(applicant_name: str, email: str, ssn_last4: str = "4321") -> Dict[str, Any]:
        """Simulate Credit Bureau pull (Experian / Equifax / CIBIL)"""
        # Deterministic score generation for testing consistency
        if "test_low" in email.lower() or "reject" in applicant_name.lower():
            score = 580
            delinquencies = 3
            open_accounts = 2
            revolving_utilization = 78.5
        elif "test_borderline" in email.lower() or "escalate" in applicant_name.lower():
            score = 635
            delinquencies = 1
            open_accounts = 4
            revolving_utilization = 52.0
        else:
            # Default strong score
            score = 745
            delinquencies = 0
            open_accounts = 7
            revolving_utilization = 18.4

        return {
            "bureau": "Experian & Equifax Consolidated",
            "applicant_name": applicant_name,
            "ssn_last4": ssn_last4,
            "credit_score": score,
            "score_rating": "EXCELLENT" if score >= 740 else ("GOOD" if score >= 670 else ("FAIR" if score >= 620 else "POOR")),
            "delinquencies_30d_60d_90d": delinquencies,
            "open_tradelines": open_accounts,
            "revolving_utilization_pct": revolving_utilization,
            "derogatory_recs": 0 if score > 600 else 1,
            "inquiries_last_12m": 2 if score > 650 else 6,
            "pulled_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ")
        }

    @staticmethod
    def check_fraud_database(applicant_name: str, phone: str) -> Dict[str, Any]:
        """Simulate Anti-Money Laundering & Fraud Registry check"""
        if "fraud" in applicant_name.lower():
            risk_flag = True
            risk_score = 85
            reasons = ["Identity velocity warning", "Address associated with reported synthetic fraud"]
        else:
            risk_flag = False
            risk_score = 5
            reasons = []

        return {
            "service": "FinFraud & OFAC Watchlist Scanner",
            "applicant_name": applicant_name,
            "fraud_risk_flag": risk_flag,
            "fraud_risk_score": risk_score, # 0 (safe) to 100 (high risk)
            "ofac_sanctions_match": False,
            "pep_politically_exposed": False,
            "reasons": reasons,
            "status": "PASSED" if not risk_flag else "FLAGGED"
        }

    @staticmethod
    def verify_identity_kyc(applicant_name: str, email: str) -> Dict[str, Any]:
        """Simulate KYC Identity Verification Service"""
        return {
            "service": "IdentityGuard KYC Check",
            "name_matched": True,
            "address_matched": True,
            "ssn_valid": True,
            "kyc_status": "VERIFIED",
            "match_confidence": 0.98
        }
