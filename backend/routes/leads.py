import csv
import io
import asyncio
import logging
import sqlite3
import re
from typing import Any, Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from fastapi.responses import StreamingResponse

from backend.config import USE_REAL_AI, MAX_CONCURRENT
from backend.db.database import db_session
from backend.models.lead import Lead
from backend.services.scoring import score_lead
from backend.services.messaging import generate_message

router = APIRouter()
logger = logging.getLogger(__name__)

REQUIRED_FIELDS = {"name", "email", "company", "role", "industry"}

# Lock to protect shared counters during concurrent processing
_process_lock = asyncio.Lock()


# ── helpers ──────────────────────────────────────────────────────────────────

def _row_to_dict(row: Any) -> dict:
    return dict(row)


def _normalize_header(h: str) -> str:
    """Normalize CSV header: lowercase, strip whitespace/underscores."""
    return re.sub(r"[\s_]+", " ", h.strip().lower()).strip()


HEADER_ALIASES = {
    "name": "name", "full name": "name", "fullname": "name", "lead name": "name",
    "email": "email", "email address": "email", "e-mail": "email",
    "company": "company", "company name": "company", "organization": "company",
    "role": "role", "job title": "role", "title": "role", "position": "role",
    "industry": "industry", "sector": "industry",
}


def _resolve_headers(raw_headers: list[str]) -> dict[str, str]:
    """Map raw CSV headers to canonical field names, handling aliases."""
    mapping = {}
    for raw in raw_headers:
        normalized = _normalize_header(raw)
        canonical = HEADER_ALIASES.get(normalized)
        if canonical:
            mapping[raw] = canonical
    return mapping


# ── routes ────────────────────────────────────────────────────────────────────

@router.post("/upload", summary="Upload a CSV file of leads")
async def upload_leads(file: UploadFile = File(...)):
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")

    content = await file.read()
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File is not valid UTF-8")

    reader = csv.DictReader(io.StringIO(text))

    if reader.fieldnames is None:
        raise HTTPException(status_code=400, detail="CSV is empty or malformed")

    # Resolve headers (handles aliases like "Job Title" → "role")
    header_map = _resolve_headers(list(reader.fieldnames))
    resolved = set(header_map.values())
    missing = REQUIRED_FIELDS - resolved
    if missing:
        raise HTTPException(
            status_code=422,
            detail=f"CSV missing required columns: {', '.join(sorted(missing))}. "
                   f"Found: {', '.join(reader.fieldnames)}",
        )

    inserted = 0
    skipped = 0
    duplicates = 0

    with db_session() as conn:
        for row in reader:
            # Map raw keys to canonical names
            clean = {}
            for raw_key, value in row.items():
                canonical = header_map.get(raw_key)
                if canonical:
                    clean[canonical] = (value or "").strip()

            # Skip rows with empty required fields
            if not all(clean.get(f) for f in REQUIRED_FIELDS):
                skipped += 1
                continue

            try:
                conn.execute(
                    "INSERT INTO leads (name, email, company, role, industry) VALUES (?,?,?,?,?)",
                    (clean["name"], clean["email"], clean["company"], clean["role"], clean["industry"]),
                )
                inserted += 1
            except sqlite3.IntegrityError:
                duplicates += 1

    logger.info("CSV upload: inserted=%d skipped=%d duplicates=%d", inserted, skipped, duplicates)

    msg = f"Uploaded {inserted} leads"
    if duplicates:
        msg += f" ({duplicates} duplicate emails skipped)"
    if skipped:
        msg += f" ({skipped} incomplete rows skipped)"

    return {"message": msg, "count": inserted, "duplicates": duplicates, "skipped": skipped}


@router.post("/process", summary="Score and generate messages for all unprocessed leads")
async def process_leads():
    # Find leads that have no result, or have an error result (for retry)
    with db_session() as conn:
        unprocessed = conn.execute(
            """
            SELECT l.* FROM leads l
            LEFT JOIN results r ON r.lead_id = l.id
            WHERE r.id IS NULL
            ORDER BY l.id
            """
        ).fetchall()

    if not unprocessed:
        return {"message": "No unprocessed leads found", "processed": 0, "total": 0, "errors": []}

    leads_list = [Lead(**_row_to_dict(r)) for r in unprocessed]
    errors: list[dict] = []
    processed = 0

    # Mark all as "processing" before starting
    with db_session() as conn:
        for lead in leads_list:
            conn.execute(
                """INSERT OR IGNORE INTO results (lead_id, score, category, reason, subject, body, status)
                   VALUES (?, 0, 'cold', '', '', '', 'processing')""",
                (lead.id,),
            )

    async def process_one(lead: Lead):
        nonlocal processed
        try:
            score_data = await score_lead(lead)
            message_data = await generate_message(lead, score_data)
            with db_session() as conn:
                conn.execute(
                    """UPDATE results
                       SET score=?, category=?, reason=?, subject=?, body=?, status='processed'
                       WHERE lead_id=?""",
                    (score_data.score, score_data.category, score_data.reason,
                     message_data.subject, message_data.body, lead.id),
                )
            async with _process_lock:
                processed += 1
        except Exception as exc:
            logger.error("Failed to process lead %d (%s): %s", lead.id, lead.name, exc)
            try:
                with db_session() as conn:
                    conn.execute(
                        "UPDATE results SET status='error', reason=? WHERE lead_id=?",
                        (str(exc)[:500], lead.id),
                    )
            except Exception:
                pass
            async with _process_lock:
                errors.append({"lead_id": lead.id, "name": lead.name, "error": str(exc)})

    sem = asyncio.Semaphore(MAX_CONCURRENT)

    async def bounded(lead: Lead):
        async with sem:
            await process_one(lead)

    await asyncio.gather(*[bounded(lead) for lead in leads_list])

    logger.info("Processing complete: %d/%d succeeded, %d errors", processed, len(leads_list), len(errors))

    return {
        "message": f"Processed {processed} of {len(leads_list)} leads",
        "processed": processed,
        "total": len(leads_list),
        "errors": errors,
    }


