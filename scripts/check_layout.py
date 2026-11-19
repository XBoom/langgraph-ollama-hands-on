#!/usr/bin/env python3
"""布局门禁：防止 AI/人在错误位置无限平铺文件。

用法：
    poetry run python scripts/check_layout.py
退出码 0=通过，1=违例。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "agent"

# agent/ 根下允许的模块（过渡期）；新增能力应进子包 core/tools/mcp/rag/eval/cli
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
    "rag_data",
    # 目标分包（可先建空包）
    "core",
    "tools",
    "mcp",
    "rag",
    "eval",
    "cli",
}

FORBIDDEN_ROOT_PY_PREFIXES = ()  # 根目录不允许任意业务 py


def main() -> int:
    errors: list[str] = []

    for p in ROOT.glob("*.py"):
        errors.append(f"repo root must not contain business python: {p.name}")

    if not AGENT.is_dir():
        errors.append("missing agent/ package")
        _print(errors)
        return 1

    for p in AGENT.iterdir():
        if p.name.startswith("."):
            continue
        if p.is_file() and p.suffix == ".py":
            if p.name not in ALLOWED_AGENT_ROOT_FILES:
                errors.append(
                    f"agent/ root unexpected module {p.name!r}; "
                    f"add to subpackage or extend allowlist deliberately"
                )
        elif p.is_dir() and p.name not in ALLOWED_AGENT_ROOT_DIRS:
            errors.append(
                f"agent/ unexpected directory {p.name!r}; "
                f"expected one of {sorted(ALLOWED_AGENT_ROOT_DIRS)}"
            )

    _print(errors)
    return 1 if errors else 0


def _print(errors: list[str]) -> None:
    if not errors:
        print("check_layout: OK")
        return
    print("check_layout: FAILED")
    for e in errors:
        print(f"  - {e}")


if __name__ == "__main__":
    sys.exit(main())
