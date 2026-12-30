"""Single-service Docker entry point. Register the storefront after all API routes."""
from pathlib import Path

from fastapi.staticfiles import StaticFiles

from app.main import app

app.mount("/", StaticFiles(directory=Path(__file__).with_name("out"), html=True), name="storefront")
