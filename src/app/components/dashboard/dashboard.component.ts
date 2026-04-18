import { CommonModule } from '@angular/common';
import { Component } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { JobApplicationRequest, JobApplicationResponse } from '../../models/dashboard.models';
import { DashboardService } from '../../services/dashboard.service';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.css'
})
export class DashboardComponent {
  form: JobApplicationRequest = {
    job_description: '',
    company_name: '',
    role: '',
    output_folder: 'S:/Resume/Claude',
    applicant_name: 'Candidate',
    application_date: '',
    tracker_excel_filename: 'job_applications.xlsx',
    resume_filename: '',
    application_folder_name: ''
  };

  result: JobApplicationResponse | null = null;
  errors: string[] = [];
  isSubmitting = false;

  constructor(private readonly dashboardService: DashboardService) {}

  async submit(): Promise<void> {
    this.errors = [];
    this.result = null;

    if (!this.form.job_description || !this.form.company_name || !this.form.role || !this.form.output_folder) {
      this.errors = ['Please fill job description, company name, role, and output folder.'];
      return;
    }

    this.isSubmitting = true;
    try {
      const payload: JobApplicationRequest = {
        ...this.form,
        application_date: this.form.application_date || undefined,
        tracker_excel_filename: this.form.tracker_excel_filename || undefined,
        resume_filename: this.form.resume_filename || undefined,
        application_folder_name: this.form.application_folder_name || undefined
      };
      this.result = await this.dashboardService.processJobApplication(payload);
    } catch (error) {
      this.errors = [error instanceof Error ? error.message : 'Failed to generate files and update tracker.'];
    } finally {
      this.isSubmitting = false;
    }
  }
}
