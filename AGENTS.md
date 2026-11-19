# 本仓 Agent 约定（给 AI / 人）

本文件是**本仓库**的入口；WorkSpace 级路由仍以 `WorkSpace/AGENTS.md` 为准（Git Flow、台账等）。

## 必读

1. [docs/项目结构与AI约定.md](./docs/项目结构与AI约定.md) — 目录职责、放哪、禁区  
2. [docs/待办.md](./docs/待办.md) — 当前缺口  
3. Cursor 规则：`.cursor/rules/*.mdc`（`alwaysApply` + 按 glob）

## 硬规则（摘要）

- **Git Flow**：从 `develop` 开 `feature/*`，禁止直接在 `main`/`develop` 堆提交；**不要**替用户 `git push`（用户自行推送）。  
- **新代码落点**：按包职责放（见结构文档）；禁止在仓库根乱加业务 `.py`。  
- **工具**：本地工具用 `agent.tools` 的 `@tool` 注册；跨进程用 MCP，勿复制第二套天气/政策真相（`weather_fixture` / `policy_snippets`）。  
- **改行为先改测试/文档锚点**：`docs/*.md` 与代码对照；无检索轮次不编造 API。  
- **门禁**：提交前 `poetry run python -m pytest -m 'not integration' -q`；布局检查 `poetry run python scripts/check_layout.py`。

## 不做

- 不为「演示方便」引入 `eval`/`exec` 用户输入。  
- 不把密钥写进仓库。  
- 不把 `traces/`、`rag_store/`、`.venv/` 提交进 git。
