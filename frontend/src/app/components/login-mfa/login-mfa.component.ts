import { Component, EventEmitter, Output } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { LoanApiService } from '../../services/loan-api.service';
import { User } from '../../models/loan.model';

@Component({
  selector: 'app-login-mfa',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './login-mfa.component.html',
  styleUrls: ['./login-mfa.component.scss']
})
export class LoginMfaComponent {
  @Output() loginSuccess = new EventEmitter<User>();

  email = 'applicant@bank.com';
  password = 'password123';
  mfaCode = '123456';

  step: 'LOGIN' | 'MFA' = 'LOGIN';
  loading = false;
  errorMessage: string | null = null;
  mfaPromptMessage: string | null = null;

  constructor(private apiService: LoanApiService) {}

  selectDemoUser(role: 'APPLICANT' | 'UNDERWRITER') {
    if (role === 'APPLICANT') {
      this.email = 'applicant@bank.com';
    } else {
      this.email = 'underwriter@bank.com';
    }
    this.password = 'password123';
  }

  onLogin() {
    this.loading = true;
    this.errorMessage = null;

    this.apiService.login(this.email, this.password).subscribe({
      next: (res) => {
        this.loading = false;
        this.mfaPromptMessage = res.message;
        this.step = 'MFA';
      },
      error: (err) => {
        this.loading = false;
        this.errorMessage = err.error?.detail || 'Login failed. Please check credentials.';
      }
    });
  }

  onVerifyMfa() {
    if (!this.mfaCode || this.mfaCode.length !== 6) {
      this.errorMessage = 'Please enter a valid 6-digit MFA OTP code.';
      return;
    }

    this.loading = true;
    this.errorMessage = null;

    this.apiService.verifyMfa(this.email, this.mfaCode).subscribe({
      next: (res) => {
        this.loading = false;
        this.loginSuccess.emit(res.user);
      },
      error: (err) => {
        this.loading = false;
        this.errorMessage = err.error?.detail || 'MFA Verification failed.';
      }
    });
  }

  backToLogin() {
    this.step = 'LOGIN';
    this.errorMessage = null;
  }
}
