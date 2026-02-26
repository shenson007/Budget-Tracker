import os
import json
import base64
import csv
import io
import re
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
import pdfplumber
import anthropic
import models
from database import get_db

router = APIRouter(prefix="/api/import", tags=["import"])


# ── Load Anthropic key from OpenClaw auth ────────────────────────────────────
def _get_anthropic_key() -> str:
    path = os.path.expanduser("~/.openclaw/agents/main/agent/auth-profiles.json")
    try:
        with open(path) as f:
            d = json.load(f)
        return d["profiles"]["anthropic:default"]["key"]
    except Exception:
        raise RuntimeError("Could not load Anthropic API key from OpenClaw auth")


# ── Schemas ──────────────────────────────────────────────────────────────────
class ParsedTransaction(BaseModel):
    date: str
    description: str
    amount: float
    type: str              # "debit" | "credit"
    raw: Optional[str] = None


class ImportPreviewResponse(BaseModel):
    transactions: List[ParsedTransaction]
    source_type: str       # "csv" | "pdf" | "image"
    institution: Optional[str] = None
    parse_notes: Optional[str] = None


class ConfirmTransaction(BaseModel):
    date: str
    description: str
    amount: float
    type: str
    account_id: int
    budget_id: Optional[int] = None
    category_id: Optional[int] = None
    notes: Optional[str] = None


class ImportConfirmRequest(BaseModel):
    transactions: List[ConfirmTransaction]


# ── Helpers ──────────────────────────────────────────────────────────────────
PARSE_PROMPT = """You are a financial data parser. Extract all transactions from the provided bank or credit card statement.

Return ONLY a JSON object in this exact format:
{
  "institution": "Bank name if identifiable, else null",
  "parse_notes": "Any useful notes about the parsing, or null",
  "transactions": [
    {
      "date": "YYYY-MM-DD",
      "description": "Merchant or description",
      "amount": 12.34,
      "type": "debit or credit"
    }
  ]
}

Rules:
- "debit" = money OUT (purchases, payments, withdrawals)
- "credit" = money IN (deposits, refunds, payments received)
- amount is always positive
- Skip opening/closing balances, minimum payment lines, and totals
- Normalise all dates to YYYY-MM-DD format
- Clean up descriptions (remove reference numbers, card numbers, etc.)
- If a year is ambiguous, use the current year
"""


def _call_claude_text(text: str) -> dict:
    client = anthropic.Anthropic(api_key=_get_anthropic_key())
    msg = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=4096,
        messages=[{
            "role": "user",
            "content": f"{PARSE_PROMPT}\n\nStatement content:\n{text[:12000]}"
        }]
    )
    raw = msg.content[0].text.strip()
    # Strip markdown code fences if present
    raw = re.sub(r'^```json\s*', '', raw)
    raw = re.sub(r'^```\s*', '', raw)
    raw = re.sub(r'\s*```$', '', raw)
    return json.loads(raw)


def _call_claude_image(image_bytes: bytes, mime_type: str) -> dict:
    client = anthropic.Anthropic(api_key=_get_anthropic_key())
    b64 = base64.standard_b64encode(image_bytes).decode("utf-8")
    msg = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=4096,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {"type": "base64", "media_type": mime_type, "data": b64},
                },
                {"type": "text", "text": PARSE_PROMPT}
            ]
        }]
    )
    raw = msg.content[0].text.strip()
    raw = re.sub(r'^```json\s*', '', raw)
    raw = re.sub(r'^```\s*', '', raw)
    raw = re.sub(r'\s*```$', '', raw)
    return json.loads(raw)


