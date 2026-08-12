import { Component, EventEmitter, Output } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { CarMarketingRequest } from '../../models/marketing.model';

@Component({
  selector: 'app-car-form',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './car-form.component.html',
  styleUrls: ['./car-form.component.scss']
})
export class CarFormComponent {
  @Output() formSubmit = new EventEmitter<CarMarketingRequest>();

  // Mock Data
  makes = ['Toyota', 'Honda', 'Tesla', 'Ford', 'BMW'];
  
  modelsByMake: Record<string, string[]> = {
    'Toyota': ['Camry', 'Corolla', 'RAV4', 'Tacoma'],
    'Honda': ['Civic', 'Accord', 'CR-V'],
    'Tesla': ['Model S', 'Model 3', 'Model X', 'Model Y', 'Cybertruck'],
    'Ford': ['Mustang', 'F-150', 'Explorer'],
    'BMW': ['3 Series', '5 Series', 'X5', 'M4']
  };

  years: number[] = Array.from({length: 15}, (_, y) => new Date().getFullYear() - y); // Last 15 years

  selectedMake = '';
  selectedModel = '';
  selectedYear = this.years[0]; // Default to current year

  get availableModels(): string[] {
    return this.selectedMake ? this.modelsByMake[this.selectedMake] : [];
  }

  onMakeChange() {
    this.selectedModel = ''; // Reset model when make changes
  }

  onSubmit() {
    if (this.selectedMake && this.selectedModel && this.selectedYear) {
      this.formSubmit.emit({
        make: this.selectedMake,
        model: this.selectedModel,
        year: this.selectedYear
      });
    }
  }
}
