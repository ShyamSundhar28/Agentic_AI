import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { JobApplicationRequest, JobApplicationResponse } from '../models/dashboard.models';

@Injectable({ providedIn: 'root' })
export class DashboardService {
  private readonly apiBase = 'http://localhost:8000';

  constructor(private readonly http: HttpClient) {}

  async processJobApplication(payload: JobApplicationRequest): Promise<JobApplicationResponse> {
    return firstValueFrom(this.http.post<JobApplicationResponse>(`${this.apiBase}/job-application/process`, payload));
  }
}
