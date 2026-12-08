import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings
from app.api.routes import health, meals
from app.db.session import Base, engine
from app.db import models  # noqa: F401 - register SQLAlchemy models
from app.services.whatsapp_poller import poll_whatsapp_agent

logging.basicConfig(level=logging.INFO)

Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    poller_task = None
    if settings.whatsapp_agent_polling_enabled:
        poller_task = asyncio.create_task(poll_whatsapp_agent())

    yield

    if poller_task:
        poller_task.cancel()
        try:
            await poller_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
    description="Assistant culinaire familial en français",
    lifespan=lifespan,
)
app.include_router(health.router)
app.include_router(meals.router)
