from sqlalchemy import select
from app.core.config import settings
from app.db.session import Base, SessionLocal, engine
from app.db.models import Household, Member
from app.schemas import DishCreate
from app.services.catalog import add_dish
from app.db import models  # noqa: F401

SEED_DISHES = [
    DishCreate(name="Garba (attiéké au thon grillé)", category="attieke", cuisine="ivorian", meal_types=["lunch", "dinner"], rice_based=False),
    DishCreate(name="Attiéké au poisson braisé ou grillé", category="attieke", cuisine="ivorian", meal_types=["lunch", "dinner"], rice_based=False),
    DishCreate(name="Attiéké poisson fumé (APF)", category="attieke", cuisine="ivorian", meal_types=["lunch", "dinner"], rice_based=False),
    DishCreate(name="Foutou banane", category="plat_traditionnel", cuisine="ivorian", meal_types=["lunch", "dinner"], rice_based=False),
    DishCreate(name="Igname au ragoût", category="plat_traditionnel", cuisine="ivorian", meal_types=["lunch", "dinner"], rice_based=False),
    DishCreate(name="Alloco", category="accompagnement", cuisine="ivorian", meal_types=["lunch", "dinner"], rice_based=False),
    DishCreate(name="Spaghetti", category="plat_rapide", cuisine="international", meal_types=["lunch", "dinner"], rice_based=False),
    DishCreate(name="Petits pois verts", category="accompagnement", cuisine="international", meal_types=["lunch", "dinner"], rice_based=False),
    DishCreate(name="Haricots rouges avec pain arabe", category="plat_complet", cuisine="middle_eastern_inspired", meal_types=["lunch", "dinner"], rice_based=False, preferred_by="husband"),
    DishCreate(name="Shawarma", category="sandwich", cuisine="middle_eastern", meal_types=["lunch", "dinner"], rice_based=False, frequency="occasional"),
    DishCreate(name="Riz avec sauce (à préciser)", category="riz_sauce", cuisine="ivorian", meal_types=["lunch"], rice_based=True, description="Entrée provisoire : les différentes sauces seront ajoutées séparément."),
]


def run_seed():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        household = db.scalar(select(Household).order_by(Household.id))
        if not household:
            household = Household(
                name=settings.default_household_name,
                language="fr",
                currency="CAD",
                budget_level="moderate",
                dinner_rice_frequency="rare",
            )
            db.add(household)
            db.commit()
            db.refresh(household)

        existing_roles = {member.role for member in db.scalars(select(Member).where(Member.household_id == household.id))}
        for role, label in [("husband", "Mari"), ("wife", "Épouse")]:
            if role not in existing_roles:
                db.add(Member(household_id=household.id, display_name=label, role=role))
        db.commit()

        for dish in SEED_DISHES:
            add_dish(db, household, dish)
        print(f"Foyer initialisé : {household.name}. {len(SEED_DISHES)} plats ajoutés ou actualisés.")


if __name__ == "__main__":
    run_seed()
