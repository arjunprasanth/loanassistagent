import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { CarMarketingRequest, CarMarketingResponse } from '../models/marketing.model';

@Injectable({
  providedIn: 'root'
})
export class ApiService {
  private apiUrl = 'http://localhost:8000/api/generate_marketing';

  constructor(private http: HttpClient) { }

  generateMarketing(request: CarMarketingRequest): Observable<CarMarketingResponse> {
    return this.http.post<CarMarketingResponse>(this.apiUrl, request);
  }
}
