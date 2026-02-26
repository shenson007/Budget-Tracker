"""Seed script — realistic sample data for GridCrash."""
import requests
import random
from datetime import datetime, timedelta

BASE = "http://localhost:8000"

def api(method, path, body=None):
    r = getattr(requests, method)(f"{BASE}{path}", json=body)
    r.raise_for_status()
    return r.json()

# ── 1. Set budget limits ──────────────────────────────────────────────────────
budgets = api("get", "/api/budgets/")
budget_map = {b["name"]: b["id"] for b in budgets}

api("put", f"/api/budgets/{budget_map['Shawn']}",    {"monthly_limit": 800.0,  "icon": "👤", "color": "#6366f1"})
api("put", f"/api/budgets/{budget_map['Kimberly']}", {"monthly_limit": 800.0,  "icon": "👤", "color": "#ec4899"})
api("put", f"/api/budgets/{budget_map['Household']}", {"monthly_limit": 1000.0, "icon": "🏠", "color": "#10b981"})
print("✅ Budget limits set")

# ── 2. Create accounts ────────────────────────────────────────────────────────
accounts_to_create = [
    {"name": "Shawn - Chase Checking",    "type": "checking",    "institution": "Chase",           "balance": 3240.50, "budget_id": budget_map["Shawn"]},
    {"name": "Shawn - Chase Sapphire",    "type": "credit_card", "institution": "Chase",           "balance": -412.80, "budget_id": budget_map["Shawn"]},
    {"name": "Kimberly - BofA Checking",  "type": "checking",    "institution": "Bank of America", "balance": 2180.00, "budget_id": budget_map["Kimberly"]},
    {"name": "Kimberly - Amex Gold",      "type": "credit_card", "institution": "Amex",            "balance": -287.55, "budget_id": budget_map["Kimberly"]},
    {"name": "Joint Checking",            "type": "checking",    "institution": "Wells Fargo",     "balance": 5820.00, "budget_id": budget_map["Household"]},
    {"name": "Joint Savings",             "type": "savings",     "institution": "Wells Fargo",     "balance": 14200.00,"budget_id": budget_map["Household"]},
]

account_ids = {}
for acc in accounts_to_create:
    result = api("post", "/api/accounts/", acc)
    account_ids[acc["name"]] = result["id"]
print(f"✅ Created {len(accounts_to_create)} accounts")

# ── 3. Fetch categories ───────────────────────────────────────────────────────
cats = api("get", "/api/categories/")
cat_map = {c["name"]: c["id"] for c in cats}

# ── 4. Seed transactions ──────────────────────────────────────────────────────
now = datetime.utcnow()
month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

def rand_date():
    days_in = (now - month_start).days
    offset = random.randint(0, max(days_in, 0))
    return (month_start + timedelta(days=offset, hours=random.randint(7, 22), minutes=random.randint(0, 59))).isoformat()

shawn_cc   = account_ids["Shawn - Chase Sapphire"]
shawn_chk  = account_ids["Shawn - Chase Checking"]
kim_cc     = account_ids["Kimberly - Amex Gold"]
kim_chk    = account_ids["Kimberly - BofA Checking"]
joint_chk  = account_ids["Joint Checking"]

shawn_id     = budget_map["Shawn"]
kimberly_id  = budget_map["Kimberly"]
household_id = budget_map["Household"]

