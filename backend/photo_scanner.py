"""
GridCrash Photo Scanner
-----------------------
Scans the local Photos library for NEW financial screenshots since the last run.
Tracks reviewed UUIDs so nothing is ever processed twice.
Pre-filters by screenshot dimensions before sending to Claude — saves tokens.
"""
import sqlite3, os, json, base64, re, shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional
import anthropic

# ── Config ────────────────────────────────────────────────────────────────────
PHOTOS_DB    = Path.home() / "Pictures/Photos Library.photoslibrary/database/Photos.sqlite"
DERIVATIVES  = Path.home() / "Pictures/Photos Library.photoslibrary/resources/derivatives/masters"
SCAN_STATE   = Path.home() / ".openclaw/workspace/photo-scan-state.json"
SCRATCH      = Path("/tmp/gridcrash-photo-scan")

COREDATA_EPOCH = datetime(2001, 1, 1, tzinfo=timezone.utc)

# Known iPhone screenshot dimensions (portrait & landscape, various models)
SCREENSHOT_DIMS = {
    (1290, 2796), (2796, 1290),   # iPhone 14/15 Pro Max
    (1179, 2556), (2556, 1179),   # iPhone 14/15 Pro
    (1284, 2778), (2778, 1284),   # iPhone 12/13 Pro Max
    (1170, 2532), (2532, 1170),   # iPhone 12/13
    (1125, 2436), (2436, 1125),   # iPhone X/XS/11 Pro
    (1242, 2688), (2688, 1242),   # iPhone XS Max
    (828,  1792), (1792, 828),    # iPhone XR/11
    (750,  1334), (1334, 750),    # iPhone 8/SE
    (2732, 2048), (2048, 2732),   # iPad Pro 12.9"
    (2388, 1668), (1668, 2388),   # iPad Pro 11"
    (2360, 1640), (1640, 2360),   # iPad 10th gen
}


# ── State management ──────────────────────────────────────────────────────────
def load_state() -> dict:
    if SCAN_STATE.exists():
        return json.loads(SCAN_STATE.read_text())
    return {"last_scan": None, "reviewed": {}}


def save_state(state: dict):
    SCAN_STATE.write_text(json.dumps(state, indent=2))


# ── Photos DB query ───────────────────────────────────────────────────────────
def query_new_screenshots(state: dict) -> list:
    """Return unreviewed screenshot-dimensioned assets from this month."""
    reviewed = set(state.get("reviewed", {}).keys())

    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    ts_start = (month_start - COREDATA_EPOCH).total_seconds()

    conn = sqlite3.connect(f"file:{PHOTOS_DB}?mode=ro", uri=True)
    cur  = conn.cursor()
    cur.execute("""
        SELECT ZUUID, ZDATECREATED, ZFILENAME, ZWIDTH, ZHEIGHT, ZUNIFORMTYPEIDENTIFIER
        FROM ZASSET
        WHERE ZDATECREATED >= ?
          AND ZMEDIATYPE = 1
        ORDER BY ZDATECREATED DESC
    """, (ts_start,))
    rows = cur.fetchall()
    conn.close()

    candidates = []
    for uuid, ts, fname, w, h, mime in rows:
        if uuid in reviewed:
            continue
        if (w, h) not in SCREENSHOT_DIMS:
            continue
        dt = COREDATA_EPOCH + timedelta(seconds=ts)
        cst = dt - timedelta(hours=6)
        candidates.append({
            "uuid": uuid,
            "filename": fname,
            "captured_at": cst.strftime("%Y-%m-%d %H:%M:%S CST"),
            "dimensions": f"{w}x{h}",
            "mime": mime,
        })

    return candidates


# ── Find local file ───────────────────────────────────────────────────────────
def find_local_file(uuid: str, filename: str) -> Optional[Path]:
    """Look for the original or a derivative cached locally."""
    # Try originals first
    for root, dirs, files in os.walk(Path.home() / "Pictures/Photos Library.photoslibrary/originals"):
        for f in files:
            if uuid in f:
                return Path(root) / f

    # Fall back to derivatives (compressed preview — still readable)
    prefix = uuid[0].upper()
    deriv_dir = DERIVATIVES / prefix
    if deriv_dir.exists():
        for f in deriv_dir.iterdir():
            if uuid in f.name:
                return f

    return None


