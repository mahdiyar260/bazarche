
from contextlib import asynccontextmanager
from app.core.config import get_settings
from fastapi import FastAPI

from app.db.session import db
from app.api.v1.auth import router as auth_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.connect()
    yield
    await db.disconnect()

app = FastAPI(
    title=get_settings().APP_NAME,
    debug=get_settings().DEBUG,
    lifespan=lifespan,
)

@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}

app.include_router(auth_router, prefix="/api/v1")
