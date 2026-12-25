"""数据层基础设施：async engine + sessionmaker + ORM Base。

要点：
- SQLAlchemy 2.0 声明式（`DeclarativeBase`），async 驱动用 aiosqlite。
- 库文件放在**独立数据目录**（默认 `<repo>/data/shopping.db`），路径来自
  `settings.shopping_db_path`；`data/*.db` 已在 .gitignore 中，不进版本库。
- 用 NullPool：SQLite 本地文件 + 多事件循环（uvicorn / TestClient / 脚本）复用同一个
  Database 实例时，避免连接池跨 loop 复用导致 "attached to a different loop"。
- 建表策略：lifespan 里 `Base.metadata.create_all`（见 app/main.py）。
  暂不引入 alembic 迁移体系，取舍见 docs/待办.md。

层次：`app/models/*` 依赖本模块的 `Base`；`app/services/*` 只拿 `AsyncSession`，
不直接碰 engine。本模块不认识 HTTP。
"""

from __future__ import annotations

from pathlib import Path
from typing import AsyncIterator

from fastapi import Request
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool


class Base(DeclarativeBase):
    """所有 ORM 模型的基类（购物清单等业务表都挂在这里）。"""


def build_url(path: Path | str) -> str:
    """把库文件路径转成 SQLAlchemy async URL（SQLite + aiosqlite）。"""
    return f"sqlite+aiosqlite:///{Path(path)}"


class Database:
    """一组 async engine + sessionmaker，按库文件路径创建。

    每个 FastAPI app 实例持有一个 Database（挂在 `app.state.database`），
    测试可以给每个 app 单独的临时库文件，互不干扰。
    """

    def __init__(self, url: str, path: Path | None = None) -> None:
        self.url = url
        self.path = path
        self.engine: AsyncEngine = create_async_engine(
            url,
            echo=False,
            poolclass=NullPool,
        )
        self.sessionmaker: async_sessionmaker[AsyncSession] = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            autoflush=False,
            expire_on_commit=False,
        )

    @classmethod
    def from_path(cls, path: Path | str) -> "Database":
        p = Path(path)
        return cls(build_url(p), path=p)

    async def create_all(self) -> None:
        """建表（幂等）。模型必须先 import 才会注册进 metadata。"""
        from app.models import shopping  # noqa: F401  (注册 ORM 模型)

        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def dispose(self) -> None:
        await self.engine.dispose()


_default_db: Database | None = None


def get_database() -> Database:
    """进程级默认库（路径取自 settings）。

    正常路径下 app.state.database 优先（每个 app 一个库）；这里只是兜底，
    例如脚本直接调用 service 层时。
    """
    global _default_db
    if _default_db is None:
        from app.core.config import get_settings

        _default_db = Database.from_path(get_settings().shopping_db_path)
    return _default_db


def set_database(db: Database | None) -> None:
    """替换/清空进程级默认库（测试与装配用）。"""
    global _default_db
    _default_db = db


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    """FastAPI 依赖：yield 一个 AsyncSession，出错回滚。

    优先用 `request.app.state.database`（lifespan 里装配好的那个），
    没有时退回进程级默认库。
    """
    db: Database = getattr(request.app.state, "database", None) or get_database()
    async with db.sessionmaker() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
