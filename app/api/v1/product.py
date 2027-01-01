from app.schemas.vendor_schema import VendorResponse
from app.services import vendor_service
from uuid import UUID
from fastapi import UploadFile
from app.services import image_service

from fastapi import APIRouter, Depends, Query, status
from typing import Literal
import asyncpg

from app.api.dependencies import get_current_user, get_db
from app.services import product_service
from app.schemas.product_schema import (
    ProductCreateRequest,
    ProductResponse,
    ProductUpdateRequest,
    ProductRatingRequest,
    ProductRatingResponse
)

router = APIRouter(prefix="/products", tags=["Products"])


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
        data: ProductCreateRequest,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await product_service.create_product(
        conn=conn,
        owner_id=current_user["id"],
        data=data,
    )

@router.get("", response_model=list[ProductResponse], status_code=status.HTTP_200_OK)
async def list_products(
        q: str | None = Query(default=None, min_length=1, max_length=100),
        vendor_id: int | None = Query(default=None, ge=1),
        min_price: int | None = Query(default=None, ge=0),
        max_price: int | None = Query(default=None, ge=0),
        in_stock: bool | None = Query(default=None),
        sort_by: Literal[
            "newest",
            "price_asc",
            "price_desc",
            "best_selling",
            "top_rated"
        ] = Query(default="newest"),
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        #conn: asyncpg.Connection = Depends(get_db),
):
    return await product_service.list_public_products(
        #conn=conn,
        q=q,
        vendor_id=vendor_id,
        min_price=min_price,
        max_price=max_price,
        in_stock=in_stock,
        sort_by=sort_by,
        limit=limit,
        offset=offset,
    )

@router.get("/me", response_model=list[ProductResponse], status_code=status.HTTP_200_OK)
async def list_my_products(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await product_service.list_my_products(
        conn=conn,
        owner_id=current_user["id"],
        limit=limit,
        offset=offset,
    )

@router.get("/{product_id}", response_model=ProductResponse, status_code=status.HTTP_200_OK)
async def get_product(
        product_id: int,
        #conn: asyncpg.Connection = Depends(get_db),
):
    return await product_service.get_public_product_by_id(
        #conn=conn,
        product_id=product_id,
    )

@router.patch("/{product_id}", response_model=ProductResponse, status_code=status.HTTP_200_OK)
async def update_product(
        product_id: int,
        data: ProductUpdateRequest,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await product_service.update_product(
        conn=conn,
        product_id=product_id,
        current_user=current_user,
        data=data,
    )

@router.delete("/{product_id}", response_model=ProductResponse, status_code=status.HTTP_200_OK)
async def delete_product(
        product_id: int,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await product_service.delete_product(
        conn=conn,
        product_id=product_id,
        current_user=current_user,
    )

@router.put("/{product_id}/rating", response_model=ProductRatingResponse, status_code=status.HTTP_200_OK)
async def rate_product(
        product_id: int,
        data: ProductRatingRequest,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await product_service.rate_product(
        conn=conn,
        product_id=product_id,
        user_id=current_user["id"],
        data=data,
    )


@router.post("/{product_id}/images", status_code=201)
async def upload_image(product_id: int, file: UploadFile, conn=Depends(get_db),
                       current_user: dict = Depends(get_current_user)) -> list[str]:
    return await image_service.change_gallery(conn, product_id, current_user, file=file)


@router.put("/{product_id}/images/{image_id}/primary")
async def set_primary_image(product_id: int, image_id: UUID, conn=Depends(get_db),
                            current_user: dict = Depends(get_current_user)) -> list[str]:
    return await image_service.change_gallery(conn, product_id, current_user, image_id=image_id)


@router.delete("/{product_id}/images/{image_id}")
async def delete_image(product_id: int, image_id: UUID, conn=Depends(get_db),
                       current_user: dict = Depends(get_current_user)) -> list[str]:
    return await image_service.change_gallery(conn, product_id, current_user, image_id=image_id, delete=True)


@router.get("/{product_id}/vendor", response_model=VendorResponse)
async def get_product_vendor(product_id: int, conn: asyncpg.Connection = Depends(get_db)):
    return await vendor_service.get_product_vendor(conn, product_id)
