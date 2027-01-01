import logging
from io import BytesIO
from uuid import UUID, uuid4

import asyncpg
from fastapi import UploadFile
from PIL import Image, ImageOps
from starlette.concurrency import run_in_threadpool

from app.core.cache import get_cache
from app.core.config import get_settings
from app.core.exceptions import AppException, NotFoundError
from app.core.permissions import ensure_owner_or_admin
from app.repositories import product_repo
from app.services.product_service import ProductCachePolicy

MAX_BYTES = 5 * 1024 * 1024


def encode_image(data: bytes) -> bytes:
    try:
        with Image.open(BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as image:
            if image.width * image.height > 16000000 or getattr(image, "is_animated", False):
                raise ValueError()
            photo = ImageOps.exif_transpose(image)
            photo.thumbnail((1800, 1800))
            output = BytesIO()
            photo.save(output, format="WEBP", quality=86)
            return output.getvalue()
    except (ValueError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise AppException("Invalid image", "INVALID_IMAGE", 422) from exc


def save_image(name: str, data: bytes):
    directory = get_settings().UPLOAD_DIR
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / name).open("xb") as file:
        file.write(data)


def remove_image(name: str):
    try:
        (get_settings().UPLOAD_DIR / name).unlink(missing_ok=True)
    except OSError:
        logging.exception("Failed to unlink image %s", name)


async def change_gallery(
        conn: asyncpg.Connection, product_id: int, user: dict,
        file: UploadFile | None = None, image_id: UUID | None = None, delete: bool = False
) -> list[str]:
    name = f"{image_id or uuid4()}.webp"
    path = f"/uploads/products/{name}"
    saved = False
    try:
        async with conn.transaction():
            owner = await product_repo.lock_gallery(conn, product_id)
            if owner is None:
                raise NotFoundError()
            ensure_owner_or_admin(user, owner)
            images = await product_repo.list_images(conn, product_id)
            if file:
                data = await file.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise AppException("File too large", "IMAGE_TOO_LARGE", 413)
                encoded = await run_in_threadpool(encode_image, data)
                await run_in_threadpool(save_image, name, encoded)
                saved = True
                await product_repo.add_image(conn, product_id, path, not images)
            elif path not in images:
                raise NotFoundError()
            elif delete:
                await product_repo.delete_image(conn, product_id, path)
                if images[0] == path and len(images) > 1:
                    await product_repo.set_cover(conn, product_id, images[1])
            else:
                await product_repo.set_cover(conn, product_id, path)
            result = await product_repo.list_images(conn, product_id)
    except Exception:
        if saved:
            remove_image(name)
        raise

    if delete:
        remove_image(name)
    cache = get_cache()
    await cache.delete_keys(f"product:detail:{product_id}")
    await cache.bump_namespace_version(ProductCachePolicy.LIST_NAMESPACE)
    return result
