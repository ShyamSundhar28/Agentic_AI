from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from docx import Document
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from openpyxl import Workbook, load_workbook
from pydantic import BaseModel, Field
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

TRACKER_HEADERS = [
    "Application Date",
    "Company Name",
    "Role",
    "Application Folder",
    "Resume DOCX",
    "Resume PDF",
    "Description",
    "Job Description",
]


class JobApplicationRequest(BaseModel):
    job_description: str = Field(..., min_length=20)
    company_name: str = Field(..., min_length=2)
    role: str = Field(..., min_length=2)
    output_folder: str = Field(..., min_length=1, description="Base folder like S:/Resume/Claude")
    applicant_name: str = Field(default="Candidate")
    application_date: str | None = Field(default=None, description="Format: YYYY-MM-DD")
    tracker_excel_filename: str = Field(default="job_applications.xlsx")
    resume_filename: str | None = Field(default=None, description="Optional custom DOCX filename")
    application_folder_name: str | None = Field(default=None, description="Optional folder under output_folder")


class JobApplicationResponse(BaseModel):
    application_folder: str
    resume_docx_path: str
    resume_pdf_path: str
    tracker_path: str
    applied_date: str
    extracted_keywords: list[str]
    ats_bullets: list[str]
    summary_preview: str
    metadata_row_number: int


