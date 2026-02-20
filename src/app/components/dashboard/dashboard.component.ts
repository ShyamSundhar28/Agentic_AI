import { CommonModule } from '@angular/common';
import { Component, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { DashboardService } from '../../services/dashboard.service';
import { PreprocessReport, QueryTemplate } from '../../models/dashboard.models';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.css'
})
export class DashboardComponent implements OnInit {
  datasetId = '';
  queryResults: Record<string, unknown>[] = [];
  report: PreprocessReport | null = null;
  errors: string[] = [];
  generatedSql = '';
  templates: QueryTemplate[] = [];

  topN = 5;
  threshold = 100000;
  question = '';

  constructor(public readonly dashboardService: DashboardService) {}

  async ngOnInit(): Promise<void> {
    try {
      this.templates = await this.dashboardService.getTemplates();
    } catch {
      this.errors = ['Unable to load query templates. Ensure backend API is running.'];
    }
  }

  async onFileUpload(event: Event): Promise<void> {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;

    this.errors = [];
    this.queryResults = [];
    this.generatedSql = '';

    try {
      const response = await this.dashboardService.uploadCsv(file);
      this.report = response.report;

      if (response.errors.length > 0) {
        this.errors = response.errors;
        this.datasetId = '';
        return;
      }

      this.datasetId = response.dataset_id;
    } catch (error) {
      this.errors = [error instanceof Error ? error.message : 'Unable to upload CSV file.'];
    }
  }

  runTopN(): Promise<void> {
    return this.runTemplate('top_n_earners');
  }

  runTopEarner(): Promise<void> {
    return this.runTemplate('top_earner');
  }

  runAboveThreshold(): Promise<void> {
    return this.runTemplate('above_threshold');
  }

  runAverageByDepartment(): Promise<void> {
    return this.runTemplate('avg_by_department');
  }

  async runChatQuery(): Promise<void> {
    if (!this.ensureDataset()) return;

    this.errors = [];
    try {
      const response = await this.dashboardService.runChatQuery(this.datasetId, this.question, this.topN, this.threshold);
      this.generatedSql = response.sql;
      this.queryResults = response.rows;
    } catch (error) {
      this.queryResults = [];
      this.errors = [error instanceof Error ? error.message : 'Query execution failed.'];
    }
  }

  private async runTemplate(templateKey: string): Promise<void> {
    if (!this.ensureDataset()) return;

    this.errors = [];
    try {
      const response = await this.dashboardService.runTemplateQuery(this.datasetId, templateKey, this.topN, this.threshold);
      this.generatedSql = response.sql;
      this.queryResults = response.rows;
    } catch (error) {
      this.queryResults = [];
      this.errors = [error instanceof Error ? error.message : 'Query execution failed.'];
    }
  }

  private ensureDataset(): boolean {
    if (!this.datasetId) {
      this.errors = ['Upload and validate a CSV first.'];
      return false;
    }
    return true;
  }
}
