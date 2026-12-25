# 本仓 Agent 约定（给 AI / 人）

本文件是**本仓库**的入口；WorkSpace 级路由仍以 `WorkSpace/AGENTS.md` 为准（Git Flow、台账等）。

## 必读

1. [docs/项目结构与AI约定.md](./docs/项目结构与AI约定.md) — FastAPI 分层、放哪、禁区  
2. [docs/待办.md](./docs/待办.md) — 当前缺口  
3. Cursor 规则：`.cursor/rules/*.mdc`

## 硬规则（摘要）

- **Git Flow**：从 `develop` 开 `feature/*`，禁止直接在 `main`/`develop` 堆提交；**不要**替用户 `git push`。  
- **业务包 = `app/`**：`api` / `core` / `schemas` / `services` / `data` / `models` / `agents` / `mcp` / `cli` / `eval`。  
- **`agent/` 仅兼容 shim**，禁止再往里写真实逻辑。  
- **`projects/` 是第三方历史快照**（git subtree 引入的 fastapi-mcp-demo），门禁显式豁免；不要往里加主线业务，也不要 `uv sync`。  
- **工具**：本地 `@tool` → `app.agents.tools`；跨进程 → `app.mcp`；本应用自曝的 MCP（`/mcp`）→ `app.mcp.expose`；天气/政策单一真相 → `app.data.weather` / `app.data.policy`；长文 → `app/data/rag/corpus/`。  
- **数据层**：表结构 → `app/models`；业务 → `app/services`；engine/Base/依赖 → `app/data/db.py`；库文件在 `data/`（gitignore，不入库）。  
- **HTTP**：`uvicorn app.main:app`；路由挂 `app/api/v1`，编排走 `app/services`。  
- **门禁**：`poetry run python scripts/check_layout.py`；`poetry run python -m pytest -m 'not integration' -q`。

## 不做

- 不为「演示方便」对用户输入 `eval`/`exec`。  
- 不把密钥写进仓库。  
- 不提交 `traces/`、`rag_store/`、`data/`、`.venv/`。
