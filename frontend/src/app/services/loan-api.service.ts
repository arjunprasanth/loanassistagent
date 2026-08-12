import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { LoanProduct, LoanRequirement, ApplicationDetail, UnderwriterQueueItem, User } from '../models/loan.model';

@Injectable({
  providedIn: 'root'
})
export class LoanApiService {
  private apiUrl = 'http://localhost:8000/api';

  constructor(private http: HttpClient) {}

  // Auth & MFA
  login(email: string, password: string): Observable<any> {
    return this.http.post(`${this.apiUrl}/auth/login`, { email, password });
  }

  verifyMfa(email: string, mfa_code: string): Observable<{ token: string; user: User }> {
    return this.http.post<{ token: string; user: User }>(`${this.apiUrl}/auth/verify-mfa`, { email, mfa_code });
  }

  // Loan Products & Requirements
  getLoanProducts(): Observable<LoanProduct[]> {
    return this.http.get<LoanProduct[]>(`${this.apiUrl}/loans/products`);
  }

  getRequirements(productId: number): Observable<LoanRequirement[]> {
    return this.http.get<LoanRequirement[]>(`${this.apiUrl}/loans/products/${productId}/requirements`);
  }

  // Applicant Application & OCR Evaluation
  createApplication(data: {
    user_id: number;
    product_id: number;
    requested_amount: number;
    tenor_months: number;
    stated_monthly_income: number;
    stated_monthly_debts: number;
    loan_purpose: string;
  }): Observable<{ application_id: number; status: string; message: string }> {
    return this.http.post<{ application_id: number; status: string; message: string }>(`${this.apiUrl}/applications/create`, data);
  }

  uploadDocument(appId: number, docType: string, file?: File, mockContent?: string): Observable<any> {
    const formData = new FormData();
    formData.append('doc_type', docType);
    if (file) {
      formData.append('file', file, file.name);
    }
    if (mockContent) {
      formData.append('mock_content', mockContent);
    }
    return this.http.post(`${this.apiUrl}/applications/${appId}/upload-doc`, formData);
  }

  evaluateApplication(appId: number): Observable<any> {
    return this.http.post(`${this.apiUrl}/applications/${appId}/evaluate`, {});
  }

  getApplication(appId: number): Observable<ApplicationDetail> {
    return this.http.get<ApplicationDetail>(`${this.apiUrl}/applications/${appId}`);
  }

  getUserApplications(userId: number): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/applications/user/${userId}`);
  }

  // Underwriter Dashboard & Decisions
  getUnderwriterQueue(statusFilter: string = 'ALL'): Observable<UnderwriterQueueItem[]> {
    return this.http.get<UnderwriterQueueItem[]>(`${this.apiUrl}/underwriter/applications?status_filter=${statusFilter}`);
  }

  recordUnderwriterDecision(appId: number, decision: string, rationale: string, adverseActionReason?: string): Observable<any> {
    return this.http.post(`${this.apiUrl}/underwriter/applications/${appId}/decision`, {
      decision,
      rationale,
      adverse_action_reason: adverseActionReason
    });
  }
}
