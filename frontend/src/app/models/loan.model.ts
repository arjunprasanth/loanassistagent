export interface User {
  id: number;
  email: string;
  full_name: string;
  role: 'APPLICANT' | 'UNDERWRITER';
  phone?: string;
}

export interface LoanProduct {
  id: number;
  title: string;
  category: string;
  apr: number;
  min_amount: number;
  max_amount: number;
  max_tenor_months: number;
  min_credit_score: number;
  max_dti_ratio: number;
  description: string;
  features: string[];
}

export interface LoanRequirement {
  id: number;
  product_id: number;
  doc_type: 'ID_PROOF' | 'INCOME_STUB' | 'BANK_STATEMENT' | 'TAX_RETURN';
  title: string;
  is_mandatory: boolean;
  description: string;
}

export interface UploadedDocument {
  id: number;
  doc_type: string;
  file_name: string;
  status: string;
  extracted_data?: any;
  verification_notes?: string;
}

export interface AuditLog {
  id: number;
  event_type: string;
  tool_name: string;
  summary: string;
  details?: any;
  decision_factors?: any;
  created_at: string;
}

export interface ApplicationDetail {
  id: number;
  user: User;
  product: LoanProduct;
  status: string;
  requested_amount: number;
  tenor_months: number;
  stated_monthly_income: number;
  stated_monthly_debts: number;
  loan_purpose: string;
  verified_monthly_income?: number;
  calculated_dti?: number;
  credit_score?: number;
  risk_score?: number;
  pre_score_rationale?: string;
  underwriter_decision_rationale?: string;
  adverse_action_reason?: string;
  created_at: string;
  updated_at: string;
  documents: UploadedDocument[];
  audit_logs: AuditLog[];
}

export interface UnderwriterQueueItem {
  id: number;
  applicant_name: string;
  applicant_email: string;
  product_title: string;
  requested_amount: number;
  status: string;
  calculated_dti?: number;
  credit_score?: number;
  risk_score?: number;
  created_at: string;
  updated_at: string;
}
