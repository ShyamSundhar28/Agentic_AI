# Job Application Tracker (Angular + FastAPI)

This project provides an end-to-end workflow for job applications:

1. Paste a job description.
2. Generate an ATS-optimized resume as a Word file (`.docx`).
3. Save the resume to a folder you provide.
4. Update an Excel tracker in the same folder with metadata:
   - date
   - company name
   - role
   - uploaded resume file name
   - short description
   - job description excerpt

## Tech stack

- Frontend: Angular standalone component UI.
- Backend: FastAPI API.
- Document generation: `python-docx`.
- Excel tracking: `openpyxl`.

## API endpoints

- `GET /health`: basic health check.
- `POST /job-application/process`: creates resume and updates tracker Excel.

### Example request payload

```json
{
  "job_description": "We are hiring a Data Analyst...",
  "company_name": "Acme Corp",
  "role": "Data Analyst",
  "output_folder": "/Users/me/Documents/job-apps",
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
