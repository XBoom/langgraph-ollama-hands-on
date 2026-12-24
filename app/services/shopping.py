"""购物清单服务层：业务逻辑（async），不认识 HTTP。

来源：DEMO 的 `projects/fastapi-mcp-demo/server/crud.py`，从「crud 层」升级为本仓的
service 层约定：
- 只依赖 `AsyncSession` + Pydantic 入参，不 import FastAPI；
- 返回 ORM 对象（由 api 层用 response_model 转成 Pydantic 响应）；
- 找不到时返回 None，由 api 层决定 404（业务层不抛 HTTP 异常）。
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.shopping import ShoppingItem, ShoppingList
from app.schemas.shopping import (
    ShoppingItemCreate,
    ShoppingItemUpdate,
    ShoppingListCreate,
    ShoppingListUpdate,
)


# ── 清单 ──────────────────────────────────────────────────────────────
async def create_shopping_list(
    db: AsyncSession, payload: ShoppingListCreate
) -> ShoppingList:
    row = ShoppingList(**payload.model_dump())
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def list_shopping_lists(
    db: AsyncSession, skip: int = 0, limit: int = 100
) -> list[ShoppingList]:
    result = await db.execute(select(ShoppingList).offset(skip).limit(limit))
    return list(result.scalars().all())


async def get_shopping_list(
    db: AsyncSession, shopping_list_id: int
) -> ShoppingList | None:
    result = await db.execute(
        select(ShoppingList).where(ShoppingList.id == shopping_list_id)
    )
    return result.scalars().first()


async def update_shopping_list(
    db: AsyncSession, shopping_list_id: int, payload: ShoppingListUpdate
) -> ShoppingList | None:
    row = await get_shopping_list(db, shopping_list_id)
    if row is None:
        return None
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    await db.commit()
    await db.refresh(row)
    return row


async def delete_shopping_list(db: AsyncSession, shopping_list_id: int) -> bool:
    row = await get_shopping_list(db, shopping_list_id)
    if row is None:
        return False
    await db.delete(row)
    await db.commit()
    return True


# ── 条目 ──────────────────────────────────────────────────────────────
async def create_shopping_item(
    db: AsyncSession, payload: ShoppingItemCreate
) -> ShoppingItem:
    row = ShoppingItem(**payload.model_dump())
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def list_shopping_items(
    db: AsyncSession,
    shopping_list_id: int | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[ShoppingItem]:
    query = select(ShoppingItem).offset(skip).limit(limit)
    if shopping_list_id is not None:
        query = query.where(ShoppingItem.shopping_list_id == shopping_list_id)
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_shopping_item(db: AsyncSession, item_id: int) -> ShoppingItem | None:
    result = await db.execute(select(ShoppingItem).where(ShoppingItem.id == item_id))
    return result.scalars().first()


async def update_shopping_item(
    db: AsyncSession, item_id: int, payload: ShoppingItemUpdate
) -> ShoppingItem | None:
    row = await get_shopping_item(db, item_id)
    if row is None:
        return None
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    await db.commit()
    await db.refresh(row)
    return row


async def delete_shopping_item(db: AsyncSession, item_id: int) -> bool:
    row = await get_shopping_item(db, item_id)
    if row is None:
        return False
    await db.delete(row)
    await db.commit()
    return True


async def toggle_shopping_item(
    db: AsyncSession, item_id: int
) -> ShoppingItem | None:
    """勾选/取消勾选（DEMO 的 toggle_item_completion）。"""
    row = await get_shopping_item(db, item_id)
    if row is None:
        return None
    row.is_completed = not row.is_completed
    await db.commit()
    await db.refresh(row)
    return row
