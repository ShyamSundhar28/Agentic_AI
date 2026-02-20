export interface EmployeeRow {
  employee_id: string;
  employee_name: string;
  department: string;
  income: number;
  [key: string]: string | number;
}

export interface ValidationResult {
  valid: boolean;
  errors: string[];
}

export interface PreprocessReport {
  rows_before: number;
  rows_after: number;
  duplicates_removed: number;
  null_counts: Record<string, number>;
}

export interface QueryTemplate {
  key: string;
  name: string;
  description: string;
  sql: string;
}

export interface UploadResponse {
  dataset_id: string;
  report: PreprocessReport;
  errors: string[];
  row_count: number;
}

export interface QueryResponse {
  sql: string;
  rows: Record<string, unknown>[];
}
