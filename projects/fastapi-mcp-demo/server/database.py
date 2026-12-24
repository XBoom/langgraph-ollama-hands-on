import os
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.ext.declarative import declarative_base

load_dotenv()

# 数据库 URL —— 开发环境默认使用 SQLite
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./shopping_list.db")

# 创建引擎
async_engine = create_async_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
    pool_size=20,
    pool_recycle=3600,
)

# 创建 SessionLocal 类
AsyncSessionLocal = async_sessionmaker(bind=async_engine, autocommit=False, autoflush=False, expire_on_commit=False)

# 创建 Base 类
Base = declarative_base()

# 获取数据库会话的依赖项
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
