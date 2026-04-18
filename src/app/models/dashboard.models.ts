export interface JobApplicationRequest {
  job_description: string;
  company_name: string;
  role: string;
  output_folder: string;
  applicant_name: string;
  application_date?: string;
  tracker_excel_filename?: string;
  resume_filename?: string;
  application_folder_name?: string;
}

export interface JobApplicationResponse {
  application_folder: string;
  resume_docx_path: string;
  resume_pdf_path: string;
  tracker_path: string;
  applied_date: string;
  extracted_keywords: string[];
  ats_bullets: string[];
  summary_preview: string;
  metadata_row_number: number;
}
