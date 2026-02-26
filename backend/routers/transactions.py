from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from datetime import datetime
import models, schemas
from database import get_db

router = APIRouter(prefix="/api/transactions", tags=["transactions"])


@router.get("/", response_model=List[schemas.TransactionOut])
def get_transactions(
    account_id: Optional[int] = Query(None),
    budget_id: Optional[int] = Query(None),
    category_id: Optional[int] = Query(None),
    type: Optional[str] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    limit: int = Query(100),
    offset: int = Query(0),
    db: Session = Depends(get_db),
):
    query = db.query(models.Transaction).options(
        joinedload(models.Transaction.account),
        joinedload(models.Transaction.category),
        joinedload(models.Transaction.budget),
    )
    if account_id:
        query = query.filter(models.Transaction.account_id == account_id)
    if budget_id:
        query = query.filter(models.Transaction.budget_id == budget_id)
    if category_id:
        query = query.filter(models.Transaction.category_id == category_id)
    if type:
        query = query.filter(models.Transaction.type == type)
    if start_date:
        query = query.filter(models.Transaction.date >= start_date)
    if end_date:
        query = query.filter(models.Transaction.date <= end_date)
    return query.order_by(models.Transaction.date.desc()).offset(offset).limit(limit).all()


# FIXED PATHS BEFORE PARAMETERIZED ROUTES
@router.get("/queue", response_model=List[schemas.TransactionOut])
def get_review_queue(db: Session = Depends(get_db)):
    """All unreviewed transactions, oldest first."""
    return (
        db.query(models.Transaction)
        .options(
            joinedload(models.Transaction.account),
            joinedload(models.Transaction.category),
            joinedload(models.Transaction.budget),
        )
        .filter(models.Transaction.reviewed == False)
        .order_by(models.Transaction.date.asc())
        .all()
    )


@router.get("/queue/count")
def get_queue_count(db: Session = Depends(get_db)):
    count = db.query(models.Transaction).filter(models.Transaction.reviewed == False).count()
    return {"count": count}


# PARAMETERIZED ROUTES
@router.get("/{transaction_id}", response_model=schemas.TransactionOut)
def get_transaction(transaction_id: int, db: Session = Depends(get_db)):
    tx = db.query(models.Transaction).options(
        joinedload(models.Transaction.account),
        joinedload(models.Transaction.category),
        joinedload(models.Transaction.budget),
    ).filter(models.Transaction.id == transaction_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return tx


def _load_tx(db, tx_id):
    return db.query(models.Transaction).options(
        joinedload(models.Transaction.account),
        joinedload(models.Transaction.category),
        joinedload(models.Transaction.budget),
    ).filter(models.Transaction.id == tx_id).first()


@router.post("/", response_model=schemas.TransactionOut)
def create_transaction(transaction: schemas.TransactionCreate, db: Session = Depends(get_db)):
    data = transaction.model_dump()
    if not data.get("date"):
        data["date"] = datetime.utcnow()

    # Auto-inherit budget from account if not explicitly set
    if not data.get("budget_id"):
        account = db.query(models.Account).filter(models.Account.id == data["account_id"]).first()
        if account and account.budget_id:
            data["budget_id"] = account.budget_id

    db_tx = models.Transaction(**data)
    db.add(db_tx)

    # Update account balance
    account = db.query(models.Account).filter(models.Account.id == transaction.account_id).first()
    if account:
        if transaction.type == "debit":
            account.balance -= transaction.amount
        else:
            account.balance += transaction.amount

    db.commit()
    db.refresh(db_tx)
    return _load_tx(db, db_tx.id)


@router.put("/{transaction_id}", response_model=schemas.TransactionOut)
def update_transaction(transaction_id: int, transaction: schemas.TransactionUpdate, db: Session = Depends(get_db)):
    db_tx = db.query(models.Transaction).filter(models.Transaction.id == transaction_id).first()
    if not db_tx:
        raise HTTPException(status_code=404, detail="Transaction not found")

    # Reverse old balance effect
    account = db.query(models.Account).filter(models.Account.id == db_tx.account_id).first()
    if account:
        if db_tx.type == "debit":
            account.balance += db_tx.amount
        else:
            account.balance -= db_tx.amount

    for key, value in transaction.model_dump(exclude_unset=True).items():
        setattr(db_tx, key, value)

    # Apply new balance effect
    if account:
        if db_tx.type == "debit":
            account.balance -= db_tx.amount
        else:
            account.balance += db_tx.amount

    db.commit()
    db.refresh(db_tx)
    return _load_tx(db, db_tx.id)


@router.post("/{transaction_id}/review", response_model=schemas.TransactionOut)
def review_transaction(transaction_id: int, update: schemas.TransactionUpdate, db: Session = Depends(get_db)):
    """Apply changes and mark transaction as reviewed."""
    db_tx = db.query(models.Transaction).filter(models.Transaction.id == transaction_id).first()
    if not db_tx:
        raise HTTPException(status_code=404, detail="Transaction not found")

    old_amount = db_tx.amount
    old_type   = db_tx.type
    old_account_id = db_tx.account_id

    for key, value in update.model_dump(exclude_unset=True).items():
        setattr(db_tx, key, value)
    db_tx.reviewed = True

    # Re-reconcile balance if amount/type/account changed
    fields_changed = {k for k in update.model_dump(exclude_unset=True) if k in ("amount", "type", "account_id")}
    if fields_changed:
        # Reverse old effect
        old_acc = db.query(models.Account).filter(models.Account.id == old_account_id).first()
        if old_acc:
            old_acc.balance += old_amount if old_type == "debit" else -old_amount
        # Apply new effect
        new_acc = db.query(models.Account).filter(models.Account.id == db_tx.account_id).first()
        if new_acc:
            new_acc.balance -= db_tx.amount if db_tx.type == "debit" else -db_tx.amount

    db.commit()
    db.refresh(db_tx)
    return _load_tx(db, db_tx.id)


@router.delete("/{transaction_id}")
def delete_transaction(transaction_id: int, db: Session = Depends(get_db)):
    db_tx = db.query(models.Transaction).filter(models.Transaction.id == transaction_id).first()
    if not db_tx:
        raise HTTPException(status_code=404, detail="Transaction not found")

    # Reverse balance effect
    account = db.query(models.Account).filter(models.Account.id == db_tx.account_id).first()
    if account:
        if db_tx.type == "debit":
            account.balance += db_tx.amount
        else:
            account.balance -= db_tx.amount

    db.delete(db_tx)
    db.commit()
    return {"message": "Transaction deleted"}
