from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import Household, Dish, MealLog
from app.schemas import DishCreate, MealRecordCreate
from app.services.catalog import add_dish, serialize_dish
from app.services.recommender import suggest_meals
from app.services.planner import build_weekly_plan

router = APIRouter(prefix="/api/v1", tags=["meals"])


def get_household(db: Session) -> Household:
    household = db.scalar(select(Household).order_by(Household.id))
    if not household:
        raise HTTPException(status_code=503, detail="Le foyer n'est pas initialisé. Lancez python -m app.seed.")
    return household


@router.get("/dishes")
def list_dishes(db: Session = Depends(get_db)):
    household = get_household(db)
    dishes = db.scalars(select(Dish).where(Dish.household_id == household.id, Dish.active.is_(True)).order_by(Dish.name))
    return [serialize_dish(dish) for dish in dishes]


@router.post("/dishes", status_code=201)
def create_dish(payload: DishCreate, db: Session = Depends(get_db)):
    household = get_household(db)
    return serialize_dish(add_dish(db, household, payload))


@router.get("/suggestions/{meal_type}")
def meal_suggestions(meal_type: str, db: Session = Depends(get_db)):
    household = get_household(db)
    try:
        dishes = suggest_meals(db, household, meal_type)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    note = "Pour le dîner, je privilégie les plats sans riz." if meal_type == "dinner" else "Voici des idées pour le déjeuner."
    return {"meal_type": meal_type, "suggestions": [serialize_dish(d) for d in dishes], "recommendation_note": note}


@router.post("/meal-history", status_code=201)
def record_meal(payload: MealRecordCreate, db: Session = Depends(get_db)):
    household = get_household(db)
    dish = db.scalar(select(Dish).where(Dish.id == payload.dish_id, Dish.household_id == household.id))
    if not dish:
        raise HTTPException(status_code=404, detail="Plat introuvable dans ce foyer.")
    if payload.meal_type not in {"lunch", "dinner"}:
        raise HTTPException(status_code=400, detail="meal_type doit être lunch ou dinner.")
    if payload.feedback and payload.feedback not in {"loved", "liked", "disliked"}:
        raise HTTPException(status_code=400, detail="feedback doit être loved, liked ou disliked.")
    log = MealLog(household_id=household.id, **payload.model_dump())
    db.add(log)
    db.commit()
    db.refresh(log)
    return {"id": log.id, "dish": dish.name, "meal_date": log.meal_date, "meal_type": log.meal_type, "feedback": log.feedback}


@router.get("/meal-history")
def meal_history(limit: int = 20, db: Session = Depends(get_db)):
    household = get_household(db)
    rows = db.execute(
        select(MealLog, Dish).join(Dish, MealLog.dish_id == Dish.id)
        .where(MealLog.household_id == household.id)
        .order_by(MealLog.meal_date.desc(), MealLog.id.desc()).limit(min(limit, 100))
    ).all()
    return [{"id": log.id, "dish": dish.name, "date": log.meal_date, "meal_type": log.meal_type, "feedback": log.feedback} for log, dish in rows]


@router.get("/weekly-plan")
def weekly_plan(start_date: date | None = None, db: Session = Depends(get_db)):
    household = get_household(db)
    return {"start_date": (start_date or date.today()).isoformat(), "days": build_weekly_plan(db, household, start_date)}