def _parse_csv(content: bytes) -> dict:
    """Try to parse common bank CSV formats, fall back to AI if unrecognised."""
    text = content.decode("utf-8", errors="replace")

    # Try auto-detection of common formats
    reader = csv.DictReader(io.StringIO(text))
    fields = [f.strip().lower() for f in (reader.fieldnames or [])]

    transactions = []

    # Common column name patterns
    date_cols   = [f for f in fields if any(x in f for x in ["date", "posted", "trans"])]
    desc_cols   = [f for f in fields if any(x in f for x in ["desc", "merchant", "memo", "payee", "name", "detail"])]
    amount_cols = [f for f in fields if any(x in f for x in ["amount", "debit", "credit", "charge"])]

    if date_cols and desc_cols and amount_cols:
        date_col   = date_cols[0]
        desc_col   = desc_cols[0]

        for row in reader:
            row_lower = {k.strip().lower(): v for k, v in row.items()}
            try:
                raw_date = row_lower.get(date_col, "").strip()
                desc     = row_lower.get(desc_col, "").strip()
                if not raw_date or not desc:
                    continue

                # Normalise date
                for fmt in ["%m/%d/%Y", "%Y-%m-%d", "%m/%d/%y", "%d/%m/%Y", "%b %d, %Y"]:
                    try:
                        parsed_date = datetime.strptime(raw_date, fmt).strftime("%Y-%m-%d")
                        break
                    except ValueError:
                        parsed_date = raw_date

                # Amount logic: look for separate debit/credit cols or single amount col
                debit_col  = next((f for f in fields if "debit" in f), None)
                credit_col = next((f for f in fields if "credit" in f), None)

                if debit_col and credit_col:
                    debit_val  = row_lower.get(debit_col, "").strip().replace(",", "").replace("$", "").replace("(", "-").replace(")", "")
                    credit_val = row_lower.get(credit_col, "").strip().replace(",", "").replace("$", "").replace("(", "-").replace(")", "")
                    if debit_val and float(debit_val or 0) != 0:
                        amount = abs(float(debit_val))
                        tx_type = "debit"
                    elif credit_val and float(credit_val or 0) != 0:
                        amount = abs(float(credit_val))
                        tx_type = "credit"
                    else:
                        continue
                else:
                    raw_amount = row_lower.get(amount_cols[0], "0").strip().replace(",", "").replace("$", "").replace("(", "-").replace(")", "")
                    if not raw_amount:
                        continue
                    amount  = float(raw_amount)
                    tx_type = "credit" if amount > 0 else "debit"
                    amount  = abs(amount)

                transactions.append({"date": parsed_date, "description": desc, "amount": round(amount, 2), "type": tx_type})

            except (ValueError, TypeError):
                continue

        if transactions:
            return {"institution": None, "parse_notes": f"Parsed {len(transactions)} rows from CSV", "transactions": transactions}

    # Fall back to AI if we couldn't parse it
    return _call_claude_text(text)


def _parse_pdf(content: bytes) -> dict:
    text_parts = []
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                text_parts.append(t)
    full_text = "\n".join(text_parts)
    if not full_text.strip():
        raise HTTPException(status_code=422, detail="Could not extract text from PDF")
    return _call_claude_text(full_text)


# ── Routes ───────────────────────────────────────────────────────────────────
@router.post("/preview", response_model=ImportPreviewResponse)
async def preview_import(file: UploadFile = File(...)):
    content   = await file.read()
    filename  = (file.filename or "").lower()
    mime      = (file.content_type or "").lower()

    try:
        if filename.endswith(".csv") or "csv" in mime:
            result      = _parse_csv(content)
            source_type = "csv"
        elif filename.endswith(".pdf") or "pdf" in mime:
            result      = _parse_pdf(content)
            source_type = "pdf"
        elif any(filename.endswith(x) for x in [".png", ".jpg", ".jpeg", ".webp", ".gif"]) or "image" in mime:
            img_mime    = mime if mime.startswith("image/") else f"image/{filename.rsplit('.', 1)[-1]}"
            result      = _call_claude_image(content, img_mime)
            source_type = "image"
        else:
            # Try as text/CSV last resort
            result      = _call_claude_text(content.decode("utf-8", errors="replace"))
            source_type = "text"
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=422, detail=f"AI could not parse a structured response: {e}")
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))

    transactions = [
        ParsedTransaction(
            date=tx.get("date", ""),
            description=tx.get("description", ""),
            amount=float(tx.get("amount", 0)),
            type=tx.get("type", "debit"),
            raw=None,
        )
        for tx in result.get("transactions", [])
        if tx.get("description") and tx.get("amount")
    ]

    return ImportPreviewResponse(
        transactions=transactions,
        source_type=source_type,
        institution=result.get("institution"),
        parse_notes=result.get("parse_notes"),
    )


@router.post("/confirm")
def confirm_import(request: ImportConfirmRequest, db: Session = Depends(get_db)):
    created = 0
    for tx in request.transactions:
        try:
            date = datetime.strptime(tx.date, "%Y-%m-%d")
        except ValueError:
            date = datetime.utcnow()

        # Auto-assign budget from account if not set
        budget_id = tx.budget_id
        if not budget_id:
            account = db.query(models.Account).filter(models.Account.id == tx.account_id).first()
            if account and account.budget_id:
                budget_id = account.budget_id

        db_tx = models.Transaction(
            account_id=tx.account_id,
            category_id=tx.category_id,
            budget_id=budget_id,
            amount=tx.amount,
            description=tx.description,
            type=tx.type,
            date=date,
            notes=tx.notes,
        )
        db.add(db_tx)

        # Update account balance
        account = db.query(models.Account).filter(models.Account.id == tx.account_id).first()
        if account:
            account.balance = account.balance + tx.amount if tx.type == "credit" else account.balance - tx.amount

        created += 1

    db.commit()
    return {"imported": created, "message": f"Successfully imported {created} transactions"}
