"""Import transactions extracted from Feb 20 screenshots."""
import requests, json
from datetime import datetime

BASE = "http://localhost:8000"

def api(method, path, body=None):
    r = getattr(requests, method)(f"{BASE}{path}", json=body)
    r.raise_for_status()
    return r.json()

# ── Fetch lookup data ─────────────────────────────────────────────────────────
budgets    = {b["name"]: b["id"] for b in api("get", "/api/budgets/")}
categories = {c["name"]: c["id"] for c in api("get", "/api/categories/")}

shawn_id     = budgets["Shawn"]
kimberly_id  = budgets["Kimberly"]
household_id = budgets["Household"]

cat = categories  # shorthand

# ── Create accounts ───────────────────────────────────────────────────────────
accounts_data = [
    {"name": "Capital One Quicksilver (shared)",  "type": "credit_card", "institution": "Capital One", "balance": 0.0, "budget_id": shawn_id},
    {"name": "Apple Card (household)",            "type": "credit_card", "institution": "Apple",        "balance": 0.0, "budget_id": household_id},
    {"name": "Bass Pro Shops Club Card",          "type": "credit_card", "institution": "Capital One", "balance": 0.0, "budget_id": shawn_id},
]

acc = {}
for a in accounts_data:
    result = api("post", "/api/accounts/", a)
    acc[a["name"]] = result["id"]
    print(f"  ✅ Account: {a['name']} (id {result['id']})")

quicksilver = acc["Capital One Quicksilver (shared)"]
apple_card  = acc["Apple Card (household)"]
bass_pro    = acc["Bass Pro Shops Club Card"]

# ── Transactions ──────────────────────────────────────────────────────────────
# Pending = use today's date (Feb 25 2026)
# "Wednesday" = Feb 25, "Monday" = Feb 23, "Sunday" = Feb 22

transactions = [
    # ── Capital One Quicksilver (split by cardholder) ──
    # Kimberly's charges (authorized user 0450)
    {"account_id": quicksilver, "budget_id": kimberly_id,  "category_id": cat["Shopping"],       "amount": 21.90, "description": "Dollar Tree",                    "type": "debit",  "date": "2026-02-25T00:00:00"},
    {"account_id": quicksilver, "budget_id": kimberly_id,  "category_id": cat["Food & Dining"],  "amount": 68.53, "description": "Victoria's Mexican Restaurant",   "type": "debit",  "date": "2026-02-25T00:00:00"},
    {"account_id": quicksilver, "budget_id": kimberly_id,  "category_id": cat["Shopping"],       "amount": 44.86, "description": "Amazon",                         "type": "debit",  "date": "2026-02-11T00:00:00"},

    # ── Apple Card (household) ──
    {"account_id": apple_card,  "budget_id": household_id, "category_id": cat["Food & Dining"],  "amount": 56.25, "description": "Walmart Neighborhood Market",     "type": "debit",  "date": "2026-02-25T00:00:00"},
    {"account_id": apple_card,  "budget_id": household_id, "category_id": cat["Shopping"],       "amount": 52.40, "description": "Halara",                          "type": "debit",  "date": "2026-02-25T00:00:00"},
    {"account_id": apple_card,  "budget_id": household_id, "category_id": cat["Transportation"], "amount": 10.95, "description": "Casey's",                         "type": "debit",  "date": "2026-02-23T00:00:00"},
    {"account_id": apple_card,  "budget_id": household_id, "category_id": cat["Health & Fitness"],"amount": 19.99,"description": "PlushCare",                       "type": "debit",  "date": "2026-02-23T00:00:00"},
    {"account_id": apple_card,  "budget_id": household_id, "category_id": cat["Shopping"],       "amount": 30.00, "description": "Apple",                           "type": "debit",  "date": "2026-02-22T00:00:00"},
    {"account_id": apple_card,  "budget_id": household_id, "category_id": cat["Entertainment"],  "amount": 39.99, "description": "Steam Games",                     "type": "debit",  "date": "2026-02-22T00:00:00"},

    # ── Bass Pro Shops Card (Shawn) ──
    {"account_id": bass_pro,    "budget_id": shawn_id,     "category_id": cat["Food & Dining"],  "amount": 29.50, "description": "Waffle House",                    "type": "debit",  "date": "2026-02-25T00:00:00"},
    {"account_id": bass_pro,    "budget_id": shawn_id,     "category_id": cat["Entertainment"],  "amount": 29.99, "description": "Valve / Steam",                   "type": "debit",  "date": "2026-02-25T00:00:00"},
    {"account_id": bass_pro,    "budget_id": shawn_id,     "category_id": cat["Food & Dining"],  "amount": 46.01, "description": "Village Inn",                     "type": "debit",  "date": "2026-02-17T00:00:00"},
    {"account_id": bass_pro,    "budget_id": shawn_id,     "category_id": cat["Food & Dining"],  "amount": 10.71, "description": "Wendy's",                         "type": "debit",  "date": "2026-02-06T00:00:00"},
]

imported = 0
for tx in transactions:
    api("post", "/api/transactions/", tx)
    imported += 1

print(f"\n✅ Imported {imported} transactions")

# ── Summary ───────────────────────────────────────────────────────────────────
print("\nBudget summary:")
for b in api("get", "/api/budgets/"):
    s = api("get", f"/api/budgets/{b['id']}/summary")
    limit = s["monthly_limit"]
    spent = s["spent_this_month"]
    pct   = f"{s['percent_used']:.0f}%" if s["percent_used"] is not None else "no limit"
    print(f"  {b['icon']} {b['name']:12s}  spent ${spent:>7.2f} / ${limit or 0:>7.2f}  ({pct})")
