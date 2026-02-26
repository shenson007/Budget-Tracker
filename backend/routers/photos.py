import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
import photo_scanner

router = APIRouter(prefix="/api/photos", tags=["photos"])


class PhotoTransaction(BaseModel):
    date: str
    description: str
    amount: float
    type: str
    cardholder: Optional[str] = None


class PhotoHit(BaseModel):
    uuid: str
    captured_at: str
    institution: Optional[str]
    transactions: List[PhotoTransaction]
    notes: Optional[str]


class ScanResult(BaseModel):
    scanned: int
    financial_found: int
    hits: List[PhotoHit]


@router.post("/scan", response_model=ScanResult)
def scan_photos():
    """Scan Photos library for new financial screenshots since last run."""
    hits = photo_scanner.scan(verbose=False)
    state = photo_scanner.load_state()
    total_scanned = len([v for v in state["reviewed"].values()
                         if v.get("result") not in (None, "not_local")])
    return ScanResult(
        scanned=total_scanned,
        financial_found=len(hits),
        hits=[
            PhotoHit(
                uuid=h["uuid"],
                captured_at=h["captured_at"],
                institution=h["institution"],
                transactions=[PhotoTransaction(**t) for t in h["transactions"]],
                notes=h.get("notes"),
            )
            for h in hits
        ]
    )


@router.get("/state")
def get_scan_state():
    """Return current scan state summary."""
    state = photo_scanner.load_state()
    reviewed = state.get("reviewed", {})
    return {
        "last_scan": state.get("last_scan"),
        "total_reviewed": len(reviewed),
        "financial": len([v for v in reviewed.values() if v.get("result") == "financial"]),
        "not_financial": len([v for v in reviewed.values() if v.get("result") == "not_financial"]),
    }
