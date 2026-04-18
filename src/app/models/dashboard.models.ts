export interface JobApplicationRequest {
  job_description: string;
  company_name: string;
  role: string;
  output_folder: string;
  applicant_name: string;
  application_date?: string;
  tracker_excel_filename?: string;
  resume_filename?: string;
}

export interface JobApplicationResponse {
  resume_path: string;
  tracker_path: string;
  applied_date: string;
  extracted_keywords: string[];
  metadata_row_number: number;
}