# ── Claude analysis ───────────────────────────────────────────────────────────
PROMPT = """You are a financial screenshot detector.

Look at this image and answer in JSON:
{
  "is_financial": true/false,
  "institution": "bank or app name, or null",
  "transactions": [
    { "date": "YYYY-MM-DD or 'pending'", "description": "merchant name", "amount": 12.34, "type": "debit or credit", "cardholder": "name if visible, else null" }
  ],
  "notes": "brief note or null"
}

Rules:
- Only include actual transactions (skip payments, interest, balance lines)  
- "debit" = money spent, "credit" = money received/refunded
- amount is always positive
- If not financial, return is_financial=false and empty transactions array
- Return ONLY the JSON object, no markdown
"""


def analyze_image(img_path: Path) -> dict:
    auth_path = Path.home() / ".openclaw/agents/main/agent/auth-profiles.json"
    key = json.loads(auth_path.read_text())["profiles"]["anthropic:default"]["key"]
    client = anthropic.Anthropic(api_key=key)

    data = img_path.read_bytes()
    b64  = base64.standard_b64encode(data).decode()
    suffix = img_path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if suffix in ("jpg", "jpeg") else f"image/{suffix}"

    msg = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {"type": "base64", "media_type": mime, "data": b64}},
                {"type": "text",  "text": PROMPT},
            ]
        }]
    )
    raw = msg.content[0].text.strip()
    raw = re.sub(r'^```json\s*', '', raw)
    raw = re.sub(r'^```\s*', '',   raw)
    raw = re.sub(r'\s*```$', '',   raw)
    return json.loads(raw)


# ── Main scan ─────────────────────────────────────────────────────────────────
def scan(verbose=True) -> list[dict]:
    """
    Scan for new financial screenshots. Returns list of found transactions.
    Updates scan state so nothing is reviewed twice.
    """
    state = load_state()
    candidates = query_new_screenshots(state)

    if verbose:
        print(f"📸 Found {len(candidates)} new screenshot-shaped images to check")

    SCRATCH.mkdir(exist_ok=True)
    financial_hits = []

    for asset in candidates:
        uuid = asset["uuid"]
        local = find_local_file(uuid, asset["filename"])

        # Mark as reviewed regardless (so we skip it next time even if not local)
        state["reviewed"][uuid] = {
            "reviewed_at": datetime.now().isoformat(),
            "captured_at": asset["captured_at"],
            "local": str(local) if local else None,
            "result": "not_local" if not local else "pending",
        }

        if not local:
            if verbose:
                print(f"  ⏭️  {asset['captured_at']} — not downloaded locally, skipping")
            continue

        # Copy to scratch for analysis
        scratch_path = SCRATCH / f"{uuid}{local.suffix}"
        shutil.copy2(local, scratch_path)

        try:
            result = analyze_image(scratch_path)
            state["reviewed"][uuid]["result"] = "financial" if result.get("is_financial") else "not_financial"
            state["reviewed"][uuid]["institution"] = result.get("institution")

            if result.get("is_financial") and result.get("transactions"):
                if verbose:
                    print(f"  💰 {asset['captured_at']} — {result['institution']} — {len(result['transactions'])} transactions")
                financial_hits.append({
                    "uuid": uuid,
                    "captured_at": asset["captured_at"],
                    "institution": result.get("institution"),
                    "transactions": result["transactions"],
                    "notes": result.get("notes"),
                })
            else:
                if verbose:
                    print(f"  ✅ {asset['captured_at']} — not financial, skipped")

        except Exception as e:
            state["reviewed"][uuid]["result"] = f"error: {e}"
            if verbose:
                print(f"  ❌ {asset['captured_at']} — error: {e}")
        finally:
            scratch_path.unlink(missing_ok=True)

    # Cleanup scratch
    try:
        SCRATCH.rmdir()
    except OSError:
        pass

    state["last_scan"] = datetime.now().isoformat()
    save_state(state)

    if verbose:
        print(f"\n✅ Scan complete. {len(financial_hits)} financial screenshots found.")
        total_tx = sum(len(h["transactions"]) for h in financial_hits)
        print(f"   {total_tx} transactions ready for review.")

    return financial_hits


if __name__ == "__main__":
    hits = scan()
    if hits:
        print("\n── Extracted transactions ──")
        for h in hits:
            print(f"\n{h['institution']} ({h['captured_at']})")
            for tx in h["transactions"]:
                sign = "-" if tx["type"] == "debit" else "+"
                print(f"  {tx['date']:12s}  {tx['description'][:40]:40s}  {sign}${tx['amount']:.2f}")
