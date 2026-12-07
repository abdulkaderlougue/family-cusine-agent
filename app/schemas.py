from datetime import date
from pydantic import BaseModel, Field


class DishCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    category: str = "autre"
    cuisine: str = "ivorian"
    meal_types: list[str] = ["lunch", "dinner"]
    rice_based: bool = False
    frequency: str = "regular"
    preferred_by: str = "family"
    description: str | None = None


class DishRead(BaseModel):
    id: int
    name: str
    category: str
    cuisine: str
    meal_types: list[str]
    rice_based: bool
    frequency: str
    preferred_by: str


class MealRecordCreate(BaseModel):
    dish_id: int
    meal_date: date = Field(default_factory=date.today)
    meal_type: str
    feedback: str | None = None
    notes: str | None = None
    recorded_by: str | None = None


class MealSuggestion(BaseModel):
    meal_type: str
    suggestions: list[DishRead]
    recommendation_note: str
