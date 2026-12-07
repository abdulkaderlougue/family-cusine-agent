import re
import unicodedata
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Dish, Household
from app.schemas import DishCreate


def normalize_name(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value.casefold())
    normalized = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", normalized).strip()


def add_dish(db: Session, household: Household, payload: DishCreate) -> Dish:
    normalized = normalize_name(payload.name)
    existing = db.scalar(select(Dish).where(Dish.household_id == household.id, Dish.normalized_name == normalized))
    if existing:
        existing.active = True
        existing.category = payload.category
        existing.cuisine = payload.cuisine
        existing.meal_types = ",".join(payload.meal_types)
        existing.rice_based = payload.rice_based
        existing.frequency = payload.frequency
        existing.preferred_by = payload.preferred_by
        existing.description = payload.description
        db.commit()
        db.refresh(existing)
        return existing

    dish = Dish(
        household_id=household.id,
        name=payload.name.strip(),
        normalized_name=normalized,
        category=payload.category,
        cuisine=payload.cuisine,
        meal_types=",".join(payload.meal_types),
        rice_based=payload.rice_based,
        frequency=payload.frequency,
        preferred_by=payload.preferred_by,
        description=payload.description,
    )
    db.add(dish)
    db.commit()
    db.refresh(dish)
    return dish


def serialize_dish(dish: Dish) -> dict:
    return {
        "id": dish.id,
        "name": dish.name,
        "category": dish.category,
        "cuisine": dish.cuisine,
        "meal_types": [x for x in dish.meal_types.split(",") if x],
        "rice_based": dish.rice_based,
        "frequency": dish.frequency,
        "preferred_by": dish.preferred_by,
    }
