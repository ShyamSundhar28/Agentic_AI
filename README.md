# Job Application Tracker (Angular + FastAPI)

This project provides an end-to-end workflow for job applications:

1. Paste a job description.
2. Create an application-specific folder inside your base path (example: `S:/Resume/Claude`).
3. Generate an ATS-optimized editable resume as Word (`.docx`).
4. Generate a PDF resume for submission.
5. Update an Excel tracker in the same application folder.

## Tech stack

- Frontend: Angular standalone component UI.
- Backend: FastAPI API.
- DOCX generation: `python-docx`.
- PDF generation: `reportlab`.
- Excel tracking: `openpyxl`.

## API endpoints

- `GET /health`: basic health check.
- `POST /job-application/process`: creates folder, DOCX, PDF, and updates tracker Excel.

### Example request payload

```json
{
  "job_description": "We are hiring a Data Analyst...",
  "company_name": "Acme Corp",
  "role": "Data Analyst",
  "output_folder": "S:/Resume/Claude",
  "application_folder_name": "acme_data_analyst_apr2026",
  "applicant_name": "Jane Doe",
  "application_date": "2026-04-18",
  "tracker_excel_filename": "job_applications.xlsx",
  "resume_filename": "acme_data_analyst_resume.docx"
}
```

## Run locally

### Backend

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
npm install
npm start
```

Open frontend at `http://localhost:4200`.
