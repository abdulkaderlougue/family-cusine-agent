from datetime import date, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Dish, Household, MealLog


def suggest_meals(db: Session, household: Household, meal_type: str, limit: int = 3) -> list[Dish]:
    if meal_type not in {"lunch", "dinner"}:
        raise ValueError("meal_type doit être 'lunch' ou 'dinner'.")

    dishes = list(db.scalars(select(Dish).where(Dish.household_id == household.id, Dish.active.is_(True))))
    eligible = [
        dish for dish in dishes
        if meal_type in dish.meal_types.split(",") and dish.category != "accompagnement"
    ]

    # Respect the household's default: rice is uncommon at dinner.
    if meal_type == "dinner" and household.dinner_rice_frequency == "rare":
        non_rice = [dish for dish in eligible if not dish.rice_based]
        if len(non_rice) >= limit:
            eligible = non_rice

    # Avoid recommending dishes eaten during the last 3 days when alternatives exist.
    cutoff = date.today() - timedelta(days=3)
    recent_ids = set(db.scalars(
        select(MealLog.dish_id).where(
            MealLog.household_id == household.id,
            MealLog.meal_date >= cutoff,
        )
    ))
    fresh = [dish for dish in eligible if dish.id not in recent_ids]
    if len(fresh) >= limit:
        eligible = fresh

    # Regular dishes before occasional dishes; stable alphabetical order for predictability.
    eligible.sort(key=lambda dish: (dish.frequency == "occasional", dish.name.casefold()))
    return eligible[:limit]
