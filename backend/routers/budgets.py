from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from typing import List
from datetime import datetime
import models, schemas
from database import get_db

router = APIRouter(prefix="/api/budgets", tags=["budgets"])

DEFAULT_BUDGETS = [
    {"name": "Shawn", "owner": "Shawn", "color": "#6366f1", "icon": "👤"},
    {"name": "Kimberly", "owner": "Kimberly", "color": "#ec4899", "icon": "👤"},
    {"name": "Household", "owner": "Household", "color": "#10b981", "icon": "🏠"},
]


@router.post("/seed")
def seed_budgets(db: Session = Depends(get_db)):
    existing = db.query(models.Budget).count()
    if existing > 0:
        return {"message": "Budgets already seeded"}
    for b in DEFAULT_BUDGETS:
        db.add(models.Budget(**b))
    db.commit()
    return {"message": f"Seeded {len(DEFAULT_BUDGETS)} budgets"}


@router.get("/", response_model=List[schemas.Budget])
def get_budgets(db: Session = Depends(get_db)):
    return db.query(models.Budget).all()


@router.get("/{budget_id}", response_model=schemas.Budget)
def get_budget(budget_id: int, db: Session = Depends(get_db)):
    b = db.query(models.Budget).filter(models.Budget.id == budget_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Budget not found")
    return b


@router.post("/", response_model=schemas.Budget)
def create_budget(budget: schemas.BudgetCreate, db: Session = Depends(get_db)):
    db_budget = models.Budget(**budget.model_dump())
    db.add(db_budget)
    db.commit()
    db.refresh(db_budget)
    return db_budget


@router.put("/{budget_id}", response_model=schemas.Budget)
def update_budget(budget_id: int, budget: schemas.BudgetUpdate, db: Session = Depends(get_db)):
    db_budget = db.query(models.Budget).filter(models.Budget.id == budget_id).first()
    if not db_budget:
        raise HTTPException(status_code=404, detail="Budget not found")
    for key, value in budget.model_dump(exclude_unset=True).items():
        setattr(db_budget, key, value)
    db.commit()
    db.refresh(db_budget)
    return db_budget


@router.delete("/{budget_id}")
def delete_budget(budget_id: int, db: Session = Depends(get_db)):
    db_budget = db.query(models.Budget).filter(models.Budget.id == budget_id).first()
    if not db_budget:
        raise HTTPException(status_code=404, detail="Budget not found")
    db.delete(db_budget)
    db.commit()
    return {"message": "Budget deleted"}


@router.get("/{budget_id}/summary", response_model=schemas.BudgetSummary)
def get_budget_summary(budget_id: int, db: Session = Depends(get_db)):
    budget = db.query(models.Budget).filter(models.Budget.id == budget_id).first()
    if not budget:
        raise HTTPException(status_code=404, detail="Budget not found")

    now = datetime.utcnow()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    # Total spent this month for this budget
    spent = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.budget_id == budget_id,
        models.Transaction.type == "debit",
        models.Transaction.date >= month_start,
    ).scalar() or 0.0

    income = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.budget_id == budget_id,
        models.Transaction.type == "credit",
        models.Transaction.date >= month_start,
    ).scalar() or 0.0

    # Remaining / percent
    remaining = None
    percent_used = None
    if budget.monthly_limit:
        remaining = budget.monthly_limit - spent
        percent_used = min((spent / budget.monthly_limit) * 100, 100) if budget.monthly_limit > 0 else 0

    # Category breakdown
    cat_rows = (
        db.query(
            models.Category.id,
            models.Category.name,
            models.Category.icon,
            models.Category.color,
            func.sum(models.Transaction.amount).label("total"),
        )
        .join(models.Transaction, models.Transaction.category_id == models.Category.id)
        .filter(
            models.Transaction.budget_id == budget_id,
            models.Transaction.type == "debit",
            models.Transaction.date >= month_start,
        )
        .group_by(models.Category.id)
        .order_by(func.sum(models.Transaction.amount).desc())
        .all()
    )

    # Fetch category limits for this budget
    limits = {
        cl.category_id: cl.monthly_limit
        for cl in db.query(models.BudgetCategoryLimit).filter(
            models.BudgetCategoryLimit.budget_id == budget_id
        ).all()
    }

    category_breakdown = []
    for row in cat_rows:
        cat_limit = limits.get(row.id)
        cat_remaining = (cat_limit - row.total) if cat_limit else None
        cat_pct = min((row.total / cat_limit) * 100, 100) if cat_limit and cat_limit > 0 else None
        category_breakdown.append(schemas.BudgetCategorySpend(
            category_id=row.id,
            category_name=row.name,
            category_icon=row.icon,
            category_color=row.color,
            spent=round(row.total, 2),
            limit=cat_limit,
            remaining=round(cat_remaining, 2) if cat_remaining is not None else None,
            percent_used=round(cat_pct, 1) if cat_pct is not None else None,
        ))

    # Uncategorised transactions
    uncat_total = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.budget_id == budget_id,
        models.Transaction.type == "debit",
        models.Transaction.category_id == None,
        models.Transaction.date >= month_start,
    ).scalar() or 0.0

    if uncat_total > 0:
        category_breakdown.append(schemas.BudgetCategorySpend(
            category_id=None,
            category_name="Uncategorised",
            category_icon="📦",
            category_color="#94a3b8",
            spent=round(uncat_total, 2),
        ))

    return schemas.BudgetSummary(
        budget=budget,
        spent_this_month=round(spent, 2),
        income_this_month=round(income, 2),
        monthly_limit=budget.monthly_limit,
        remaining=round(remaining, 2) if remaining is not None else None,
        percent_used=round(percent_used, 1) if percent_used is not None else None,
        category_breakdown=category_breakdown,
    )
