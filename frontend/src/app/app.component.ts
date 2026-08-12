import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClientModule } from '@angular/common/http';
import { LoginMfaComponent } from './components/login-mfa/login-mfa.component';
import { ApplicantIntakeComponent } from './components/applicant-intake/applicant-intake.component';
import { UnderwriterDashboardComponent } from './components/underwriter-dashboard/underwriter-dashboard.component';
import { User } from './models/loan.model';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [
    CommonModule, 
    HttpClientModule, 
    LoginMfaComponent, 
    ApplicantIntakeComponent, 
    UnderwriterDashboardComponent
  ],
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.scss']
})
export class AppComponent {
  title = 'Agentic Loan / Credit Application Assistant';

  currentUser: User | null = null;
  activeTab: 'INTAKE' | 'UNDERWRITER' = 'INTAKE';

  onLoginSuccess(user: User) {
    this.currentUser = user;
    if (user.role === 'UNDERWRITER') {
      this.activeTab = 'UNDERWRITER';
    } else {
      this.activeTab = 'INTAKE';
    }
  }

  switchTab(tab: 'INTAKE' | 'UNDERWRITER') {
    this.activeTab = tab;
  }

  logout() {
    this.currentUser = null;
  }
}
