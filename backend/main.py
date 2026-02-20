from __future__ import annotations

import csv
import io
import re
import sqlite3
import uuid
from dataclasses import dataclass
from threading import Lock
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

REQUIRED_COLUMNS = {"employee_id", "employee_name", "department", "income"}
BLOCKED_SQL_PATTERNS = [
    r"\bdrop\b",
    r"\bdelete\b",
    r"\bupdate\b",
    r"\balter\b",
    r"\btruncate\b",
    r"\battach\b",
    r"\bdetach\b",
    r"\bcopy\b",
]


@dataclass(frozen=True)
class QueryTemplate:
    key: str
    name: str
    description: str
    sql: str


TEMPLATES = {
    "top_earner": QueryTemplate(
        key="top_earner",
        name="Top Earner",
        description="Show the employee with highest income",
        sql=(
            "SELECT employee_id, employee_name, department, income "
            "FROM employees ORDER BY income DESC LIMIT 1"
        ),
    ),
    "top_n_earners": QueryTemplate(
        key="top_n_earners",
        name="Top N Earners",
        description="Show top N employees by income",
        sql=(
            "SELECT employee_id, employee_name, department, income "
            "FROM employees ORDER BY income DESC LIMIT {n}"
        ),
    ),
    "avg_by_department": QueryTemplate(
        key="avg_by_department",
        name="Average Income by Department",
        description="Compare departments by average income",
        sql=(
            "SELECT department, ROUND(AVG(income), 2) AS avg_income, COUNT(*) AS employee_count "
            "FROM employees GROUP BY department ORDER BY avg_income DESC"
        ),
    ),
    "above_threshold": QueryTemplate(
        key="above_threshold",
        name="Income Above Threshold",
        description="Show employees with income above threshold",
        sql=(
            "SELECT employee_id, employee_name, department, income "
            "FROM employees WHERE income > {threshold} ORDER BY income DESC"
        ),
    ),
}


class PreprocessReport(BaseModel):
    rows_before: int
    rows_after: int
    duplicates_removed: int
    null_counts: dict[str, int]


class UploadResponse(BaseModel):
    dataset_id: str
    report: PreprocessReport
    errors: list[str]
    row_count: int


class QueryRequest(BaseModel):
    dataset_id: str
    sql: str


class TemplateQueryRequest(BaseModel):
    dataset_id: str
    template_key: str
    top_n: int = Field(default=5, ge=1, le=100)
    threshold: float = Field(default=100000.0, ge=0)


class ChatQueryRequest(BaseModel):
    dataset_id: str
    question: str
    top_n: int = Field(default=5, ge=1, le=100)
    threshold: float = Field(default=100000.0, ge=0)


class QueryResponse(BaseModel):
    sql: str
    rows: list[dict[str, Any]]


app = FastAPI(title="Agentic AI Dashboard API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


_DATASETS: dict[str, list[dict[str, Any]]] = {}
_LOCK = Lock()


def normalize_key(key: str) -> str:
    key = key.strip().lower()
    key = re.sub(r"[^a-z0-9]+", "_", key)
    return key.strip("_")


def parse_income(value: Any) -> float | None:
    try:
        parsed = float(str(value).strip())
        return parsed
    except (TypeError, ValueError):
        return None


def preprocess_rows(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], PreprocessReport]:
    normalized: list[dict[str, Any]] = []
    for row in rows:
        mapped: dict[str, Any] = {}
        for key, value in row.items():
            clean_key = normalize_key(str(key))
            mapped[clean_key] = str(value).strip() if value is not None else ""

        if "income" in mapped:
            mapped["income"] = parse_income(mapped["income"])
        normalized.append(mapped)

    deduped_map: dict[str, dict[str, Any]] = {}
    for row in normalized:
        deduped_map[str(sorted(row.items()))] = row
    deduped = list(deduped_map.values())

    null_counts: dict[str, int] = {}
    for row in deduped:
        for key, value in row.items():
            is_null = value in (None, "")
            if isinstance(value, float) and value != value:  # NaN
                is_null = True
            if is_null:
                null_counts[key] = null_counts.get(key, 0) + 1

    report = PreprocessReport(
        rows_before=len(rows),
        rows_after=len(deduped),
        duplicates_removed=len(rows) - len(deduped),
        null_counts=null_counts,
    )
    return deduped, report


