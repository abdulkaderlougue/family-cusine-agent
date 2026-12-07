from datetime import date
from sqlalchemy import select

from app.core.config import settings
from app.db.models import Household, Dish
from app.db.session import SessionLocal
from app.services.assistant import generate_reply
from app.services.planner import build_weekly_plan
from app.services.recommender import suggest_meals


def _format_suggestions(db, household: Household, meal_type: str) -> str:
    dishes = suggest_meals(db, household, meal_type, limit=3)
    label = "déjeuner" if meal_type == "lunch" else "dîner"
    if not dishes:
        return f"Je n'ai pas encore assez de plats enregistrés pour proposer un {label}. Ajoutons quelques plats à notre catalogue !"
    lines = [f"*Pour le {label} :*"]
    lines.extend(f"{index}. {dish.name}" for index, dish in enumerate(dishes, start=1))
    if meal_type == "dinner":
        lines.append("\nJe privilégie les repas sans riz pour le dîner. 😊")
    return "\n".join(lines)


def handle_message(message: str) -> str:
    text = message.strip().casefold()
    with SessionLocal() as db:
        household = db.scalar(select(Household).order_by(Household.id))
        if not household:
            return "Le foyer n'est pas encore initialisé. Lancez d'abord `python -m app.seed`."

        if any(term in text for term in ["quoi cuisiner", "quoi manger", "qu'est-ce qu'on mange", "que cuisiner", "repas aujourd'hui"]):
            return "Voici quelques idées pour aujourd'hui ! 😊\n\n" + _format_suggestions(db, household, "lunch") + "\n\n" + _format_suggestions(db, household, "dinner")

        if any(term in text for term in ["menu de la semaine", "planifie la semaine", "planifier la semaine", "menu hebdomadaire"]):
            days = build_weekly_plan(db, household)
            names = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
            lines = ["Voici une proposition de menu pour les sept prochains jours : 😊"]
            for index, day in enumerate(days):
                lunch = day["lunch"]["name"] if day["lunch"] else "À définir"
                dinner = day["dinner"]["name"] if day["dinner"] else "À définir"
                lines.append(f"\n*{names[(date.fromisoformat(day['date']).weekday())]}*\nDéjeuner : {lunch}\nDîner : {dinner}")
            lines.append("\nCe menu est une proposition : vous pouvez me demander de remplacer n'importe quel plat.")
            return "\n".join(lines)

        if any(term in text for term in ["liste des plats", "nos plats", "catalogue", "plats enregistrés"]):
            dishes = list(db.scalars(select(Dish).where(Dish.household_id == household.id, Dish.active.is_(True)).order_by(Dish.name)))
            if not dishes:
                return "Notre catalogue est encore vide. Ajoutons vos plats préférés !"
            return "Voici les plats actuellement enregistrés :\n" + "\n".join(f"• {dish.name}" for dish in dishes)

    return generate_reply(message)
