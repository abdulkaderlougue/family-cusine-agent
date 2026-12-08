
"""Safe, application-owned actions exposed to the Anthropic assistant."""

from datetime import date

from sqlalchemy import select

from app.db.models import Dish, Household, MealLog
from app.db.session import SessionLocal
from app.schemas import DishCreate
from app.services.catalog import (
    add_dish,
    normalize_name,
    serialize_dish,
)
from app.services.planner import build_weekly_plan
from app.services.recommender import suggest_meals


def _household(db):
    """Return the first configured household."""
    return db.scalar(
        select(Household).order_by(Household.id)
    )


def _suggest_meals(db, household, meal_type: str) -> dict:
    dishes = suggest_meals(
        db,
        household,
        meal_type,
        limit=3
    )

    label = "déjeuner" if meal_type == "lunch" else "dîner"

    return {
        "meal_type": meal_type,
        "meal_label": label,
        "suggestions": [
            serialize_dish(dish) for dish in dishes
        ],
        "note": (
            "Le riz est peu fréquent au dîner ; les suggestions du soir "
            "le privilégient donc rarement."
        ),
    }


def execute_assistant_tool(name: str, arguments: dict) -> dict:
    """Execute one allow-listed tool. The model never receives direct DB access."""

    with SessionLocal() as db:
        household = _household(db)

        if not household:
            return {
                "ok": False,
                "message": (
                    "Le foyer n'est pas initialisé. "
                    "Lancez python -m app.seed."
                )
            }

        # 1. Meal suggestions
        if name == "get_meal_suggestions":
            meal_type = arguments["meal_type"]

            return {
                "ok": True,
                **_suggest_meals(db, household, meal_type)
            }

        # 2. Weekly meal plan
        if name == "get_weekly_plan":
            days = build_weekly_plan(db, household)

            return {
                "ok": True,
                "days": days
            }

        # 3. List available dishes
        if name == "list_dishes":
            dishes = db.scalars(
                select(Dish).where(
                    Dish.household_id == household.id,
                    Dish.active.is_(True)
                ).order_by(Dish.name)
            )

            return {
                "ok": True,
                "dishes": [
                    serialize_dish(dish) for dish in dishes
                ]
            }

        # 4. Add a dish to the catalogue
        if name == "add_dish":
            payload = DishCreate(**arguments)

            dish = add_dish(
                db,
                household,
                payload
            )

            return {
                "ok": True,
                "dish": serialize_dish(dish),
                "message": (
                    f"{dish.name} est maintenant dans le catalogue."
                )
            }

        # 5. Record a meal that was actually eaten
        if name == "record_meal":
            dish_name = arguments["dish_name"].strip()
            normalized = normalize_name(dish_name)

            dish = db.scalar(
                select(Dish).where(
                    Dish.household_id == household.id,
                    Dish.normalized_name == normalized,
                    Dish.active.is_(True),
                )
            )

            if not dish:
                return {
                    "ok": False,
                    "not_found": True,
                    "dish_name": dish_name,
                    "message": (
                        "Ce plat n'est pas dans la catalogue. "
                        "Demandez si la famille souhaite l'ajouter "
                        "avant de l'enregistrer."
                    )
                }

            meal_type = arguments["meal_type"]

            meal_date = (
                date.fromisoformat(arguments["meal_date"])
                if arguments.get("meal_date")
                else date.today()
            )

            feedback = arguments.get("feedback")

            log = MealLog(
                household_id=household.id,
                dish_id=dish.id,
                meal_date=meal_date,
                meal_type=meal_type,
                feedback=feedback,
                notes=arguments.get("notes"),
                recorded_by=arguments.get("recorded_by"),
            )

            db.add(log)
            db.commit()

            meal_label = (
                "déjeuner" if meal_type == "lunch" else "dîner"
            )

            return {
                "ok": True,
                "dish": dish.name,
                "meal_date": meal_date.isoformat(),
                "meal_type": meal_type,
                "feedback": feedback,
                "message": (
                    f"{dish.name} a été enregistré pour le "
                    f"{meal_label} du {meal_date.isoformat()}."
                )
            }

        # 6. Record feedback for the latest recorded meal
        if name == "record_latest_feedback":
            feedback = arguments["feedback"]

            log = db.scalar(
                select(MealLog).where(
                    MealLog.household_id == household.id
                ).order_by(
                    MealLog.meal_date.desc(),
                    MealLog.id.desc()
                ).limit(1)
            )

            if not log:
                return {
                    "ok": False,
                    "message": (
                        "Aucun repas n'est encore enregistré. "
                        "Quel repas souhaitez-vous évaluer ?"
                    )
                }

            log.feedback = feedback
            db.commit()

            dish = db.get(Dish, log.dish_id)

            return {
                "ok": True,
                "dish": dish.name if dish else "ce repas",
                "feedback": feedback
            }

        # 7. Retrieve meal history
        if name == "get_meal_history":
            limit = min(
                max(int(arguments.get("limit", 10)), 1),
                30
            )

            rows = db.execute(
                select(MealLog, Dish)
                .join(Dish, MealLog.dish_id == Dish.id)
                .where(
                    MealLog.household_id == household.id
                )
                .order_by(
                    MealLog.meal_date.desc(),
                    MealLog.id.desc()
                )
                .limit(limit)
            ).all()

            return {
                "ok": True,
                "history": [
                    {
                        "dish": dish.name,
                        "date": log.meal_date.isoformat(),
                        "meal_type": log.meal_type,
                        "feedback": log.feedback
                    }
                    for log, dish in rows
                ]
            }

    return {
        "ok": False,
        "message": f"Outil inconnu : {name}"
    }
