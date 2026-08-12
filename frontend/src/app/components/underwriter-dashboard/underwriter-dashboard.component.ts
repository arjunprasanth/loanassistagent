import { Component, OnInit, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { LoanApiService } from '../../services/loan-api.service';
import { UnderwriterQueueItem, ApplicationDetail, User } from '../../models/loan.model';

@Component({
  selector: 'app-underwriter-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './underwriter-dashboard.component.html',
  styleUrls: ['./underwriter-dashboard.component.scss']
})
export class UnderwriterDashboardComponent implements OnInit {
  @Input() currentUser!: User;

  queue: UnderwriterQueueItem[] = [];
  selectedFilter = 'ALL';

  // Selected Case Details
  selectedApp: ApplicationDetail | null = null;

  // Decision Modal / Form State
  decisionType: 'APPROVED' | 'REJECTED' = 'APPROVED';
  decisionRationale = '';
  adverseNotice = '';

  // UI States
  loadingQueue = false;
  loadingDetail = false;
  submittingDecision = false;
  successMsg: string | null = null;
  errorMsg: string | null = null;

  constructor(private apiService: LoanApiService) {}

  ngOnInit(): void {
    this.loadQueue();
  }

  loadQueue() {
    this.loadingQueue = true;
    this.apiService.getUnderwriterQueue(this.selectedFilter).subscribe({
      next: (items) => {
        this.queue = items;
        this.loadingQueue = false;
        if (items.length > 0 && !this.selectedApp) {
          this.selectApplication(items[0].id);
        }
      },
      error: (err) => {
        this.errorMsg = 'Failed to fetch underwriter queue.';
        this.loadingQueue = false;
      }
    });
  }

  onFilterChange(filter: string) {
    this.selectedFilter = filter;
    this.loadQueue();
  }

  selectApplication(appId: number) {
    this.loadingDetail = true;
    this.errorMsg = null;
    this.apiService.getApplication(appId).subscribe({
      next: (app) => {
        this.selectedApp = app;
        this.loadingDetail = false;
        // Default decision rationale based on pre-score
        if (app.status === 'AUTO_CLEARED') {
          this.decisionType = 'APPROVED';
          this.decisionRationale = 'Approved based on verified high credit score, low DTI, and complete document verification.';
          this.adverseNotice = '';
        } else {
          this.decisionType = 'REJECTED';
          this.decisionRationale = app.pre_score_rationale || 'Application does not satisfy eligibility criteria.';
          this.adverseNotice = app.adverse_action_reason || 'Credit score or Debt-to-Income ratio exceeds policy limit.';
        }
      },
      error: (err) => {
        this.loadingDetail = false;
        this.errorMsg = 'Failed to load application details.';
      }
    });
  }

  submitDecision() {
    if (!this.selectedApp) return;

    this.submittingDecision = true;
    this.errorMsg = null;
    this.successMsg = null;

    this.apiService.recordUnderwriterDecision(
      this.selectedApp.id,
      this.decisionType,
      this.decisionRationale,
      this.decisionType === 'REJECTED' ? this.adverseNotice : undefined
    ).subscribe({
      next: (res) => {
        this.submittingDecision = false;
        this.successMsg = `Application #${res.application_id} finalized as ${res.status}.`;
        this.loadQueue();
        this.selectApplication(this.selectedApp!.id);
      },
      error: (err) => {
        this.submittingDecision = false;
        this.errorMsg = err.error?.detail || 'Failed to submit decision.';
      }
    });
  }
}
