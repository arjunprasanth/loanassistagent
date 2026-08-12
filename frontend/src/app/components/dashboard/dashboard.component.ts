import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { CarMarketingResponse } from '../../models/marketing.model';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './dashboard.component.html',
  styleUrls: ['./dashboard.component.scss']
})
export class DashboardComponent {
  @Input() loading = false;
  @Input() data: CarMarketingResponse | null = null;
}
