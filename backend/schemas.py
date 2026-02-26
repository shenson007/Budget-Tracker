from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


# --- Budget Schemas ---
class BudgetCategoryLimitBase(BaseModel):
    category_id: int
    monthly_limit: float


class BudgetCategoryLimitOut(BudgetCategoryLimitBase):
    id: int
    category: Optional[dict] = None

    class Config:
        from_attributes = True


class BudgetBase(BaseModel):
    name: str
    owner: Optional[str] = None
    color: Optional[str] = "#6366f1"
    icon: Optional[str] = "💼"
    monthly_limit: Optional[float] = None


class BudgetCreate(BudgetBase):
    pass


class BudgetUpdate(BaseModel):
    name: Optional[str] = None
    owner: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None
    monthly_limit: Optional[float] = None


class Budget(BudgetBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# --- Account Schemas ---
class AccountBase(BaseModel):
    name: str
    type: str
    institution: Optional[str] = None
    balance: Optional[float] = 0.0
    currency: Optional[str] = "USD"
    budget_id: Optional[int] = None


class AccountCreate(AccountBase):
    pass


class AccountUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None
    institution: Optional[str] = None
    balance: Optional[float] = None
    currency: Optional[str] = None
    budget_id: Optional[int] = None


class Account(AccountBase):
    id: int
    created_at: datetime
    budget: Optional[Budget] = None

    class Config:
        from_attributes = True


# --- Category Schemas ---
class CategoryBase(BaseModel):
    name: str
    color: Optional[str] = "#6366f1"
    icon: Optional[str] = "💳"


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None


class Category(CategoryBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# --- Transaction Schemas ---
class TransactionBase(BaseModel):
    account_id: int
    category_id: Optional[int] = None
    budget_id: Optional[int] = None
    amount: float
    description: str
    type: Optional[str] = "debit"
    date: Optional[datetime] = None
    notes: Optional[str] = None
    reviewed: Optional[bool] = False


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    account_id: Optional[int] = None
    category_id: Optional[int] = None
    budget_id: Optional[int] = None
    amount: Optional[float] = None
    description: Optional[str] = None
    type: Optional[str] = None
    date: Optional[datetime] = None
    notes: Optional[str] = None
    reviewed: Optional[bool] = None


class TransactionOut(TransactionBase):
    id: int
    created_at: datetime
    account: Optional[Account] = None
    category: Optional[Category] = None
    budget: Optional[Budget] = None

    class Config:
        from_attributes = True


# --- Budget Summary Schemas ---
class BudgetCategorySpend(BaseModel):
    category_id: Optional[int]
    category_name: str
    category_icon: str
    category_color: str
    spent: float
    limit: Optional[float] = None
    remaining: Optional[float] = None
    percent_used: Optional[float] = None


class BudgetSummary(BaseModel):
    budget: Budget
    spent_this_month: float
    income_this_month: float
    monthly_limit: Optional[float]
    remaining: Optional[float]
    percent_used: Optional[float]
    category_breakdown: List[BudgetCategorySpend]


# --- Dashboard Schemas ---
class SpendingByCategory(BaseModel):
    category: str
    color: str
    icon: str
    total: float


class MonthlySpending(BaseModel):
    month: str
    total: float


class DashboardSummary(BaseModel):
    total_balance: float
    total_income_this_month: float
    total_expenses_this_month: float
    net_this_month: float
    spending_by_category: list[SpendingByCategory]
    monthly_spending: list[MonthlySpending]
    recent_transactions: list[TransactionOut]
    budget_summaries: list[BudgetSummary]
