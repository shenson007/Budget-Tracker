from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from datetime import datetime, timedelta
import models, schemas
from database import get_db
from routers.budgets import get_budget_summary

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=schemas.DashboardSummary)
def get_summary(db: Session = Depends(get_db)):
    # Total balance across all accounts
    total_balance = db.query(func.sum(models.Account.balance)).scalar() or 0.0

    now = datetime.utcnow()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    income = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.type == "credit",
        models.Transaction.date >= month_start,
    ).scalar() or 0.0

    expenses = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.type == "debit",
        models.Transaction.date >= month_start,
    ).scalar() or 0.0

    # Spending by category (this month, debits only)
    cat_totals = (
        db.query(
            models.Category.name,
            models.Category.color,
            models.Category.icon,
            func.sum(models.Transaction.amount).label("total"),
        )
        .join(models.Transaction, models.Transaction.category_id == models.Category.id)
        .filter(
            models.Transaction.type == "debit",
            models.Transaction.date >= month_start,
        )
        .group_by(models.Category.id)
        .order_by(func.sum(models.Transaction.amount).desc())
        .all()
    )

    spending_by_category = [
        schemas.SpendingByCategory(
            category=row.name, color=row.color, icon=row.icon, total=round(row.total, 2)
        )
        for row in cat_totals
    ]

    # Monthly spending — last 6 months
    monthly = []
    for i in range(5, -1, -1):
        target = now - timedelta(days=30 * i)
        m_start = target.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if target.month == 12:
            m_end = target.replace(year=target.year + 1, month=1, day=1)
        else:
            m_end = target.replace(month=target.month + 1, day=1, hour=0, minute=0, second=0, microsecond=0)

        total = db.query(func.sum(models.Transaction.amount)).filter(
            models.Transaction.type == "debit",
            models.Transaction.date >= m_start,
            models.Transaction.date < m_end,
        ).scalar() or 0.0

        monthly.append(schemas.MonthlySpending(month=m_start.strftime("%b %Y"), total=round(total, 2)))

    # Recent transactions
    recent = (
        db.query(models.Transaction)
        .options(
            joinedload(models.Transaction.account),
            joinedload(models.Transaction.category),
            joinedload(models.Transaction.budget),
        )
        .order_by(models.Transaction.date.desc())
        .limit(10)
        .all()
    )

    # Budget summaries for all budgets
    budgets = db.query(models.Budget).all()
    budget_summaries = [get_budget_summary(b.id, db) for b in budgets]

    return schemas.DashboardSummary(
        total_balance=round(total_balance, 2),
        total_income_this_month=round(income, 2),
        total_expenses_this_month=round(expenses, 2),
        net_this_month=round(income - expenses, 2),
        spending_by_category=spending_by_category,
        monthly_spending=monthly,
        recent_transactions=recent,
        budget_summaries=budget_summaries,
    )
