from datetime import date, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import Base
from app.db.models import Household, Dish, MealLog
from app.services.recommender import suggest_meals


def make_db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_dinner_prefers_non_rice_when_enough_options():
    db = make_db()
    household = Household(name="Test", dinner_rice_frequency="rare")
    db.add(household)
    db.commit()
    db.refresh(household)
    db.add_all([
        Dish(household_id=household.id, name="Riz sauce", normalized_name="riz sauce", category="riz", cuisine="ivorian", meal_types="dinner", rice_based=True),
        Dish(household_id=household.id, name="Garba", normalized_name="garba", category="attieke", cuisine="ivorian", meal_types="dinner", rice_based=False),
        Dish(household_id=household.id, name="Spaghetti", normalized_name="spaghetti", category="pasta", cuisine="international", meal_types="dinner", rice_based=False),
        Dish(household_id=household.id, name="Foutou", normalized_name="foutou", category="traditional", cuisine="ivorian", meal_types="dinner", rice_based=False),
    ])
    db.commit()
    suggestions = suggest_meals(db, household, "dinner", limit=3)
    assert len(suggestions) == 3
    assert all(not dish.rice_based for dish in suggestions)


def test_recent_meal_is_avoided_when_alternatives_exist():
    db = make_db()
    household = Household(name="Test")
    db.add(household)
    db.commit()
    db.refresh(household)
    dishes = [
        Dish(household_id=household.id, name=name, normalized_name=name.casefold(), category="test", cuisine="ivorian", meal_types="lunch", rice_based=False)
        for name in ["Garba", "Foutou", "Spaghetti", "Alloco"]
    ]
    db.add_all(dishes)
    db.commit()
    db.add(MealLog(household_id=household.id, dish_id=dishes[0].id, meal_date=date.today() - timedelta(days=1), meal_type="lunch"))
    db.commit()
    suggestions = suggest_meals(db, household, "lunch", limit=3)
    assert all(dish.name != "Garba" for dish in suggestions)


def test_accompaniments_are_not_suggested_as_standalone_meals():
    db = make_db()
    household = Household(name="Test")
    db.add(household)
    db.commit()
    db.refresh(household)
    db.add_all([
        Dish(household_id=household.id, name="Alloco", normalized_name="alloco", category="accompagnement", cuisine="ivorian", meal_types="lunch,dinner", rice_based=False),
        Dish(household_id=household.id, name="Garba", normalized_name="garba", category="attieke", cuisine="ivorian", meal_types="lunch,dinner", rice_based=False),
    ])
    db.commit()
    suggestions = suggest_meals(db, household, "dinner", limit=3)
    assert [dish.name for dish in suggestions] == ["Garba"]
