from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_current_user, get_db
from app.repositories import favorite_repo
from app.schemas.product_schema import ProductResponse
from app.services import favorite_service

router = APIRouter(tags=["Favorites"])


@router.get("/favorites", response_model=list[ProductResponse])
async def list_favorites(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
                         conn=Depends(get_db), user: dict = Depends(get_current_user)):
    rows = await favorite_repo.list_favorites(conn, user["id"], limit, offset)
    return [dict(row) for row in rows]


@router.get("/products/{product_id}/likes")
async def count_likes(product_id: int, conn=Depends(get_db)):
    return await favorite_service.favorite_status(conn, product_id)


@router.get("/favorites/{product_id}")
async def favorite_status(product_id: int, conn=Depends(get_db), user: dict = Depends(get_current_user)):
    return await favorite_service.favorite_status(conn, product_id, user["id"])


@router.put("/favorites/{product_id}")
async def add_favorite(product_id: int, conn=Depends(get_db), user: dict = Depends(get_current_user)):
    return await favorite_service.set_favorite(conn, product_id, user["id"], True)


@router.delete("/favorites/{product_id}")
async def remove_favorite(product_id: int, conn=Depends(get_db), user: dict = Depends(get_current_user)):
    return await favorite_service.set_favorite(conn, product_id, user["id"], False)
