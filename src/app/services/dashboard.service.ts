import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { QueryResponse, QueryTemplate, UploadResponse } from '../models/dashboard.models';

@Injectable({ providedIn: 'root' })
export class DashboardService {
  private readonly apiBase = 'http://localhost:8000';

  constructor(private readonly http: HttpClient) {}

  async uploadCsv(file: File): Promise<UploadResponse> {
    const formData = new FormData();
    formData.append('file', file);
    return firstValueFrom(this.http.post<UploadResponse>(`${this.apiBase}/upload`, formData));
  }

  async getTemplates(): Promise<QueryTemplate[]> {
    return firstValueFrom(this.http.get<QueryTemplate[]>(`${this.apiBase}/templates`));
  }

  async runTemplateQuery(
    datasetId: string,
    templateKey: string,
    topN: number,
    threshold: number
  ): Promise<QueryResponse> {
    return firstValueFrom(
      this.http.post<QueryResponse>(`${this.apiBase}/query/template`, {
        dataset_id: datasetId,
        template_key: templateKey,
        top_n: topN,
        threshold
      })
    );
  }

  async runChatQuery(datasetId: string, question: string, topN: number, threshold: number): Promise<QueryResponse> {
    return firstValueFrom(
      this.http.post<QueryResponse>(`${this.apiBase}/query/chat`, {
        dataset_id: datasetId,
        question,
        top_n: topN,
        threshold
      })
    );
  }
}
