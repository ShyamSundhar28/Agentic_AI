# Agentic AI SQL Dashboard (Angular + FastAPI)

This repository now contains a **full Angular frontend + backend API** foundation for your dashboard idea:

- Non-technical users upload CSV files from UI.
- Backend preprocesses + validates uploaded data.
- Users run prebuilt SQL using buttons/toggles.
- Users ask chat-like questions (NL to constrained SQL mapping).
- SQL guardrails block unsafe statements on backend.

## Project structure

```text
.
├── angular.json
├── package.json
├── tsconfig.json
├── tsconfig.app.json
├── tsconfig.spec.json
├── backend/
│   ├── main.py
│   └── requirements.txt
├── data/
│   └── sample_employees.csv
└── src/
    ├── index.html
    ├── main.ts
    ├── styles.css
    └── app/
        ├── app.component.ts
        ├── components/dashboard/
        │   ├── dashboard.component.ts
        │   ├── dashboard.component.html
        │   └── dashboard.component.css
        ├── models/dashboard.models.ts
        └── services/dashboard.service.ts
```

## What is implemented now

### Frontend (Angular)
- CSV upload UI and preprocessing report display
- Dataset-ready state after backend validation
- Query controls:
  - Top Earner
  - Top N Earners
  - Income Above Threshold
  - Average by Department
- Chat-style query input
- SQL + result table display

### Backend (FastAPI)
- `POST /upload`: accepts CSV, preprocesses, validates, returns `dataset_id`
- `GET /templates`: returns available template metadata
- `POST /query/template`: runs chosen prebuilt query template
- `POST /query/chat`: maps plain English question to constrained SQL and runs it
- `POST /query`: run direct SQL with safety checks
- SQL guardrails:
  - no semicolon/chained statements
  - only `SELECT`/`WITH`
  - blocks risky keywords (`DROP`, `DELETE`, `UPDATE`, etc.)

## Run locally

### 1) Run backend API

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### 2) Run Angular frontend (new terminal)

```bash
npm install
npm start
```

Open:
- Frontend: `http://localhost:4200`
- API docs: `http://localhost:8000/docs`

## Sample data

Use `data/sample_employees.csv` for quick testing.

## Next implementation steps

1. Add persistent storage (Redis/Postgres) for dataset sessions instead of in-memory dictionary.
2. Add authentication + role-based access for query endpoints.
3. Add richer Query Pattern Library (domain packs for HR, Sales, Finance, Operations).
4. Add audit logging and query approval workflow before execution.
5. Start GCP migration path:
   - uploads to GCS
   - curated data in BigQuery
   - orchestration via Cloud Run/Functions
   - NL→SQL through Vertex AI with policy enforcement
