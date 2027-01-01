from app.api.v1.favorite import router as favorite_router
from fastapi.staticfiles import StaticFiles

from contextlib import asynccontextmanager
from fastapi.responses import JSONResponse
from app.core.config import get_settings
from fastapi import FastAPI, Request

from app.core.redis_client import get_redis_client
from app.core.exceptions import AppException
from app.db.migrations import run_migrations
from app.db.session import db

from app.api.v1.auth import router as auth_router
from app.api.v1.user import router as user_router
from app.api.v1.vendor import router as vendor_router
from app.api.v1.product import router as product_router
from app.api.v1.wallet import router as wallet_router
from app.api.v1.cart import router as cart_router
from app.api.v1.order import router as order_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.connect()
    await run_migrations()

    if get_settings().CACHE_ENABLED:
        await get_redis_client().connect()

    yield

    await get_redis_client().disconnect()
    await db.disconnect()

app = FastAPI(
    title=get_settings().APP_NAME,
    debug=get_settings().DEBUG,
    lifespan=lifespan,
)

@app.exception_handler(AppException)
async def exception_handler(
        request: Request,
        exc: AppException
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.code,
            "message": exc.message,
            "path": request.url.path,
        }
    )

@app.get("/health", tags=["Health"])
async def health():
    redis_status = "disabled"
    if get_settings().CACHE_ENABLED:
        client = get_redis_client().get_client()
        if client is None:
            redis_status = "down"
        else:
            try:
                await client.ping()
                redis_status = "ok"
            except Exception:
                redis_status = "down"
    return {"status": "ok", "redis": redis_status}

app.include_router(auth_router, prefix="/api/v1")
app.include_router(user_router, prefix="/api/v1")
app.include_router(vendor_router, prefix="/api/v1")
app.include_router(product_router, prefix="/api/v1")
app.include_router(favorite_router, prefix="/api/v1")
app.include_router(wallet_router, prefix="/api/v1")
app.include_router(cart_router, prefix="/api/v1")
app.include_router(order_router, prefix="/api/v1")

get_settings().UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads/products", StaticFiles(directory=get_settings().UPLOAD_DIR), name="products")
