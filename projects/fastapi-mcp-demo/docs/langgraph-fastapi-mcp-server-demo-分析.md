# LangGraph + FastAPI + MCP Server Demo 项目深度分析

> 仓库：`https://github.com/davidkiss/langgraph-fastapi-mcp-server-demo`
> 本地克隆：`03-research/project-analysis/langgraph-fastapi-mcp-server-demo/`
> 分析日期：2026-11-03 ｜ 方法：PDC（读真实源码 + 上游版本核对），每条断言带 `[src: …]`
> 单 commit：`4ff50f2 using async sqlalchemy`（整个 demo 仅一个提交）

---

## 0. 一句话结论（Executive Summary）

这是一个**教学级 demo**：它把一个购物清单（Shopping List）的 FastAPI REST 应用，用 [FastAPI-MCP](https://fastapi-mcp.tadata.com/) 自动"翻译"成一个 MCP Server，再让一个 **LangGraph ReAct Agent** 通过 MCP 工具用自然语言管理购物清单，前端用 Gradio 聊天界面承接。[src: README.md L1-3, server/main.py L111-113, chatbot.py L20-34]

**价值**：它是"FastAPI 应用 → MCP 工具 → LLM Agent"这条链路上**最小可跑的通例**，非常适合理解三者的接缝在哪里。
**短板**：定位是 demo，缺测试、缺鉴权、把数据库文件提交了、版本敏感（fastapi-mcp 0.4 会 breaking），不能直接当生产脚手架。详见第 4、5 节。

---

## 1. 项目定位与技术栈

| 维度 | 内容 | 来源 |
|---|---|---|
| 目标 | 把 FastAPI 端点暴露为 MCP 工具，让 LangGraph Agent 通过聊天管理购物清单 | README.md L3 |
| Web 框架 | FastAPI (>=0.115.13) | pyproject.toml L9 |
| MCP 桥接 | FastAPI-MCP (>=0.3.4，实际锁 0.3.4) | pyproject.toml L10 / uv.lock |
| Agent 框架 | LangGraph (0.4.8) + LangChain (0.3.25) | pyproject.toml L15,L20 |
| Agent 类型 | LangGraph prebuilt `create_react_agent`（ReAct） | chatbot.py L7,L34 |
| LLM | OpenAI `gpt-4.1-mini` | chatbot.py L16 |
| MCP 客户端适配 | langchain-mcp-adapters (0.1.7) `MultiServerMCPClient` | chatbot.py L6 |
| 前端 | Gradio (>=5.34.1) `ChatInterface` | chatbot.py L8,L55 |
| ORM / DB | SQLAlchemy 2.0 async (`sqlite+aiosqlite`) + Alembic | server/database.py, server/alembic/ |
| 包管理 | `uv` + `pyproject.toml` + `uv.lock` | pyproject.toml, uv.lock |
| Python | 3.11 | .python-version |

README 还罗列了 ChatGPT、LangSmith 作为"技术栈"，但**源码里都没有实际接线**（见 §5、§4）。

---

## 2. 整体架构与数据流

三个运行体 + 一个存储：

1. **`server/`** —— FastAPI 应用，**同时**是 REST API 和 MCP Server（同一个 app 对象，FastAPI-MCP 在其上挂载 `/mcp`）。
2. **`chatbot.py`** —— LangGraph ReAct Agent + Gradio 聊天界面，作为 MCP **客户端**。
3. **SQLite** —— `shopping_list.db`（随仓提交）。

```mermaid
flowchart LR
  U[用户] -->|自然语言| G[Gradio ChatInterface]
  G -->|ainvoke 带上 thread_id| A[LangGraph ReAct Agent]
  A -->|MCP tool call 走 SSE| M[MCP Server 端口 8000]
  M -->|HTTP 调用 REST 端点| F[FastAPI REST 路由]
  F -->|AsyncSession| C[CRUD 层]
  C -->|SQLAlchemy async| D[(SQLite DB)]
```

**关键接缝**：FastAPI-MCP 读取 FastAPI 的 OpenAPI schema，把**每一个**带有 `operation_id` 的路由自动转换成 MCP tool（tool 名 = `operation_id`）。本 demo 暴露了 11 个业务操作（见 §3.1）。Agent 不需要知道 REST 细节，只看到"工具清单"。[src: server/main.py L30-109（每个路由都带 `operation_id=...`）]

---

## 3. 核心机制逐项拆解（原理 → 设计 → 落地）

### 3.1 FastAPI → MCP Server 的自动转换（本 demo 的灵魂）

- **原理**：MCP（Model Context Protocol）是 Anthropic 提出的"LLM ↔ 工具/数据源"开放协议 [src: README.md L11]。FastAPI-MCP 利用 FastAPI 自带的 OpenAPI 描述，把路由的 path/params/body/description 映射成 MCP tool 的 schema，无需手写工具定义 [src: fastapi-mcp 文档 transport/quickstart]。
- **设计**：三步式 API（fastapi-mcp 0.2+ 的类式接口）：
  ```python
  mcp = FastApiMCP(app)   # 绑定 FastAPI app，读取其 OpenAPI
  mcp.mount()             # 在默认路径 /mcp 挂载 MCP 端点
  mcp.setup_server()      # 把已注册路由刷成 tool（动态加路由后需再调用）
  ```
  [src: server/main.py L111-113]
- **落地细节**：
  - 默认 transport 在 **0.3.4 是 SSE**，端点 `/mcp`；这与客户端 `transport="sse"` + `url="http://localhost:8000/mcp"` 一一对应。[src: chatbot.py L20-27；fastapi-mcp CHANGELOG 0.4.0 "Streamable HTTP … SSE for backwards compatibility"]
  - 暴露的工具来自 11 个带 `operation_id` 的路由：`create_shopping_list / get_shopping_lists / get_shopping_list / update_shopping_list / delete_shopping_list / create_shopping_item / get_shopping_items / get_shopping_item / update_shopping_item / delete_shopping_item / toggle_item_completion`。[src: server/main.py L30,L35,L41,L49,L57,L65,L73,L79,L87,L95,L103]
  - **版本炸弹**：fastapi-mcp **0.4.0** 起 `mount()` 被废弃、默认改为 Streamable HTTP、SSE 端点移到 `/mcp/sse`，并新增 `mount_http()`/`mount_sse()`。本仓 `>=0.3.4` 的版本下限意味着一旦解析到 0.4.x，启动会报废弃警告、且客户端 SSE 连接会失效。[src: fastapi-mcp CHANGELOG 0.4.0]

### 3.2 LangGraph ReAct Agent（自然语言 ↔ 工具）

- **原理**：ReAct = 交替"推理(Thought) + 行动(Act)"，Agent 决定何时调用哪个工具、拿到结果再继续，直到能回答用户。[src: LangGraph prebuilt `create_react_agent` 文档]
- **设计**：
  ```python
  llm = init_chat_model(model="gpt-4.1-mini", model_provider="openai")
  mcp_client = MultiServerMCPClient({"ShoppingList": {"url": ".../mcp", "transport": "sse"}})
  tools = await mcp_client.get_tools()          # 拉取 MCP 工具清单
  agent = create_react_agent(llm, tools, prompt=SYSTEM_PROMPT)
  ```
  [src: chatbot.py L16-34]
- **落地细节**：
  - 系统提示极简："You're a helpful assistant that let's users manage their shopping list using the ShoppingList tool."（顺带有个拼写错误 `let's` → 应为 `lets`）。[src: chatbot.py L29-31]
  - 每次启动 `chatbot()` 生成一个 `thread_id` 贯穿整轮会话，提供对话记忆（checkpointer 由 prebuilt agent 默认启用）。[src: chatbot.py L35-36]
  - **双重历史反模式**：`chat_with_agent` 把 Gradio 的 `history` 拼进 `agent_input["messages"]`，而 agent 本身又按 `thread_id` 维护状态——同一段对话会被喂两次（Gradio 一份 + LangGraph 状态一份）。小 demo 无碍，但会浪费 token 并可能在长对话里造成上下文重复。[src: chatbot.py L43-48]

### 3.3 数据库与 ORM 层（干净分层）

- **原理/设计**：标准 SQLAlchemy 2.0 异步模式，四件套分工清晰：`models.py`（表定义）、`schemas.py`（Pydantic 进出校验）、`crud.py`（异步增删改查）、`database.py`（异步引擎 + session 依赖）。
- **落地细节**：
  - 两张表：`shopping_lists`（一对多）与 `shopping_items`（多对一），通过 `ForeignKey("shopping_lists.id")` + ORM 级 `cascade="all, delete-orphan"` 级联删除。[src: server/models.py L10-35; server/crud.py L37-44]
  - `lazy="selectin"` 让 `get_shopping_list` 顺带把 items 一起查出，对应 `ShoppingListWithItems` 响应。[src: server/models.py L20; server/schemas.py L53-54]
  - 更新用 `model_dump(exclude_unset=True)` 做局部更新，只改传了的字段。[src: server/crud.py L29, L69]
  - 引擎 `expire_on_commit=False` 避免提交后懒加载报错，session 依赖在异常时 `rollback()`。[src: server/database.py L20,L26-33]
  - 表结构由 **Alembic 初始迁移** `6ff8139a5180` 创建（非 `create_all`）。[src: server/alembic/versions/6ff8139a5180_initial_migration.py]

### 3.4 MCP 传输层（SSE）

客户端用 `langchain-mcp-adapters` 的 `MultiServerMCPClient`，以 **SSE**（Server-Sent Events）长连接连到 `http://localhost:8000/mcp`。这是 fastapi-mcp 0.3.x 的默认挂载方式，与 §3.1 的服务端一致。[src: chatbot.py L20-27]

---

## 4. 代码质量与工程实践评估

### 值得肯定的点
- 关注点分离到位：`models / schemas / crud / database / main` 分层清晰，可读性好。[src: server/]
- 全链路 async（uvicorn + async SQLAlchemy + `aiosqlite`）。[src: server/database.py L3,L12]
- Pydantic v2 校验（长度、范围 `ge=1`）写在 schema 层，REST 与 MCP 共用。[src: server/schemas.py L7,L28]
- 现代包管理：`uv` + 锁文件，Python 3.11。[src: pyproject.toml, uv.lock]
- 用 Alembic 做迁移而非裸 `create_all`，方向正确。[src: server/alembic/]

### 问题与风险（按严重度）

| # | 问题 | 证据 | 影响 |
|---|---|---|---|
| 1 | **双 `Base` 声明冗余**：`database.py:23` 与 `models.py:8` 各 `declarative_base()` 一次，但 app 只用 `models.Base`，`database.Base` 是死代码；二者还都用了已废弃的 `sqlalchemy.ext.declarative` 旧导入 | server/database.py L23, server/models.py L8 | 代码异味；潜在混淆；SQLAlchemy 2.0 已建议用 `sqlalchemy.orm.declarative_base` |
| 2 | **无测试**：仓库没有任何 `test_*.py` | `find` 全仓无测试文件 | 改动无回归保护，demo 可信度上限低 |
| 3 | **MCP Server 完全无鉴权**：README 写 "FastAPI-MCP (with Auth)"，但 `FastApiMCP(app)` 没配任何 auth | README.md L10；grep 无 auth 配置 | 任何能访问 :8000/mcp 的人都能 CRUD 你的购物清单（本地 demo 影响小，暴露到公网即风险） |
| 4 | **把数据库文件提交了**：根目录 `shopping_list.db` 与 `server/shopping_list.db` 两份都被 git 跟踪，且 `.gitignore` 未忽略 `*.db` | `.gitignore` 全文；根/ `server/` 各有一份 db | 脏数据入库；双份 db 易混淆（app 实际用 CWD 下的那份）；应 `.gitignore` 并靠迁移初始化 |
| 5 | **无自动建表**，`lifespan` 只 `dispose()` 引擎，没有 `Base.metadata.create_all` | server/main.py L18-24 | 强依赖"预置 db 文件"。换 CWD 或删 db 即崩；README 也没提迁移步骤 |
| 6 | **双重历史**（Gradio `history` + agent `thread_id` 状态） | chatbot.py L43-48 | token 浪费、长对话重复上下文 |
| 7 | **SQLite 并发**：`pool_size=20` 对文件型 SQLite 意义不大；多并发写可能 "database is locked" | server/database.py L15 | 单用户 demo 够用，扛不住并发 |
| 8 | **Alembic 路径耦合**：`env.py` 用 `from models import Base`（非 `from server.models`），必须从 `server/` 目录运行 | server/alembic/env.py L9-10 | 迁移命令对 CWD 敏感，新手上手易踩坑 |
| 9 | **无流式输出**：`result["messages"][-1].content` 取最终答案一次性返回 | chatbot.py L50 | Gradio 会"转圈"到 agent 跑完，体验差 |
| 10 | **版本敏感**：`fastapi-mcp>=0.3.4` 下限会解析到 0.4.x 导致 §3.1 的 breaking | pyproject.toml L10；CHANGELOG 0.4.0 | 升级即可能跑不起来 |
| 11 | 系统提示拼写 `let's` 应为 `lets` | chatbot.py L30 | 轻微，不影响运行 |

---

## 5. 安全评估

- **MCP 端点零鉴权**：`FastApiMCP(app)` 未配置 OAuth/Token，任何能访问 `:8000/mcp` 的客户端都能调用全部购物清单工具。[src: server/main.py L112；fastapi-mcp 0.3.1+ 已支持 MCP Authorization，但本 demo 未启用]
- **密钥管理**：`OPENAI_API_KEY` 走 `.env`（已被 `.gitignore` 忽略，✅），需用户自建 `.env`。[src: .env.example, .gitignore L13]
- **CORS**：未显式配置，FastAPI 默认不开放跨域；因 chatbot 与 server 同机 localhost 互访，当前无碍，但做成服务化需补 `CORSMiddleware`。[src: server/main.py 无 CORS 配置]
- **README 提到的 LangSmith 追踪未接线**：源码无任何 `LANGSMITH_*` 配置，仅当环境变量存在时 LangChain 才会自动上报——属于"列出但未落地"。[src: grep 无 langsmith；README.md L16]

---

## 6. 运行与依赖（复现路径）

```bash
uv sync                                  # 装依赖（含锁文件）
uv run uvicorn server.main:app --host 0.0.0.0 --port 8000 --reload   # 起 REST+MCP
uv run chatbot.py                        # 起 Gradio 聊天界面 @ :7860
```
前置：自建 `.env` 写 `OPENAI_API_KEY=...`。[src: README.md L19-54]
注意：默认 `DATABASE_URL` 解析到 `./shopping_list.db`（相对 CWD），仓库已提交该 db 故"开箱即跑"，但若清掉 db 需先 `alembic upgrade head` 建表（从 `server/` 目录）。[src: server/database.py L9; server/alembic/]

---

## 7. 改进建议（可落地，按优先级）

1. **锁版本 + 规划升级**：把 `fastapi-mcp` 钉到 `==0.3.4`，或显式升级到 0.4.x 并改用 `mount_http()`（Streamable HTTP）同时更新客户端 `transport`。[src: CHANGELOG 0.4.0]
2. **加鉴权**：用 fastapi-mcp 0.3.1+ 的 MCP Authorization（OAuth 2.1）或至少在 `/mcp` 前加 Bearer 校验。[src: CHANGELOG 0.3.1]
3. **去双 Base / 修废弃导入**：删 `database.py` 里的 `Base`，统一用 `sqlalchemy.orm.declarative_base`，并让 Alembic `env.py` 用 `from server.models import Base` 解耦 CWD。
4. **数据库文件治理**：`.gitignore` 加 `*.db`；启动用 `Base.metadata.create_all`（开发）或文档化 `alembic upgrade head`；删掉冗余的 `server/shopping_list.db`。
5. **补测试**：pytest + `httpx.AsyncClient` 测 REST；用 `respx`/内存 SQLite 测 CRUD；Agent 层用假 LLM 验证工具路由。
6. **去双重历史 / 加流式**：要么只靠 `thread_id` 状态、不拼 `history`，要么改用 LangGraph 的流式 `astream_events` 接 Gradio 的 `yield`。
7. **并发准备**：若服务化，SQLite 换 Postgres（`DATABASE_URL` 已支持切换），并下调无意义的大 `pool_size`。
8. **修 prompt 拼写**，补 CORS 与 LangSmith 真正接线（若确需可观测性）。

---

## 8. 证据台账（Evidence Ledger）

| 断言 | 来源 |
|---|---|
| 三组件架构：FastAPI=MCP Server、chatbot=Agent 客户端、SQLite 存储 | README.md L3；server/main.py L111-113；chatbot.py L20-34 |
| FastAPI-MCP 把每个带 operation_id 的路由自动暴露为 MCP tool | server/main.py L30-109 |
| fastapi-mcp 锁 0.3.4，0.4.0 起 mount() 废弃、默认改 Streamable HTTP、SSE 移 /mcp/sse | uv.lock；fastapi-mcp CHANGELOG 0.4.0 |
| Agent 用 gpt-4.1-mini + create_react_agent + thread_id 记忆 | chatbot.py L16,L34,L35-36 |
| 双重历史：Gradio history 与 thread_id 状态并存 | chatbot.py L43-48 |
| ORM 分层 + Alembic 初始迁移，无 create_all | server/{models,schemas,crud,database}.py；server/alembic/versions/6ff8139a5180_*.py |
| 双 Base 冗余 + 旧 declarative 导入 | server/database.py L23；server/models.py L8 |
| 提交了两份 db 且 .gitignore 未忽略 *.db | 根/shopping_list.db、server/shopping_list.db；.gitignore |
| 无 auth / 无 LangSmith 接线 | grep 全仓；README.md L10,L16 |
| 整个仓库仅一个 commit | `git log --oneline` → 4ff50f2 |

---

## 9. 总结

这是一个**精巧、可读、能跑通**的"FastAPI → MCP → LangGraph Agent"教科书式 demo，核心价值在于把三者的接缝（FastAPI-MCP 自动转换、langchain-mcp-adapters 拉工具、create_react_agent 编排）展示得清清楚楚。但它明确是 demo 量级：缺测试、零鉴权、提交了 db、版本下限会踩 0.4 的 breaking、且有双 Base / 双重历史等小瑕疵。**结论：作为学习样例满分，作为生产起点需先落地第 7 节的 1–5 项。**