def validate_rows(rows: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    if not rows:
        return ["No data rows found in file."]

    missing = REQUIRED_COLUMNS - set(rows[0].keys())
    if missing:
        errors.append(f"Missing required columns: {sorted(missing)}")

    if not any(isinstance(r.get("income"), (float, int)) and r.get("income") is not None for r in rows):
        errors.append("Column 'income' has no valid numeric values.")

    return errors


def is_safe_sql(sql: str) -> tuple[bool, str]:
    lowered = sql.lower().strip()
    if ";" in lowered:
        return False, "Only one statement is allowed (no semicolons)."
    if not lowered.startswith("select") and not lowered.startswith("with"):
        return False, "Only SELECT/WITH queries are allowed."
    for pattern in BLOCKED_SQL_PATTERNS:
        if re.search(pattern, lowered):
            return False, f"Blocked SQL keyword detected: {pattern}"
    return True, "OK"


def run_query(rows: list[dict[str, Any]], sql: str) -> list[dict[str, Any]]:
    safe, reason = is_safe_sql(sql)
    if not safe:
        raise HTTPException(status_code=400, detail=reason)

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE employees (
            employee_id TEXT,
            employee_name TEXT,
            department TEXT,
            income REAL
        )
        """
    )

    conn.executemany(
        "INSERT INTO employees (employee_id, employee_name, department, income) VALUES (?, ?, ?, ?)",
        [
            (row.get("employee_id"), row.get("employee_name"), row.get("department"), row.get("income"))
            for row in rows
        ],
    )

    result = conn.execute(sql).fetchall()
    return [dict(r) for r in result]


def to_sql_from_question(question: str, top_n: int, threshold: float) -> str:
    q = question.lower()
    if "more income" in q or "highest income" in q or "top earner" in q:
        return TEMPLATES["top_earner"].sql
    if "top" in q and "income" in q:
        return TEMPLATES["top_n_earners"].sql.format(n=top_n)
    if "average" in q and "department" in q:
        return TEMPLATES["avg_by_department"].sql
    if "above" in q and "income" in q:
        return TEMPLATES["above_threshold"].sql.format(threshold=threshold)
    return TEMPLATES["top_n_earners"].sql.format(n=top_n)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/templates")
def templates() -> list[dict[str, str]]:
    return [
        {"key": t.key, "name": t.name, "description": t.description, "sql": t.sql}
        for t in TEMPLATES.values()
    ]


@app.post("/upload", response_model=UploadResponse)
async def upload_csv(file: UploadFile = File(...)) -> UploadResponse:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    content = await file.read()
    reader = csv.DictReader(io.StringIO(content.decode("utf-8")))
    rows = list(reader)

    cleaned, report = preprocess_rows(rows)
    errors = validate_rows(cleaned)

    if errors:
        return UploadResponse(dataset_id="", report=report, errors=errors, row_count=0)

    dataset_id = str(uuid.uuid4())
    with _LOCK:
        _DATASETS[dataset_id] = cleaned

    return UploadResponse(dataset_id=dataset_id, report=report, errors=[], row_count=len(cleaned))


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest) -> QueryResponse:
    rows = _DATASETS.get(req.dataset_id)
    if rows is None:
        raise HTTPException(status_code=404, detail="Dataset not found. Re-upload file.")
    result = run_query(rows, req.sql)
    return QueryResponse(sql=req.sql, rows=result)


@app.post("/query/template", response_model=QueryResponse)
def query_template(req: TemplateQueryRequest) -> QueryResponse:
    rows = _DATASETS.get(req.dataset_id)
    if rows is None:
        raise HTTPException(status_code=404, detail="Dataset not found. Re-upload file.")

    template = TEMPLATES.get(req.template_key)
    if not template:
        raise HTTPException(status_code=400, detail="Unknown template key.")

    sql = template.sql.format(n=req.top_n, threshold=req.threshold)
    result = run_query(rows, sql)
    return QueryResponse(sql=sql, rows=result)


@app.post("/query/chat", response_model=QueryResponse)
def query_chat(req: ChatQueryRequest) -> QueryResponse:
    rows = _DATASETS.get(req.dataset_id)
    if rows is None:
        raise HTTPException(status_code=404, detail="Dataset not found. Re-upload file.")

    sql = to_sql_from_question(req.question, req.top_n, req.threshold)
    result = run_query(rows, sql)
    return QueryResponse(sql=sql, rows=result)
