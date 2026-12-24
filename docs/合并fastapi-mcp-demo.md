# 阶段一：合入 fastapi-mcp-demo + 依赖统一到 LangChain 1.x

> 落地分支：`feature/merge-fastapi-mcp-demo`（基线 `feature/fastapi-layout` = 2f40081）
> 日期：2026-12-24 · 未 push（按 AGENTS.md 不替用户 push）

## 1. 做了什么

| # | 事项 | 结果 |
|---|---|---|
| 1 | 用 `git subtree` 把 DEMO 仓完整历史引入 `projects/fastapi-mcp-demo/` | 合并提交 `910faa7`，DEMO 的 `bc527b4` / `4ff50f2` 等 9 个原始提交全部可追溯（未 flatten、未 `--allow-unrelated-histories` 暴力合） |
| 2 | DEMO 代码适配到 APP 的 LangChain 1.x 依赖栈 | `chatbot.py` / `smoke_test.py`：`langgraph.prebuilt.create_react_agent` → `langchain.agents.create_agent`，`prompt=` → `system_prompt=` |
| 3 | DEMO 依赖并入 APP 根 `pyproject.toml`，`poetry lock` 重锁 | 新增 `fastapi-mcp` / `gradio` / `langchain-openai` / `sqlalchemy[asyncio]` / `alembic` / `aiosqlite` / `python-dotenv`；APP 原有依赖的锁定版本**一个都没降** |
| 4 | 门禁显式豁免 `projects/` | `scripts/check_layout.py` 增加 `EXEMPT_ROOT_DIRS = {"projects"}`，只豁免目录位置，不放宽 `app/` / `agent/` 任何规则 |

## 2. 历史如何追溯

```bash
# 合并结构（两个父节点：APP 2f40081 + DEMO bc527b4）
git log --oneline --graph -8

# DEMO 侧原始提交（相对基线多出来的）
git log --oneline bc527b4 --not 2f40081
# 9 条：bc527b4 / 4ff50f2 / 94a7b55 / 7d48fc5 / e26e53f / d66c06e / c9aa600 / 4384d66 / 24d3ca0

# 同一批提交的另一种写法（取 subtree 合并的第二父节点）
git log --oneline 910faa7^1..910faa7^2
```

> `git log --oneline -- projects/fastapi-mcp-demo` 只显示合并提交 `910faa7`（外加本仓后续提交）：
> DEMO 提交里的路径是 `chatbot.py` 而不是 `projects/fastapi-mcp-demo/chatbot.py`，路径过滤按
> APP 侧路径匹配不到，这是 git 的路径简化行为，**不是历史丢失**；用上面的父节点区间
> （`910faa7^1..910faa7^2`）或 `bc527b4 --not 2f40081` 就能看到完整 DEMO 提交序列。
> 注意 `--follow` 同样跨不过 subtree 合并点（git 的改名检测不做前缀改写）。

## 3. 依赖统一（LangChain 1.x）

APP 根 `pyproject.toml` 新增（`poetry add` 写入，未手改版本号、未删 `poetry.lock`）：

```toml
fastapi-mcp = ">=0.3.4"
gradio = ">=5.34.1"
langchain-openai = ">=0.2.0"
sqlalchemy = {version = ">=2.0.41", extras = ["asyncio"]}
alembic = ">=1.16.2"
aiosqlite = ">=0.21.0"
python-dotenv = ">=1.1.0"
```

重锁前后对照（APP 原有依赖 **零降级**）：

| 包 | 重锁前 | 重锁后 |
|---|---|---|
| langchain / langchain-core | 1.5.0 / 1.8.1 | 1.5.0 / 1.8.1 |
| langgraph / langchain-ollama | 1.2.22 / 1.1.0 | 1.2.22 / 1.1.0 |
| langchain-mcp-adapters / mcp | 0.3.2 / 1.30.0 | 0.3.2 / 1.30.0 |
| fastapi / starlette / pydantic | 0.165.0 / 1.10.0 / 2.14.3 | 0.165.0 / 1.10.0 / 2.14.3 |
| uvicorn / httpx / numpy | 0.54.0 / 0.28.1 / 2.4.6 | 0.54.0 / 0.28.1 / 2.4.6 |

DEMO 代码的两处必要适配：

1. **Agent API**：`create_react_agent(llm, tools, prompt=...)` → `create_agent(llm, tools, system_prompt=...)`
   （LangChain 1.x 新入口；旧 `langgraph.prebuilt` 路径已弃用）。
2. **Gradio 6**：Gradio 6 的 `ChatInterface` 删掉了 `type` 参数（消息模式成为唯一默认模式，
   `fn(message, history)` 的 history 仍是 openai 风格 `{"role","content"}` 列表），故删掉
   `type="messages"`；其余 UI 行为不变。

> 备选方案记录：把 `gradio` 钉到 `<6` 也能不改代码，但会让 resolver 把 fastapi/pydantic/starlette
> 一起降级（违反「不得为锁文件降级 APP 现有依赖」），因此选了 gradio 6 + 改 1 行调用。

## 4. 双锁并存的处理结论

- **单一真相源 = APP 根 `poetry.lock`**：安装、运行、CI 一律 `poetry install`。
- `projects/fastapi-mcp-demo/pyproject.toml` 与 `uv.lock` **保留但不再用于安装**，只作为原始
  DEMO 的历史快照；其 `uv.lock` 里仍是旧的 langchain 0.3.x 约束，与 APP 现状不一致，
  **不要**用 `uv sync` 在本仓跑（会另起一套依赖树）。
- 后续若 DEMO 代码继续演进，依赖声明只改 APP 根 `pyproject.toml`。

## 5. 验证（不触网）

```bash
poetry run python scripts/check_layout.py                     # exit 0
poetry run python -m pytest -m 'not integration' -q            # exit 0，30 passed / 2 deselected
poetry run python -c "from langchain.agents import create_agent; print('ok')"
LLM_API_KEY=dummy poetry run python -c "import chatbot"       # 只 import，不建连接、不调 LLM
```

> `chatbot.py` 在 import 期就要求 `LLM_API_KEY`（沿用 DEMO 原逻辑），故自检用占位符注入，
> 全程不发起任何外部请求。

## 6. 遗留风险 / 下一步

- `projects/fastapi-mcp-demo/shopping_list.db`、`server/shopping_list.db` 是 DEMO 历史里的
  运行时数据文件，随历史带入；下阶段主线融合时应换成独立的数据目录。
- DEMO 的 `server/` 与 `app/` 存在同名的分层概念但两套实现，下阶段融合时需统一到 `app/`。
- 本阶段**未做**（按任务约定留给下一任务）：shopping-list 迁入 `app/` 分层、把 APP 暴露成
  MCP Server、Agent 经 SSE 消费本应用形成闭环。
