"""购物清单 ORM 模型（ShoppingList / ShoppingItem）。

来源：DEMO 的 `projects/fastapi-mcp-demo/server/models.py`，
按本仓分层规范迁到 `app/models/`，并改用 SQLAlchemy 2.0 风格
（`Mapped[...]` + `mapped_column` + `DeclarativeBase`）。
语义与 DEMO 保持一致：一张清单多条目，条目随清单级联删除。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.data.db import Base


class ShoppingList(Base):
    """购物清单。"""

    __tablename__ = "shopping_lists"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now()
    )

    # 与条目的关系：删清单时条目一起删（all, delete-orphan）
    items: Mapped[list["ShoppingItem"]] = relationship(
        "ShoppingItem",
        back_populates="shopping_list",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class ShoppingItem(Base):
    """购物条目（属于某张清单）。"""

    __tablename__ = "shopping_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit: Mapped[str | None] = mapped_column(String(50), default=None)
    notes: Mapped[str | None] = mapped_column(Text, default=None)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now()
    )

    shopping_list_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("shopping_lists.id"), index=True
    )
    shopping_list: Mapped[ShoppingList] = relationship(
        "ShoppingList", back_populates="items"
    )
