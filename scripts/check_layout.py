#!/usr/bin/env python3
"""布局门禁：标准 FastAPI `app/` 分层 + 旧 `agent/` 仅允许兼容 shim。

用法：
    poetry run python scripts/check_layout.py
退出码 0=通过，1=违例。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
AGENT = ROOT / "agent"

# 显式豁免目录（不纳入本仓布局门禁）：
# projects/ —— 第三方项目快照，用 git subtree 从 langgraph-fastapi-mcp-server-demo
# 引入（projects/fastapi-mcp-demo/），自带 pyproject.toml / uv.lock 与自己的分层，
# 本仓的 app/ 规则不适用于它，也不得改写其目录结构。
# 注意：只豁免目录位置，不豁免 app/ 与 agent/ 的任何规则。
EXEMPT_ROOT_DIRS = {"projects"}

# app/ 一层子目录（标准分层）
ALLOWED_APP_DIRS = {
    "__pycache__",
    "api",
    "core",
    "schemas",
    "services",
    "data",
    "models",
    "agents",
    "mcp",
    "cli",
    "eval",
}

ALLOWED_APP_ROOT_FILES = {
    "__init__.py",
    "main.py",
}

# agent/ 仅兼容 shim（禁止再长业务）
ALLOWED_AGENT_ROOT_FILES = {
    "__init__.py",
    "__main__.py",
    "demo.py",
    "eval.py",
    "eval_run.py",
    "graph.py",
    "mcp_client.py",
    "mcp_demo.py",
    "mcp_server.py",
    "mcp_weather_server.py",
    "policy_snippets.py",
    "rag.py",
    "rag_demo.py",
    "tools.py",
    "weather_fixture.py",
}

ALLOWED_AGENT_ROOT_DIRS = {
    "__pycache__",
    "rag_data",  # 历史语料；真源已迁 app/data/rag/corpus/
}


def main() -> int:
    errors: list[str] = []

    for p in ROOT.glob("*.py"):
        errors.append(f"repo root must not contain business python: {p.name}")

    if not APP.is_dir():
        errors.append("missing app/ package (FastAPI layout required)")
    else:
        for p in APP.iterdir():
            if p.name.startswith("."):
                continue
            if p.is_file() and p.suffix == ".py":
                if p.name not in ALLOWED_APP_ROOT_FILES:
                    errors.append(
                        f"app/ root unexpected module {p.name!r}; "
                        f"put logic under api/core/schemas/services/data/agents/…"
                    )
            elif p.is_dir() and p.name not in ALLOWED_APP_DIRS:
                errors.append(
                    f"app/ unexpected directory {p.name!r}; "
                    f"expected one of {sorted(ALLOWED_APP_DIRS - {'__pycache__'})}"
                )

        # 关键分层目录须存在
        for required in ("api", "core", "schemas", "services", "data", "agents"):
            if not (APP / required).is_dir():
                errors.append(f"missing required app/{required}/")

    if AGENT.is_dir():
        for p in AGENT.iterdir():
            if p.name.startswith("."):
                continue
            if p.is_file() and p.suffix == ".py":
                if p.name not in ALLOWED_AGENT_ROOT_FILES:
                    errors.append(
                        f"agent/ shim root unexpected {p.name!r}; "
                        f"new code belongs under app/"
                    )
            elif p.is_dir() and p.name not in ALLOWED_AGENT_ROOT_DIRS:
                errors.append(
                    f"agent/ unexpected directory {p.name!r}; "
                    f"do not grow agent/ — use app/"
                )

    # 显式豁免目录：只校验它确实是目录（不被门禁扫描内容）
    for name in sorted(EXEMPT_ROOT_DIRS):
        p = ROOT / name
        if p.exists() and not p.is_dir():
            errors.append(f"exempt dir {name!r} must be a directory")

    _print(errors)
    return 1 if errors else 0


def _print(errors: list[str]) -> None:
    if not errors:
        print("check_layout: OK")
        skipped = [
            name
            for name in sorted(EXEMPT_ROOT_DIRS)
            if (ROOT / name).is_dir()
        ]
        if skipped:
            print(f"check_layout: exempt dirs skipped: {', '.join(skipped)}/")
        return
    print("check_layout: FAILED")
    for e in errors:
        print(f"  - {e}")


if __name__ == "__main__":
    sys.exit(main())
