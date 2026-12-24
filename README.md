# LangGraph + Ollama Agent 实战

用本地 Ollama（`qwen2.5:14b`）跑通一套最小但具备**标准 FastAPI 分层**的 Agent 服务：ReAct、Function Calling、短期记忆、熔断、上下文压缩、可观测性、MCP（多 Server）、Agentic RAG、评估闭环。

> 版本：langgraph **1.2.22** / langchain **1.5.0** / fastapi + pydantic-settings /
> langchain-mcp-adapters / numpy / Python 3.12.x

**分支约定**：WorkSpace `AGENTS.md` Git Flow + skill `git-flow`；**本仓**另见根目录 [AGENTS.md](./AGENTS.md)。  
**对照文档**：[docs/](./docs/)（含 [项目结构与AI约定](./docs/项目结构与AI约定.md) / [待办](./docs/待办.md)）。  
**布局门禁**：`poetry run python scripts/check_layout.py`

---

## 1. 覆盖的知识点

| 知识点 | 本项目中的实现 |
|---|---|
| FastAPI 分层 | `app/{api,core,schemas,services,data,agents,…}` |
| ReAct / Function Calling | `create_agent` + tools；`tool_calls` → ToolNode |
| 短期记忆 | `MemorySaver` + `thread_id` |
| 死循环熔断 | `config.recursion_limit` |
| 上下文压缩 | `SummarizationMiddleware` |
| 可观测性 | `@before_model` / `@after_model` → JSONL |
| MCP | `docs` + `weather` stdio Server；`discover_mcp_tools` |
| Agentic RAG | `retrieve_policy`；词法默认；可选 Ollama embedding |
| 评估闭环 | 黄金集（含 RAG）+ 确定性 + 可选 LLM-judge |

---

## 2. 目录

```
app/
  main.py                 # uvicorn app.main:app
  api/v1/                 # health / chat
  core/config.py          # Settings
  schemas/                # ChatRequest/Response
  services/               # AgentService
  data/                   # weather / policy / rag/corpus
  agents/                 # graph + tools
  mcp/                    # client + servers
  cli/                    # demo / mcp_demo / rag_demo / eval_run
  eval/                   # 黄金集
agent/                    # 兼容 shim → app.*（勿写新业务）
projects/fastapi-mcp-demo/  # 第三方子树（git subtree 引入的购物清单 MCP Demo），依赖以根 pyproject.toml 为准
docs/  tests/  traces/  rag_store/
```

> `projects/` 是外部项目快照，`scripts/check_layout.py` 已显式豁免；
> 详见 [docs/合并fastapi-mcp-demo.md](./docs/合并fastapi-mcp-demo.md)。

---

## 3. 要点

- **HTTP**：`POST /api/v1/chat`，编排在 `services`，图在 `agents`。  
- **工具注册**：`@tool` → `get_tools()`。  
- **MCP**：`python -m app.mcp.server_docs` / `server_weather`；client 用 `-m` 拉起。  
- **RAG**：语料 `app/data/rag/corpus/`；`RAG_PERSIST_PATH` 可选持久化。  
- **评测**：`calc_basic` / `weather_lookup` / `policy_rag_refund`。

详解：[docs/middleware与记忆评测.md](./docs/middleware与记忆评测.md) · [docs/mcp.md](./docs/mcp.md) · [docs/rag.md](./docs/rag.md)。

---

## 4. 测试与快速开始

```bash
poetry install
poetry run python scripts/check_layout.py
poetry run python -m pytest -m 'not integration' -q   # 30 unit + 2 integration
poetry run uvicorn app.main:app --reload --port 8000
poetry run python -m app.cli.demo --thread demo
poetry run python -m app.cli.mcp_demo
poetry run python -m app.cli.rag_demo
poetry run python -m app.cli.eval_run
# 旧命令仍可用（shim）：python -m agent.demo …
```

---

## 证据

- FastAPI 应用工厂 / 路由分层惯例  
- LangChain `create_agent` / middleware / MCP adapter / `InMemoryVectorStore`  
- [LangGraph Agentic RAG](https://docs.langchain.com/oss/python/langgraph/agentic-rag)  
- [MCP Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)