transactions = [
    # ── Shawn (budget: ~$720 spent) ──
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Food & Dining"],    "amount": 14.50,  "description": "Chipotle",              "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Food & Dining"],    "amount": 9.75,   "description": "Starbucks",             "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Food & Dining"],    "amount": 22.40,  "description": "Chili's",               "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Food & Dining"],    "amount": 8.99,   "description": "McDonald's",            "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Food & Dining"],    "amount": 11.20,  "description": "Panera Bread",          "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Transportation"],   "amount": 48.00,  "description": "Shell Gas Station",     "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Transportation"],   "amount": 52.50,  "description": "Shell Gas Station",     "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Transportation"],   "amount": 18.00,  "description": "Uber",                  "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Shopping"],         "amount": 89.99,  "description": "Amazon",                "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Shopping"],         "amount": 42.00,  "description": "Target",                "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Entertainment"],    "amount": 15.99,  "description": "Netflix",               "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Entertainment"],    "amount": 14.99,  "description": "Spotify",               "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Entertainment"],    "amount": 38.50,  "description": "AMC Movie Tickets",     "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Health & Fitness"], "amount": 45.00,  "description": "Planet Fitness",        "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Health & Fitness"], "amount": 32.80,  "description": "CVS Pharmacy",          "type": "debit",  "date": rand_date()},
    {"account_id": shawn_cc,  "budget_id": shawn_id, "category_id": cat_map["Education"],        "amount": 29.99,  "description": "Udemy Course",          "type": "debit",  "date": rand_date()},
    {"account_id": shawn_chk, "budget_id": shawn_id, "category_id": cat_map["Income"],           "amount": 2800.00,"description": "Payroll - Direct Deposit", "type": "credit","date": rand_date()},

    # ── Kimberly (budget: ~$760 spent) ──
    {"account_id": kim_cc,  "budget_id": kimberly_id, "category_id": cat_map["Food & Dining"],    "amount": 67.40,  "description": "Whole Foods",           "type": "debit",  "date": rand_date()},
    {"account_id": kim_cc,  "budget_id": kimberly_id, "category_id": cat_map["Food & Dining"],    "amount": 12.50,  "description": "Starbucks",             "type": "debit",  "date": rand_date()},
    {"account_id": kim_cc,  "budget_id": kimberly_id, "category_id": cat_map["Food & Dining"],    "amount": 24.80,  "description": "Olive Garden",          "type": "debit",  "date": rand_date()},
    {"account_id": kim_cc,  "budget_id": kimberly_id, "category_id": cat_map["Food & Dining"],    "amount": 9.40,   "description": "Dunkin' Donuts",        "type": "debit",  "date": rand_date()},
    {"account_id": kim_cc,  "budget_id": kimberly_id, "category_id": cat_map["Shopping"],         "amount": 134.99, "description": "Nordstrom",             "type": "debit",  "date": rand_date()},
    {"account_id": kim_cc,  "budget_id": kimberly_id, "category_id": cat_map["Shopping"],         "amount": 58.20,  "description": "Macy's",               "type": "debit",  "date": rand_date()},
    {"account_id": kim_cc,  "budget_id": kimberly_id, "category_id": cat_map["Shopping"],         "amount": 29.99,  "description": "Amazon",               "type": "debit",  "date": rand_date()},
    {"account_id": kim_cc,  "budget_id": kimberly_id, "category_id": cat_map["Health & Fitness"], "amount": 95.00,  "description": "Yoga Studio Membership","type": "debit",  "date": rand_date()},
    {"account_id": kim_cc,  "budget_id": kimberly_id, "category_id": cat_map["Health & Fitness"], "amount": 44.60,  "description": "Walgreens",             "type": "debit",  "date": rand_date()},
    {"account_id": kim_cc,  "budget_id": kimberly_id, "category_id": cat_map["Entertainment"],    "amount": 18.99,  "description": "Disney+",               "type": "debit",  "date": rand_date()},
    {"account_id": kim_cc,  "budget_id": kimberly_id, "category_id": cat_map["Entertainment"],    "amount": 55.00,  "description": "Concert Tickets",       "type": "debit",  "date": rand_date()},
    {"account_id": kim_cc,  "budget_id": kimberly_id, "category_id": cat_map["Transportation"],   "amount": 44.00,  "description": "BP Gas Station",        "type": "debit",  "date": rand_date()},
    {"account_id": kim_cc,  "budget_id": kimberly_id, "category_id": cat_map["Transportation"],   "amount": 22.00,  "description": "Lyft",                  "type": "debit",  "date": rand_date()},
    {"account_id": kim_cc,  "budget_id": kimberly_id, "category_id": cat_map["Education"],        "amount": 49.00,  "description": "MasterClass",           "type": "debit",  "date": rand_date()},
    {"account_id": kim_chk, "budget_id": kimberly_id, "category_id": cat_map["Income"],           "amount": 2400.00,"description": "Payroll - Direct Deposit","type": "credit","date": rand_date()},

    # ── Household (budget: ~$930 spent) ──
    {"account_id": joint_chk, "budget_id": household_id, "category_id": cat_map["Housing"],         "amount": 1850.00,"description": "Rent",                  "type": "debit",  "date": rand_date()},
    {"account_id": joint_chk, "budget_id": household_id, "category_id": cat_map["Utilities"],        "amount": 94.20,  "description": "AT&T Internet",         "type": "debit",  "date": rand_date()},
    {"account_id": joint_chk, "budget_id": household_id, "category_id": cat_map["Utilities"],        "amount": 128.50, "description": "ComEd Electric Bill",   "type": "debit",  "date": rand_date()},
    {"account_id": joint_chk, "budget_id": household_id, "category_id": cat_map["Utilities"],        "amount": 62.30,  "description": "Nicor Gas",             "type": "debit",  "date": rand_date()},
    {"account_id": joint_chk, "budget_id": household_id, "category_id": cat_map["Food & Dining"],    "amount": 187.40, "description": "Costco",                "type": "debit",  "date": rand_date()},
    {"account_id": joint_chk, "budget_id": household_id, "category_id": cat_map["Food & Dining"],    "amount": 112.80, "description": "Walmart Grocery",       "type": "debit",  "date": rand_date()},
    {"account_id": joint_chk, "budget_id": household_id, "category_id": cat_map["Food & Dining"],    "amount": 93.60,  "description": "Kroger",                "type": "debit",  "date": rand_date()},
    {"account_id": joint_chk, "budget_id": household_id, "category_id": cat_map["Health & Fitness"], "amount": 48.00,  "description": "YMCA Family Membership","type": "debit",  "date": rand_date()},
    {"account_id": joint_chk, "budget_id": household_id, "category_id": cat_map["Shopping"],         "amount": 74.99,  "description": "Home Depot",            "type": "debit",  "date": rand_date()},
    {"account_id": joint_chk, "budget_id": household_id, "category_id": cat_map["Entertainment"],    "amount": 17.99,  "description": "Hulu",                  "type": "debit",  "date": rand_date()},
    {"account_id": joint_chk, "budget_id": household_id, "category_id": cat_map["Transportation"],   "amount": 189.00, "description": "Car Insurance - Geico", "type": "debit",  "date": rand_date()},
    {"account_id": joint_chk, "budget_id": household_id, "category_id": cat_map["Income"],           "amount": 5200.00,"description": "Joint Account Transfer", "type": "credit", "date": rand_date()},
]

for tx in transactions:
    api("post", "/api/transactions/", tx)

print(f"✅ Seeded {len(transactions)} transactions")

# ── 5. Summary ────────────────────────────────────────────────────────────────
for b in api("get", "/api/budgets/"):
    summary = api("get", f"/api/budgets/{b['id']}/summary")
    limit = summary['monthly_limit']
    spent = summary['spent_this_month']
    pct = f"{summary['percent_used']:.0f}%" if summary['percent_used'] is not None else "no limit"
    print(f"  💼 {b['name']:12s}  spent ${spent:>8.2f} / ${limit:>8.2f}  ({pct})")

print("\n✅ Done! Open http://localhost:5173")
