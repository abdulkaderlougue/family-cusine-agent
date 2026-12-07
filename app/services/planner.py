from datetime import date, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Dish, Household, MealLog


def build_weekly_plan(db: Session, household: Household, start_date: date | None = None) -> list[dict]:
    start = start_date or date.today()
    all_dishes = list(db.scalars(select(Dish).where(Dish.household_id == household.id, Dish.active.is_(True))))
    history_cutoff = start - timedelta(days=3)
    recent_ids = set(db.scalars(select(MealLog.dish_id).where(
        MealLog.household_id == household.id,
        MealLog.meal_date >= history_cutoff,
    )))

    used_counts: dict[int, int] = {}
    plan: list[dict] = []
    for offset in range(7):
        current_date = start + timedelta(days=offset)
        day = {"date": current_date.isoformat(), "lunch": None, "dinner": None}
        for meal_type in ("lunch", "dinner"):
            eligible = [d for d in all_dishes if meal_type in d.meal_types.split(",") and d.category != "accompagnement"]
            if meal_type == "dinner" and household.dinner_rice_frequency == "rare":
                non_rice = [d for d in eligible if not d.rice_based]
                if non_rice:
                    eligible = non_rice
            # Rotate meals through the week; avoid serving the same dish at lunch and dinner
            # on one day, and penalize recent/weekly repeats rather than forbidding them.
            eligible.sort(key=lambda d: (
                d.id in recent_ids,
                used_counts.get(d.id, 0),
                d.frequency == "occasional",
                d.cuisine != "ivorian",
                d.name.casefold(),
            ))
            chosen = next((d for d in eligible if not (day["lunch"] and day["lunch"]["dish_id"] == d.id)), None)
            if chosen:
                used_counts[chosen.id] = used_counts.get(chosen.id, 0) + 1
                day[meal_type] = {"dish_id": chosen.id, "name": chosen.name, "rice_based": chosen.rice_based}
        plan.append(day)
    return plan
