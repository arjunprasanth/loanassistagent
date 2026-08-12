import { Component, OnInit, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { LoanApiService } from '../../services/loan-api.service';
import { LoanProduct, LoanRequirement, User, ApplicationDetail } from '../../models/loan.model';

@Component({
  selector: 'app-applicant-intake',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './applicant-intake.component.html',
  styleUrls: ['./applicant-intake.component.scss']
})
export class ApplicantIntakeComponent implements OnInit {
  @Input() currentUser!: User;

  products: LoanProduct[] = [];
  selectedProduct: LoanProduct | null = null;
  requirements: LoanRequirement[] = [];

  // Application Inputs
  requestedAmount = 15000;
  tenorMonths = 36;
  statedIncome = 7500;
  statedDebts = 1200;
  loanPurpose = 'Debt Consolidation & Home Upgrade';

  // Selected Document Dropdown & Upload State
  selectedDocTypeToUpload: string = '';
  selectedFile: File | null = null;
  customMockText: string = '';

  // Application State
  currentApplicationId: number | null = null;
  applicationDetail: ApplicationDetail | null = null;
  uploadedDocTypes: Set<string> = new Set();
  
  // UI Loading States
  loadingProducts = false;
  creatingApp = false;
  uploadingDoc: boolean = false;
  evaluating = false;
  errorMsg: string | null = null;
  successMsg: string | null = null;

  // Mock Text Templates for rapid testing
  mockTextTemplates: { [key: string]: string } = {
    'INCOME_STUB': 'PAYSTUB - Employer: Apex Technology Inc. Gross Salary: $7,650.00 / month. Date: 2026-07-30. Employee: Alex Morgan.',
    'BANK_STATEMENT': 'BANK STATEMENT - First National Bank. Monthly Direct Deposits: $7,800.00. Average Balance: $14,200.00. Account Holder: Alex Morgan.',
    'TAX_RETURN': 'FORM 1040 - Federal Tax Return. Adjusted Gross Income (AGI): $94,000. Taxpayer: Alex Morgan.',
    'ID_PROOF': 'DRIVER LICENSE - State Dept. ID: D84920412. Name: Alex Morgan. Exp: 2029-11-15.'
  };

  constructor(private apiService: LoanApiService) {}

  ngOnInit(): void {
    this.loadProducts();
  }

  loadProducts() {
    this.loadingProducts = true;
    this.apiService.getLoanProducts().subscribe({
      next: (prods) => {
        this.products = prods;
        if (prods.length > 0) {
          this.selectProduct(prods[0]);
        }
        this.loadingProducts = false;
      },
      error: (err) => {
        this.errorMsg = 'Failed to load loan products.';
        this.loadingProducts = false;
      }
    });
  }

  selectProduct(prod: LoanProduct) {
    this.selectedProduct = prod;
    this.requestedAmount = Math.min(Math.max(this.requestedAmount, prod.min_amount), prod.max_amount);
    this.tenorMonths = Math.min(this.tenorMonths, prod.max_tenor_months);
    this.loadRequirements(prod.id);
  }

  loadRequirements(productId: number) {
    this.apiService.getRequirements(productId).subscribe({
      next: (reqs) => {
        this.requirements = reqs;
        if (reqs.length > 0) {
          this.selectedDocTypeToUpload = reqs[0].doc_type;
          this.onDocTypeDropdownChange();
        }
      }
    });
  }

  onDocTypeDropdownChange() {
    if (this.selectedDocTypeToUpload && this.mockTextTemplates[this.selectedDocTypeToUpload]) {
      this.customMockText = this.mockTextTemplates[this.selectedDocTypeToUpload];
    } else {
      this.customMockText = `Sample payload for document ${this.selectedDocTypeToUpload}`;
    }
  }

  onFileSelected(event: any) {
    const file = event.target.files?.[0];
    if (file) {
      this.selectedFile = file;
    }
  }

  startApplication() {
    if (!this.selectedProduct || !this.currentUser) return;

    this.creatingApp = true;
    this.errorMsg = null;

    this.apiService.createApplication({
      user_id: this.currentUser.id,
      product_id: this.selectedProduct.id,
      requested_amount: this.requestedAmount,
      tenor_months: this.tenorMonths,
      stated_monthly_income: this.statedIncome,
      stated_monthly_debts: this.statedDebts,
      loan_purpose: this.loanPurpose
    }).subscribe({
      next: (res) => {
        this.currentApplicationId = res.application_id;
        this.creatingApp = false;
        this.successMsg = `Application #${res.application_id} initialized! Please select and upload required documents below.`;
        this.refreshApplicationDetail();
      },
      error: (err) => {
        this.creatingApp = false;
        this.errorMsg = 'Failed to create loan application.';
      }
    });
  }

  submitSelectedDocument() {
    if (!this.currentApplicationId) {
      this.errorMsg = 'Please initialize an application first before uploading documents.';
      return;
    }

    if (!this.selectedDocTypeToUpload) {
      this.errorMsg = 'Please select a document type from the dropdown.';
      return;
    }

    this.uploadingDoc = true;
    this.errorMsg = null;

    const file = this.selectedFile || undefined;
    const content = this.customMockText || this.mockTextTemplates[this.selectedDocTypeToUpload];

    this.apiService.uploadDocument(this.currentApplicationId, this.selectedDocTypeToUpload, file, content).subscribe({
      next: (res) => {
        this.uploadingDoc = false;
        this.uploadedDocTypes.add(this.selectedDocTypeToUpload);
        this.selectedFile = null;
        this.successMsg = `Document '${this.selectedDocTypeToUpload}' uploaded & OCR analyzed successfully!`;
        this.refreshApplicationDetail();
      },
      error: (err) => {
        this.uploadingDoc = false;
        this.errorMsg = `Failed to upload document.`;
      }
    });
  }

  quickUpload(docType: string) {
    this.selectedDocTypeToUpload = docType;
    this.onDocTypeDropdownChange();
    this.submitSelectedDocument();
  }

  runAgentEvaluation() {
    if (!this.currentApplicationId) return;

    this.evaluating = true;
    this.errorMsg = null;

    this.apiService.evaluateApplication(this.currentApplicationId).subscribe({
      next: (res) => {
        this.evaluating = false;
        this.refreshApplicationDetail();
      },
      error: (err) => {
        this.evaluating = false;
        this.errorMsg = err.error?.detail || 'Agent evaluation failed.';
      }
    });
  }

  refreshApplicationDetail() {
    if (!this.currentApplicationId) return;
    this.apiService.getApplication(this.currentApplicationId).subscribe({
      next: (app) => {
        this.applicationDetail = app;
        this.uploadedDocTypes = new Set(app.documents.map(d => d.doc_type));
      }
    });
  }

  getRequirementTitle(docType: string): string {
    const req = this.requirements.find(r => r.doc_type === docType);
    return req ? `${req.title} (${req.doc_type})` : docType;
  }

  get isAllMandatoryUploaded(): boolean {
    if (!this.requirements.length) return false;
    const mandatory = this.requirements.filter(r => r.is_mandatory);
    return mandatory.every(r => this.uploadedDocTypes.has(r.doc_type));
  }

  get calculatedMonthlyEst(): number {
    if (!this.selectedProduct || !this.requestedAmount || !this.tenorMonths) return 0;
    const rate = (this.selectedProduct.apr / 100) / 12;
    const n = this.tenorMonths;
    return (this.requestedAmount * (rate * Math.pow(1 + rate, n))) / (Math.pow(1 + rate, n) - 1);
  }
}
