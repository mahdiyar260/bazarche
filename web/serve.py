"""Single-service Docker entry point for the API and static storefront."""
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi.staticfiles import StaticFiles

from app.main import app
from app.db.session import db

# Opt in only the requested Render demo. Never seed other deployments by default.
if os.getenv("RENDER_SERVICE_ID") == "srv-dcqdrhvb9u1s73cf57n0":
    original_lifespan = app.router.lifespan_context

    @asynccontextmanager
    async def with_demo(application):
        async with original_lifespan(application) as state:
            try:
                sql = Path(__file__).with_name("demo").joinpath("seed.sql").read_text("utf-8")
                await db.get_pool().execute(sql, timeout=25)
                logging.getLogger("uvicorn.error").info("Bazarche demo batch checked")
            except Exception:
                logging.getLogger("uvicorn.error").exception("Demo batch failed. Serving the existing catalog.")
            yield state

    app.router.lifespan_context = with_demo

app.mount("/", StaticFiles(directory=Path(__file__).with_name("out"), html=True), name="storefront")
