
from datetime import date

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import Base
from app.db.models import Dish, Household, MealLog
from app.schemas import DishCreate
from app.services.catalog import add_dish


def make_db(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(engine)

    factory = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False
    )

    with factory() as db:
        household = Household(
            name="Test",
            language="fr",
            dinner_rice_frequency="rare"
        )

        db.add(household)
        db.commit()
        db.refresh(household)

        add_dish(
            db,
            household,
            DishCreate(
                name="Foutou banane",
                meal_types=["lunch", "dinner"]
            )
        )

        household_id = household.id

    monkeypatch.setattr(
        "app.services.ai_tools.SessionLocal",
        factory
    )

    return factory, household_id


def test_add_dish_tool_adds_to_catalog(monkeypatch):
    factory, household_id = make_db(monkeypatch)

    from app.services.ai_tools import execute_assistant_tool

    result = execute_assistant_tool(
        "add_dish",
        {"name": "Sauce feuille"}
    )

    assert result["ok"] is True

    with factory() as db:
        dish = db.scalar(
            select(Dish).where(
                Dish.household_id == household_id,
                Dish.name == "Sauce feuille"
            )
        )

        assert dish is not None


def test_record_meal_tool_records_existing_dish(monkeypatch):
    factory, household_id = make_db(monkeypatch)

    from app.services.ai_tools import execute_assistant_tool

    result = execute_assistant_tool(
        "record_meal",
        {
            "dish_name": "Foutou banane",
            "meal_type": "dinner"
        }
    )

    assert result["ok"] is True

    with factory() as db:
        log = db.scalar(
            select(MealLog).where(
                MealLog.household_id == household_id
            )
        )

        assert log.meal_type == "dinner"
        assert log.meal_date == date.today()


def test_record_unknown_dish_does_not_create_it(monkeypatch):
    factory, household_id = make_db(monkeypatch)

    from app.services.ai_tools import execute_assistant_tool

    result = execute_assistant_tool(
        "record_meal",
        {
            "dish_name": "Plat inconnu",
            "meal_type": "lunch"
        }
    )

    assert result["ok"] is False
    assert result["not_found"] is True

    with factory() as db:
        dish = db.scalar(
            select(Dish).where(
                Dish.household_id == household_id,
                Dish.name == "Plat inconnu"
            )
        )

        assert dish is None
