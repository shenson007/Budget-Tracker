from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class Budget(Base):
    __tablename__ = "budgets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    owner = Column(String, nullable=True)          # e.g. "Shawn", "Kimberly", "Household"
    color = Column(String, default="#6366f1")
    icon = Column(String, default="💼")
    monthly_limit = Column(Float, nullable=True)   # None = no limit set
    created_at = Column(DateTime, default=datetime.utcnow)

    accounts = relationship("Account", back_populates="budget")
    transactions = relationship("Transaction", back_populates="budget")
    category_limits = relationship("BudgetCategoryLimit", back_populates="budget", cascade="all, delete-orphan")


class BudgetCategoryLimit(Base):
    """Optional per-category monthly spend limits within a budget."""
    __tablename__ = "budget_category_limits"

    id = Column(Integer, primary_key=True, index=True)
    budget_id = Column(Integer, ForeignKey("budgets.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    monthly_limit = Column(Float, nullable=False)

    budget = relationship("Budget", back_populates="category_limits")
    category = relationship("Category")


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    type = Column(String, nullable=False)
    institution = Column(String, nullable=True)
    balance = Column(Float, default=0.0)
    currency = Column(String, default="USD")
    budget_id = Column(Integer, ForeignKey("budgets.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    budget = relationship("Budget", back_populates="accounts")
    transactions = relationship("Transaction", back_populates="account", cascade="all, delete-orphan")


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    color = Column(String, default="#6366f1")
    icon = Column(String, default="💳")
    created_at = Column(DateTime, default=datetime.utcnow)

    transactions = relationship("Transaction", back_populates="category")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    budget_id = Column(Integer, ForeignKey("budgets.id"), nullable=True)
    amount = Column(Float, nullable=False)
    description = Column(String, nullable=False)
    type = Column(String, nullable=False, default="debit")
    date = Column(DateTime, nullable=False, default=datetime.utcnow)
    notes = Column(String, nullable=True)
    reviewed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    account = relationship("Account", back_populates="transactions")
    category = relationship("Category", back_populates="transactions")
    budget = relationship("Budget", back_populates="transactions")
