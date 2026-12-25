"""购物清单路由（REST）。

来源：DEMO 的 `projects/fastapi-mcp-demo/server/main.py`，迁到本仓 `app/api/v1/`：
- 路径语义与 DEMO 一致（`/shopping-lists/`、`/shopping-items/`），
  只是统一挂在本仓的 `api_prefix`（默认 `/api/v1`）下；
- 每个路由显式给 `operation_id`（与 DEMO 同名）—— fastapi-mcp 用 operationId 当
  工具名，Agent 才能拿到 `create_shopping_list` 这类工具。
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.data.db import get_db
from app.schemas.shopping import (
    ShoppingItemCreate,
    ShoppingItemResponse,
    ShoppingItemUpdate,
    ShoppingListCreate,
    ShoppingListResponse,
    ShoppingListUpdate,
    ShoppingListWithItems,
)
from app.services import shopping as service

router = APIRouter()

DbSession = Annotated[AsyncSession, Depends(get_db)]


# ── 清单 ──────────────────────────────────────────────────────────────
@router.post(
    "/shopping-lists/",
    response_model=ShoppingListResponse,
    operation_id="create_shopping_list",
    summary="Create a new shopping list",
)
async def create_list(payload: ShoppingListCreate, db: DbSession) -> ShoppingListResponse:
    """创建购物清单。"""
    return await service.create_shopping_list(db, payload)


@router.get(
    "/shopping-lists/",
    response_model=list[ShoppingListResponse],
    operation_id="get_shopping_lists",
    summary="Get all shopping lists",
)
async def read_lists(
    db: DbSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
) -> list[ShoppingListResponse]:
    """列出购物清单（分页）。"""
    return await service.list_shopping_lists(db, skip=skip, limit=limit)


@router.get(
    "/shopping-lists/{shopping_list_id}",
    response_model=ShoppingListWithItems,
    operation_id="get_shopping_list",
    summary="Get a specific shopping list with items",
)
async def read_list(shopping_list_id: int, db: DbSession) -> ShoppingListWithItems:
    """按 id 取清单（含条目）。"""
    row = await service.get_shopping_list(db, shopping_list_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Shopping list not found")
    return row


@router.put(
    "/shopping-lists/{shopping_list_id}",
    response_model=ShoppingListResponse,
    operation_id="update_shopping_list",
    summary="Update a shopping list",
)
async def update_list(
    shopping_list_id: int, payload: ShoppingListUpdate, db: DbSession
) -> ShoppingListResponse:
    """改清单名/描述。"""
    row = await service.update_shopping_list(db, shopping_list_id, payload)
    if row is None:
        raise HTTPException(status_code=404, detail="Shopping list not found")
    return row


@router.delete(
    "/shopping-lists/{shopping_list_id}",
    operation_id="delete_shopping_list",
    summary="Delete a shopping list",
)
async def delete_list(shopping_list_id: int, db: DbSession) -> dict[str, str]:
    """删清单（条目随清单级联删除）。"""
    ok = await service.delete_shopping_list(db, shopping_list_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Shopping list not found")
    return {"message": "Shopping list deleted successfully"}


# ── 条目 ──────────────────────────────────────────────────────────────
@router.post(
    "/shopping-items/",
    response_model=ShoppingItemResponse,
    operation_id="create_shopping_item",
    summary="Add an item to a shopping list",
)
async def create_item(payload: ShoppingItemCreate, db: DbSession) -> ShoppingItemResponse:
    """往清单里加条目。"""
    parent = await service.get_shopping_list(db, payload.shopping_list_id)
    if parent is None:
        raise HTTPException(status_code=404, detail="Shopping list not found")
    return await service.create_shopping_item(db, payload)


@router.get(
    "/shopping-items/",
    response_model=list[ShoppingItemResponse],
    operation_id="get_shopping_items",
    summary="Get all shopping items",
)
async def read_items(
    db: DbSession,
    shopping_list_id: int | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
) -> list[ShoppingItemResponse]:
    """列出条目（可按清单过滤）。"""
    return await service.list_shopping_items(
        db, shopping_list_id=shopping_list_id, skip=skip, limit=limit
    )


@router.get(
    "/shopping-items/{item_id}",
    response_model=ShoppingItemResponse,
    operation_id="get_shopping_item",
    summary="Get a specific shopping item",
)
async def read_item(item_id: int, db: DbSession) -> ShoppingItemResponse:
    """按 id 取条目。"""
    row = await service.get_shopping_item(db, item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Shopping item not found")
    return row


@router.put(
    "/shopping-items/{item_id}",
    response_model=ShoppingItemResponse,
    operation_id="update_shopping_item",
    summary="Update a shopping item",
)
async def update_item(
    item_id: int, payload: ShoppingItemUpdate, db: DbSession
) -> ShoppingItemResponse:
    """改条目（数量/单位/备注/勾选状态）。"""
    row = await service.update_shopping_item(db, item_id, payload)
    if row is None:
        raise HTTPException(status_code=404, detail="Shopping item not found")
    return row


@router.delete(
    "/shopping-items/{item_id}",
    operation_id="delete_shopping_item",
    summary="Delete a shopping item",
)
async def delete_item(item_id: int, db: DbSession) -> dict[str, str]:
    """删条目。"""
    ok = await service.delete_shopping_item(db, item_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Shopping item not found")
    return {"message": "Shopping item deleted successfully"}


@router.patch(
    "/shopping-items/{item_id}/toggle",
    response_model=ShoppingItemResponse,
    operation_id="toggle_item_completion",
    summary="Toggle item completion status",
)
async def toggle_completion(item_id: int, db: DbSession) -> ShoppingItemResponse:
    """勾选 / 取消勾选条目。"""
    row = await service.toggle_shopping_item(db, item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Shopping item not found")
    return row
