"""各测试模块共用的 pytest fixture。"""

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from tests.fakes import AlwaysToolLLM, FakeLLM


@pytest.fixture
def fake_llm():
    return FakeLLM()


@pytest.fixture
def llm_that_always_calls_tool():
    return AlwaysToolLLM()


@pytest.fixture
def shopping_client(tmp_path):
    """带临时 SQLite 库的 APP（TestClient）。

    - 不读本地 .env（`_env_file=None`），避免开发者本机配置干扰；
    - 库文件落在 tmp_path，不碰仓库里的 data/shopping.db；
    - 用 `with` 进入上下文 → 触发 lifespan（建表）。
    """
    settings = Settings(_env_file=None, shopping_db_path=tmp_path / "shopping.db")
    app = create_app(settings)
    with TestClient(app) as client:
        yield client
