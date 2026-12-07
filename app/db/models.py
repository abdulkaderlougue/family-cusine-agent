from datetime import datetime, date
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Household(Base):
    __tablename__ = "households"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), default="Notre Cuisine")
    language: Mapped[str] = mapped_column(String(8), default="fr")
    currency: Mapped[str] = mapped_column(String(8), default="CAD")
    budget_level: Mapped[str] = mapped_column(String(30), default="moderate")
    dinner_rice_frequency: Mapped[str] = mapped_column(String(30), default="rare")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    members: Mapped[list["Member"]] = relationship(back_populates="household", cascade="all, delete-orphan")
    dishes: Mapped[list["Dish"]] = relationship(back_populates="household", cascade="all, delete-orphan")


class Member(Base):
    __tablename__ = "members"
    __table_args__ = (UniqueConstraint("household_id", "role", name="uq_household_member_role"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    household_id: Mapped[int] = mapped_column(ForeignKey("households.id"), index=True)
    display_name: Mapped[str] = mapped_column(String(80))
    role: Mapped[str] = mapped_column(String(30))  # husband, wife, other
    whatsapp_number: Mapped[str | None] = mapped_column(String(30), nullable=True)

    household: Mapped[Household] = relationship(back_populates="members")


class Dish(Base):
    __tablename__ = "dishes"
    __table_args__ = (UniqueConstraint("household_id", "normalized_name", name="uq_household_dish_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    household_id: Mapped[int] = mapped_column(ForeignKey("households.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    normalized_name: Mapped[str] = mapped_column(String(160), index=True)
    category: Mapped[str] = mapped_column(String(60), default="autre")
    cuisine: Mapped[str] = mapped_column(String(60), default="ivorian")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    meal_types: Mapped[str] = mapped_column(String(30), default="lunch,dinner")
    rice_based: Mapped[bool] = mapped_column(Boolean, default=False)
    frequency: Mapped[str] = mapped_column(String(30), default="regular")  # regular, occasional
    preferred_by: Mapped[str] = mapped_column(String(30), default="family")  # family, husband, wife
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    household: Mapped[Household] = relationship(back_populates="dishes")


class MealLog(Base):
    __tablename__ = "meal_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    household_id: Mapped[int] = mapped_column(ForeignKey("households.id"), index=True)
    dish_id: Mapped[int] = mapped_column(ForeignKey("dishes.id"), index=True)
    meal_date: Mapped[date] = mapped_column(Date, default=date.today)
    meal_type: Mapped[str] = mapped_column(String(20))  # lunch or dinner
    feedback: Mapped[str | None] = mapped_column(String(20), nullable=True)  # loved, liked, disliked
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_by: Mapped[str | None] = mapped_column(String(80), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
