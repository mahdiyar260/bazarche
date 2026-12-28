
from fastapi import APIRouter, Depends, Query, status
import asyncpg

from app.api.dependencies import get_current_user, get_db
from app.schemas.vendor_schema import (
    VendorCreateRequest,
    VendorResponse,
    VendorUpdateRequest, VendorDeleteRequest, VendorOwnerResponse,
)
from app.services import vendor_service

router = APIRouter(prefix="/vendors", tags=["Vendors"])


@router.post("", response_model=VendorOwnerResponse, status_code=status.HTTP_201_CREATED)
async def create_vendor(
        data: VendorCreateRequest,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await vendor_service.create_vendor(
        conn=conn,
        owner_id=current_user["id"],
        data=data,
    )

@router.get("", response_model=list[VendorResponse], status_code=status.HTTP_200_OK)
async def list_vendors(
        q: str | None = Query(default=None, max_length=150),
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        #conn: asyncpg.Connection = Depends(get_db),
):
    return await vendor_service.list_active_vendors(
        #conn=conn,
        q=q,
        limit=limit,
        offset=offset,
    )

@router.get("/me", response_model=VendorOwnerResponse, status_code=status.HTTP_200_OK)
async def get_my_vendor(
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await vendor_service.get_my_vendor(
        conn=conn,
        owner_id=current_user["id"],
    )

@router.get("/{slug}", response_model=VendorResponse, status_code=status.HTTP_200_OK)
async def get_vendor(
        slug: str,
        #conn: asyncpg.Connection = Depends(get_db),
):
    return await vendor_service.get_vendor_by_slug(
        #conn=conn,
        slug=slug,
    )

@router.patch("/{vendor_id}", response_model=VendorOwnerResponse, status_code=status.HTTP_200_OK)
async def update_vendor(
        vendor_id: int,
        data: VendorUpdateRequest,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await vendor_service.update_vendor(
        conn=conn,
        vendor_id=vendor_id,
        current_user=current_user,
        data=data,
    )

@router.delete("/{vendor_id}", response_model=VendorOwnerResponse, status_code=status.HTTP_200_OK)
async def delete_vendor(
        vendor_id: int,
        data: VendorDeleteRequest,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await vendor_service.delete_vendor(
        conn=conn,
        vendor_id=vendor_id,
        current_user=current_user,
        password=data.password,
    )