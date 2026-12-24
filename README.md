# LangGraph + Ollama Agent 实战

用本地 Ollama（`qwen2.5:14b`）跑通一套最小但具备**标准 FastAPI 分层**的 Agent 服务：ReAct、Function Calling、短期记忆、熔断、上下文压缩、可观测性、MCP（多 Server + **自曝 MCP Server 形成闭环**）、Agentic RAG、评估闭环。

> 版本：langgraph **1.2.22** / langchain **1.5.0** / fastapi + pydantic-settings /
> langchain-mcp-adapters / fastapi-mcp / SQLAlchemy 2.0 async / numpy / Python 3.12.x

**分支约定**：WorkSpace `AGENTS.md` Git Flow + skill `git-flow`；**本仓**另见根目录 [AGENTS.md](./AGENTS.md)。  
**对照文档**：[docs/](./docs/)（含 [项目结构与AI约定](./docs/项目结构与AI约定.md) / [待办](./docs/待办.md)）。  
**布局门禁**：`poetry run python scripts/check_layout.py`

---

## 1. 覆盖的知识点

| 知识点 | 本项目中的实现 |
|---|---|
| FastAPI 分层 | `app/{api,core,schemas,services,data,models,agents,…}` |
| ReAct / Function Calling | `create_agent` + tools；`tool_calls` → ToolNode |
| 短期记忆 | `MemorySaver` + `thread_id` |
| 死循环熔断 | `config.recursion_limit` |
| 上下文压缩 | `SummarizationMiddleware` |
| 可观测性 | `@before_model` / `@after_model` → JSONL |
| MCP（多 Server） | `docs` + `weather` stdio Server；`discover_mcp_tools` |
| **MCP 闭环** | APP 自己被 fastapi-mcp 暴露成 MCP Server（`/mcp`，SSE），Agent 再经 SSE 消费它 |
| **数据层** | SQLAlchemy 2.0 async + aiosqlite；`app/data/db.py` + `app/models/` + `app/services/` |
| Agentic RAG | `retrieve_policy`；词法默认；可选 Ollama embedding |
| 评估闭环 | 黄金集（含 RAG）+ 确定性 + 可选 LLM-judge |

---

## 2. 目录

```
app/
  main.py                 # uvicorn app.main:app（同时挂 /mcp）
  api/v1/                 # health / chat / shopping_lists
  core/config.py          # Settings
  schemas/                # ChatRequest/Response + shopping
  services/               # AgentService + shopping
  models/                 # SQLAlchemy 2.0 ORM（ShoppingList / ShoppingItem）
  data/                   # db.py（engine/sessionmaker/Base）+ weather / policy / rag
  agents/                 # graph + tools
  mcp/                    # client（docs/weather/self）+ servers + expose.py
  cli/                    # demo / mcp_demo / mcp_shopping_demo / rag_demo / eval_run
  eval/                   # 黄金集
agent/                    # 兼容 shim → app.*（勿写新业务）
projects/fastapi-mcp-demo/  # 第三方子树（历史快照 + 参考实现），依赖以根 pyproject.toml 为准
data/                     # 运行时 SQLite（shopping.db），gitignore
docs/  tests/  traces/  rag_store/
```

> `projects/` 是外部项目快照，`scripts/check_layout.py` 已显式豁免；
> 详见 [docs/合并fastapi-mcp-demo.md](./docs/合并fastapi-mcp-demo.md)。

---

## 3. 要点

- **HTTP**：`POST /api/v1/chat`，编排在 `services`，图在 `agents`。  
- **工具注册**：`@tool` → `get_tools()`。  
- **MCP（外部 Server）**：`python -m app.mcp.server_docs` / `server_weather`；client 用 `-m` 拉起。  
- **MCP（自己暴露自己）**：`app/mcp/expose.py` 把 shopping-list 路由变成 MCP 工具挂到 `/mcp`（SSE）；
  `app/mcp/client.py` 的 `self` server 经 SSE 连回它。  
- **数据层**：`app/data/db.py`（async engine + sessionmaker + `Base`）+ `app/models/shopping.py`；
  库文件默认 `data/shopping.db`（`.env` 的 `SHOPPING_DB_PATH` 可改）。  
- **RAG**：语料 `app/data/rag/corpus/`；`RAG_PERSIST_PATH` 可选持久化。  
- **评测**：`calc_basic` / `weather_lookup` / `policy_rag_refund`。

详解：[docs/middleware与记忆评测.md](./docs/middleware与记忆评测.md) · [docs/mcp.md](./docs/mcp.md) · [docs/rag.md](./docs/rag.md) · [docs/合并fastapi-mcp-demo.md](./docs/合并fastapi-mcp-demo.md)。

---

## 4. 测试与快速开始

```bash
poetry install
poetry run python scripts/check_layout.py
poetry run python -m pytest -m 'not integration' -q   # 44 unit + 2 integration
poetry run uvicorn app.main:app --reload --port 8000
poetry run python -m app.cli.demo --thread demo
poetry run python -m app.cli.mcp_demo
poetry run python -m app.cli.rag_demo
poetry run python -m app.cli.eval_run
# 旧命令仍可用（shim）：python -m agent.demo …
```

**两条启动命令**（同一个进程，两种角色）：

```bash
# ① APP 本体：REST 服务
poetry run uvicorn app.main:app --host 127.0.0.1 --port 8000

# ② 同一个 APP 的 MCP 端点（SSE）——无需另起进程，已挂在 /mcp
curl -N http://127.0.0.1:8000/mcp        # SSE 连接端点（会保持连接）
#   POST /mcp/messages/?session_id=...   # MCP 消息端点
```

---

## 5. 闭环演示：Agent 经 SSE 消费 APP 自己

APP 同时是 REST 服务和 MCP Server；它自己的 Agent 再经 SSE 连回 `/mcp`，
把本应用的 shopping-list 能力当工具用。

```bash
# 终端 1：起 APP（REST + MCP Server）
poetry run uvicorn app.main:app --host 127.0.0.1 --port 8000

# 终端 2：消费自己的 /mcp（不调 LLM、不连外部模型）
poetry run python -m app.cli.mcp_shopping_demo
```

预期输出：

```text
[1] 经 SSE 发现 APP 自己的 MCP 工具（11）：['create_shopping_list', 'get_shopping_lists', ...]
[2] 调用 create_shopping_list → {"name": "Agent 自建清单", "id": 1, ...}
[3] 调用 get_shopping_lists → [{"name": "Agent 自建清单", ...}]
```

REST 侧同一份数据（同一个 SQLite 库）：

```bash
curl -s http://127.0.0.1:8000/api/v1/shopping-lists/
```

把工具挂进 Agent（需要 APP 在跑；默认 Agent 不挂，避免影响既有 `/chat`）：

```python
from app.agents.graph import build_agent_with_self_mcp
agent = await build_agent_with_self_mcp(llm=my_llm)
```

---

## 证据

- FastAPI 应用工厂 / 路由分层惯例  
- LangChain `create_agent` / middleware / MCP adapter / `InMemoryVectorStore`  
- fastapi-mcp 0.4.0：`FastApiMCP(app, include_operations=[...])` + `mount_sse()`（`/mcp`）  
- SQLAlchemy 2.0 async（async engine / sessionmaker / `DeclarativeBase` / cascade）  
- [LangGraph Agentic RAG](https://docs.langchain.com/oss/python/langgraph/agentic-rag)  
- [MCP Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)