@router.post("/retry-errors", summary="Retry all leads that failed processing")
async def retry_errors():
    with db_session() as conn:
        error_results = conn.execute(
            "SELECT r.lead_id FROM results r WHERE r.status = 'error'"
        ).fetchall()

    if not error_results:
        return {"message": "No failed leads to retry", "count": 0}

    # Delete error results so /process picks them up
    with db_session() as conn:
        conn.execute("DELETE FROM results WHERE status = 'error'")

    count = len(error_results)
    logger.info("Cleared %d error results for retry", count)

    # Now run the process pipeline
    return await process_leads()


@router.get("/leads", summary="List all leads with their results")
async def list_leads(category: Optional[str] = Query(None, description="Filter by category: hot, warm, cold")):
    with db_session() as conn:
        leads = [_row_to_dict(r) for r in conn.execute("SELECT * FROM leads ORDER BY id")]
        results: dict[int, dict] = {}
        for row in conn.execute("SELECT * FROM results"):
            results[row["lead_id"]] = _row_to_dict(row)

    data = [{"lead": lead, "result": results.get(lead["id"])} for lead in leads]

    if category and category in ("hot", "warm", "cold"):
        data = [d for d in data if d["result"] and d["result"]["category"] == category]

    return data


@router.get("/leads/{lead_id}", summary="Get a single lead with full details")
async def get_lead(lead_id: int):
    with db_session() as conn:
        lead_row = conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
        if not lead_row:
            raise HTTPException(status_code=404, detail="Lead not found")
        lead = _row_to_dict(lead_row)
        result_row = conn.execute("SELECT * FROM results WHERE lead_id = ?", (lead_id,)).fetchone()
        result = _row_to_dict(result_row) if result_row else None

    return {"lead": lead, "result": result}


@router.get("/metrics", summary="Pipeline metrics")
async def get_metrics():
    with db_session() as conn:
        total = conn.execute("SELECT COUNT(*) c FROM leads").fetchone()["c"]
        rows = conn.execute(
            "SELECT category, status, COUNT(*) c FROM results GROUP BY category, status"
        ).fetchall()

    hot = warm = cold = processed = errors = pending = 0
    for row in rows:
        cat, status, count = row["category"], row["status"], row["c"]
        if status == "processed":
            processed += count
            if cat == "hot": hot = count
            elif cat == "warm": warm = count
            elif cat == "cold": cold = count
        elif status == "error":
            errors += count
        elif status in ("pending", "processing"):
            pending += count

    unprocessed = total - processed - errors - pending
    return {
        "total": total,
        "processed": processed,
        "errors": errors,
        "pending": pending,
        "unprocessed": unprocessed,
        "hot": hot,
        "warm": warm,
        "cold": cold,
    }


@router.get("/config", summary="System configuration")
async def get_config():
    return {
        "mode": "openai" if USE_REAL_AI else "simulation",
        "description": (
            "Using OpenAI API for scoring and messaging"
            if USE_REAL_AI else
            "Using local rule-based simulation (no API cost)"
        ),
        "max_concurrent": MAX_CONCURRENT,
    }


@router.get("/export", summary="Export all leads with results as CSV")
async def export_leads():
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT
                l.id, l.name, l.email, l.company, l.role, l.industry,
                r.score, r.category, r.reason, r.subject, r.body, r.status
            FROM leads l
            LEFT JOIN results r ON r.lead_id = l.id
            ORDER BY l.id
            """
        ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "name", "email", "company", "role", "industry",
                     "score", "category", "reason", "subject", "body", "status"])
    for row in rows:
        writer.writerow(list(row))

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=leadflow_export.csv"},
    )


@router.delete("/leads", summary="Clear all leads and results")
async def clear_leads():
    with db_session() as conn:
        conn.execute("DELETE FROM results")
        conn.execute("DELETE FROM leads")
    logger.info("All leads and results cleared")
    return {"message": "All leads and results deleted"}