app = FastAPI(title="Job Application Tracker API", version="1.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def slugify(value: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip())
    return safe.strip("_").lower() or "file"


def extract_keywords(job_description: str, limit: int = 12) -> list[str]:
    stop_words = {
        "the",
        "and",
        "for",
        "with",
        "you",
        "your",
        "are",
        "our",
        "this",
        "that",
        "from",
        "will",
        "have",
        "has",
        "into",
        "their",
        "about",
        "role",
        "job",
        "team",
        "years",
        "year",
        "experience",
    }
    words = re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{2,}", job_description.lower())
    counts: dict[str, int] = {}
    for word in words:
        if word in stop_words:
            continue
        counts[word] = counts.get(word, 0) + 1

    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [word for word, _ in ranked[:limit]]


def build_ats_bullets(role: str, keywords: list[str]) -> list[str]:
    top_keywords = keywords[:6]
    return [
        f"Tailored professional summary aligned with {role} responsibilities and measurable outcomes.",
        (
            "Core ATS keywords: "
            + ", ".join(top_keywords)
            + "."
            if top_keywords
            else "Core ATS keywords included from provided job description."
        ),
        "Delivered cross-functional projects using data-driven decisions, stakeholder communication, and process improvements.",
        "Built automation and documentation to improve execution speed, quality, and reliability.",
        "Demonstrated ownership from planning to delivery with clear impact metrics and continuous optimization.",
    ]


def build_summary_preview(role: str) -> str:
    return (
        f"Results-driven professional with experience mapped to {role}. "
        "Resume content optimized for ATS screening using role-specific keywords and impact-focused language."
    )


def wrap_text(text: str, width: int = 95) -> list[str]:
    words = text.split()
    if not words:
        return [""]

    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if len(candidate) <= width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def create_resume_docx(
    *,
    applicant_name: str,
    role: str,
    company_name: str,
    job_description: str,
    keywords: list[str],
    ats_bullets: list[str],
    summary_preview: str,
    output_path: Path,
) -> None:
    document = Document()
    document.add_heading(applicant_name, level=0)
    document.add_paragraph(f"Target Role: {role}")
    document.add_paragraph(f"Company: {company_name}")

    document.add_heading("Professional Summary", level=1)
    document.add_paragraph(summary_preview)

    document.add_heading("Key Skills", level=1)
    document.add_paragraph(", ".join(keywords) if keywords else "Communication, Collaboration, Problem Solving")

    document.add_heading("Selected Achievements", level=1)
    for bullet in ats_bullets:
        document.add_paragraph(bullet, style="List Bullet")

    document.add_heading("Job Description Alignment", level=1)
    document.add_paragraph(job_description[:3000])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    document.save(output_path)


def create_resume_pdf(
    *,
    applicant_name: str,
    role: str,
    company_name: str,
    keywords: list[str],
    ats_bullets: list[str],
    summary_preview: str,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(str(output_path), pagesize=LETTER)
    _, height = LETTER
    y = height - 50

    sections = [
        applicant_name,
        f"Target Role: {role}",
        f"Company: {company_name}",
        "",
        "ATS Resume Highlights",
    ]
    for line in sections:
        pdf.setFont("Helvetica-Bold" if line in {applicant_name, "ATS Resume Highlights"} else "Helvetica", 12)
        pdf.drawString(50, y, line)
        y -= 20

    pdf.setFont("Helvetica", 11)
    for line in wrap_text(summary_preview, width=92):
        pdf.drawString(50, y, line)
        y -= 16

    y -= 8
    skill_line = "Keywords: " + (", ".join(keywords) if keywords else "General skills")
    for line in wrap_text(skill_line):
        pdf.drawString(50, y, line)
        y -= 16

    y -= 8
    for bullet in ats_bullets:
        for idx, line in enumerate(wrap_text(bullet, width=90)):
            prefix = "• " if idx == 0 else "  "
            pdf.drawString(50, y, f"{prefix}{line}")
            y -= 16
            if y < 60:
                pdf.showPage()
                pdf.setFont("Helvetica", 11)
                y = height - 50

    pdf.save()


def upsert_tracker_row(
    *,
    tracker_path: Path,
    applied_date: str,
    company_name: str,
    role: str,
    application_folder: str,
    resume_docx_filename: str,
    resume_pdf_filename: str,
    description: str,
    job_description: str,
) -> int:
    if tracker_path.exists():
        workbook = load_workbook(tracker_path)
        worksheet = workbook.active
    else:
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Applications"
        worksheet.append(TRACKER_HEADERS)

    worksheet.append(
        [
            applied_date,
            company_name,
            role,
            application_folder,
            resume_docx_filename,
            resume_pdf_filename,
            description,
            job_description[:500],
        ]
    )
    row_number = worksheet.max_row
    workbook.save(tracker_path)
    return row_number


def parse_applied_date(raw_date: str | None) -> str:
    if raw_date is None or raw_date.strip() == "":
        return date.today().isoformat()

    try:
        return date.fromisoformat(raw_date).isoformat()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="application_date must be YYYY-MM-DD") from exc


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/job-application/process", response_model=JobApplicationResponse)
def process_job_application(payload: JobApplicationRequest) -> JobApplicationResponse:
    applied_date = parse_applied_date(payload.application_date)
    base_folder = Path(payload.output_folder).expanduser().resolve()
    base_folder.mkdir(parents=True, exist_ok=True)

    auto_folder_name = f"{applied_date}_{slugify(payload.company_name)}_{slugify(payload.role)}"
    folder_name = payload.application_folder_name or auto_folder_name
    application_folder = base_folder / folder_name
    application_folder.mkdir(parents=True, exist_ok=True)

    keywords = extract_keywords(payload.job_description)
    ats_bullets = build_ats_bullets(payload.role, keywords)
    summary_preview = build_summary_preview(payload.role)

    safe_docx_name = (
        payload.resume_filename
        if payload.resume_filename
        else f"{slugify(payload.company_name)}_{slugify(payload.role)}_resume.docx"
    )
    if not safe_docx_name.lower().endswith(".docx"):
        safe_docx_name = f"{safe_docx_name}.docx"

    resume_docx_path = application_folder / safe_docx_name
    resume_pdf_path = application_folder / f"{Path(safe_docx_name).stem}.pdf"
    tracker_path = application_folder / payload.tracker_excel_filename

    create_resume_docx(
        applicant_name=payload.applicant_name,
        role=payload.role,
        company_name=payload.company_name,
        job_description=payload.job_description,
        keywords=keywords,
        ats_bullets=ats_bullets,
        summary_preview=summary_preview,
        output_path=resume_docx_path,
    )
    create_resume_pdf(
        applicant_name=payload.applicant_name,
        role=payload.role,
        company_name=payload.company_name,
        keywords=keywords,
        ats_bullets=ats_bullets,
        summary_preview=summary_preview,
        output_path=resume_pdf_path,
    )

    metadata_description = (
        f"ATS-tailored resume generated for {payload.role} at {payload.company_name}. "
        f"Keywords: {', '.join(keywords[:8])}"
    )
    row_number = upsert_tracker_row(
        tracker_path=tracker_path,
        applied_date=applied_date,
        company_name=payload.company_name,
        role=payload.role,
        application_folder=application_folder.name,
        resume_docx_filename=resume_docx_path.name,
        resume_pdf_filename=resume_pdf_path.name,
        description=metadata_description,
        job_description=payload.job_description,
    )

    return JobApplicationResponse(
        application_folder=str(application_folder),
        resume_docx_path=str(resume_docx_path),
        resume_pdf_path=str(resume_pdf_path),
        tracker_path=str(tracker_path),
        applied_date=applied_date,
        extracted_keywords=keywords,
        ats_bullets=ats_bullets,
        summary_preview=summary_preview,
        metadata_row_number=row_number,
    )
