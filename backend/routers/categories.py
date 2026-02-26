from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import models, schemas
from database import get_db

router = APIRouter(prefix="/api/categories", tags=["categories"])

DEFAULT_CATEGORIES = [
    {"name": "Housing", "color": "#6366f1", "icon": "🏠"},
    {"name": "Food & Dining", "color": "#f59e0b", "icon": "🍔"},
    {"name": "Transportation", "color": "#10b981", "icon": "🚗"},
    {"name": "Shopping", "color": "#ec4899", "icon": "🛍️"},
    {"name": "Entertainment", "color": "#8b5cf6", "icon": "🎬"},
    {"name": "Health & Fitness", "color": "#ef4444", "icon": "💪"},
    {"name": "Utilities", "color": "#14b8a6", "icon": "💡"},
    {"name": "Travel", "color": "#f97316", "icon": "✈️"},
    {"name": "Education", "color": "#06b6d4", "icon": "📚"},
    {"name": "Income", "color": "#22c55e", "icon": "💰"},
    {"name": "Other", "color": "#94a3b8", "icon": "📦"},
]


@router.get("/", response_model=List[schemas.Category])
def get_categories(db: Session = Depends(get_db)):
    return db.query(models.Category).all()


@router.post("/seed")
def seed_categories(db: Session = Depends(get_db)):
    existing = db.query(models.Category).count()
    if existing > 0:
        return {"message": "Categories already seeded"}
    for cat in DEFAULT_CATEGORIES:
        db.add(models.Category(**cat))
    db.commit()
    return {"message": f"Seeded {len(DEFAULT_CATEGORIES)} categories"}


@router.post("/", response_model=schemas.Category)
def create_category(category: schemas.CategoryCreate, db: Session = Depends(get_db)):
    existing = db.query(models.Category).filter(models.Category.name == category.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Category already exists")
    db_category = models.Category(**category.model_dump())
    db.add(db_category)
    db.commit()
    db.refresh(db_category)
    return db_category


@router.put("/{category_id}", response_model=schemas.Category)
def update_category(category_id: int, category: schemas.CategoryUpdate, db: Session = Depends(get_db)):
    db_category = db.query(models.Category).filter(models.Category.id == category_id).first()
    if not db_category:
        raise HTTPException(status_code=404, detail="Category not found")
    for key, value in category.model_dump(exclude_unset=True).items():
        setattr(db_category, key, value)
    db.commit()
    db.refresh(db_category)
    return db_category


@router.delete("/{category_id}")
def delete_category(category_id: int, db: Session = Depends(get_db)):
    db_category = db.query(models.Category).filter(models.Category.id == category_id).first()
    if not db_category:
        raise HTTPException(status_code=404, detail="Category not found")
    db.delete(db_category)
    db.commit()
    return {"message": "Category deleted"}
