"""购物清单的 Pydantic v2 请求/响应模型。

来源：DEMO 的 `projects/fastapi-mcp-demo/server/schemas.py`，
按本仓风格改成 Pydantic v2（`model_config = ConfigDict(from_attributes=True)`，
不再用 v1 的 `class Config`）。
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ShoppingListBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="清单名称")
    description: str | None = Field(None, description="清单描述（可选）")


class ShoppingListCreate(ShoppingListBase):
    """创建清单。"""


class ShoppingListUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None


class ShoppingListResponse(ShoppingListBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class ShoppingItemBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="条目名称")
    quantity: int = Field(1, ge=1, description="数量")
    unit: str | None = Field(None, max_length=50, description="单位，如 kg / pieces")
    notes: str | None = Field(None, description="备注")
    is_completed: bool = Field(False, description="是否已购买")


class ShoppingItemCreate(ShoppingItemBase):
    shopping_list_id: int = Field(..., description="所属清单 id")


class ShoppingItemUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    quantity: int | None = Field(None, ge=1)
    unit: str | None = Field(None, max_length=50)
    notes: str | None = None
    is_completed: bool | None = None


class ShoppingItemResponse(ShoppingItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shopping_list_id: int
    created_at: datetime
    updated_at: datetime


class ShoppingListWithItems(ShoppingListResponse):
    """带条目的清单（GET /shopping-lists/{id}）。"""

    items: list[ShoppingItemResponse] = Field(default_factory=list)
