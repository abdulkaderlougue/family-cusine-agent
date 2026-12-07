from fastapi import FastAPI
from app.core.config import settings
from app.api.routes import health, meals, webhook
from app.db.session import Base, engine
from app.db import models  # noqa: F401 - register SQLAlchemy models

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name, version="0.1.0", description="Assistant culinaire familial en français")
app.include_router(health.router)
app.include_router(meals.router)
app.include_router(webhook.router)
