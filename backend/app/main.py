import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routes import admin, ask, classes, practice, questions
from app.services.worker import stop_workers

logging.basicConfig(level=logging.INFO)
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    stop_workers()


app = FastAPI(title="ADITI API", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (ask, questions, admin, practice, classes):
    app.include_router(module.router, prefix="/api")


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "aditi-backend", "ai": settings.ai_ready}
