# LangGraph FastAPI MCP Server Demo

这是一个示例项目：它把一个购物清单（shopping list）的 FastAPI 应用变成一个 MCP Server，并把一个基于 LangGraph 的聊天机器人连接到该 MCP Server，从而可以通过聊天来管理用户的购物清单。

[![Watch the video](docs/langgraph-fastapi-mcp-server-demo.jpg)](https://davidkiss.github.io/langgraph-fastapi-mcp-server-demo/docs/langgraph-fastapi-mcp-server-demo.mp4)

## ⚠️ 已并入 APP 仓（langgraph-ollama-hands-on）

本目录自 2026-12-24 起以 **git subtree** 方式并入 APP 仓的 `projects/fastapi-mcp-demo/`，
**上游历史完整保留**（未 flatten）：可在 APP 仓追溯
`git log --oneline 910faa7^1..910faa7^2`（或 `git log --oneline bc527b4 --not 2f40081`），
可见 DEMO 的 `bc527b4` / `4ff50f2` 等 9 个原始提交。

### 阶段二之后：本目录只是「参考快照」

主线能力已统一到 APP 自己的分层，**本目录不再是可以直接跑的子系统**：

- shopping-list 能力已迁到 APP：`app/models/shopping.py`、`app/schemas/shopping.py`、
  `app/services/shopping.py`、`app/api/v1/shopping_lists.py`、`app/data/db.py`；
- APP 自己被 fastapi-mcp 暴露成 MCP Server（`app/mcp/expose.py`，挂 `/mcp`），
  APP 自己的 Agent 再经 SSE 消费它（`app/mcp/client.py` 的 `self` server）→ 闭环；
- **不要在本仓跑 `uv sync`**：本目录的 `pyproject.toml` / `uv.lock` 只是原始 DEMO 的历史快照，
  依赖真源是 APP 根 `poetry.toml` + `poetry.lock`（双锁并存结论见
  [docs/合并fastapi-mcp-demo.md](../../docs/合并fastapi-mcp-demo.md)）；
- 本目录下的运行时数据文件（`shopping_list.db`、`server/shopping_list.db`）已从版本库移除
  并 gitignore；目录内的 `server/` 只作为「原始实现参考」，不要往里加业务。

### 阶段一（历史合入）时做的适配

- **依赖以 APP 根目录为准**：安装与版本一律看 APP 根 `pyproject.toml` + `poetry.lock`。
- **API 已适配到 LangChain 1.x**：Agent 创建由旧的
  `langgraph.prebuilt.create_react_agent(llm, tools, prompt=...)`
  改为 `langchain.agents.create_agent(llm, tools, system_prompt=...)`；
  Gradio 6 移除了 `type="messages"`（现为默认且唯一模式），故 chatbot 里删掉该参数。
  其余行为（prompt、MCP SSE 连接 `http://localhost:8000/mcp`）保持不变。
- **在 APP 仓中跑原始 DEMO（仅供对照）**（以 APP 根目录为工作目录）：

  ```bash
  poetry install
  cp projects/fastapi-mcp-demo/.env.example projects/fastapi-mcp-demo/.env  # 填占位符→真实 key（.env 不入库）
  poetry run uvicorn server.main:app --port 8000 --app-dir projects/fastapi-mcp-demo
  poetry run python projects/fastapi-mcp-demo/chatbot.py
  ```

- **门禁豁免**：`projects/` 已在 APP 的 `scripts/check_layout.py` 中显式豁免（第三方子树，
  自带布局与依赖声明，本仓 `app/` 规则不适用）。

> 下面以下内容是 **原始独立 DEMO 仓** 的说明（`uv sync` 等），保留作对照参考。

## 技术栈

- **[FastAPI](https://fastapi.tiangolo.com/)**：一个现代、快速（高性能）的 Python 3 Web 框架，用于构建 API
- **[FastAPI-MCP](https://fastapi-mcp.tadata.com/)**：一个开源库，可把你的 FastAPI 端点暴露为 Model Context Protocol (MCP) 工具（支持鉴权）
- **[MCP (Model Context Protocol)](https://www.anthropic.com/news/model-context-protocol)**：一个开放协议，用于在 AI 模型与外部数据源或工具之间实现无缝交互
- **[LangChain](https://langchain.com/)**：一个开源框架，帮助开发者构建由大语言模型（LLM）驱动的应用
- **[LangGraph](https://langgraph.dev/)**：LangChain 推出的开源框架，用于以图（graph）架构构建和管理复杂的 AI Agent
- **LLM（OpenAI 兼容接口）**：默认使用 [MiniMax](https://platform.minimax.cn/) 的 `MiniMax-M3.1-Flash`，也可通过 `.env` 切换到其他 OpenAI 兼容服务商（DeepSeek / Kimi / 通义千问 / 智谱等）
- **[Gradio](https://gradio.app/)**：一个流行的开源库，用于为机器学习模型构建 Web 界面。本项目使用 Gradio 为聊天机器人创建 Web 界面。
- **[LangSmith](https://smith.langchain.com/)**：LangChain 推出的开源框架，用于追踪和监控 LLM 应用。
- **[uv](https://github.com/conda-forge/uv)**：一个快速的 Python 包管理器，可作为 `pip`、`conda` 和 `virtualenv` 的直接替代品。

## 快速开始

### 1. 安装 `uv`

如果尚未安装，请按照[此处](https://docs.astral.sh/uv/getting-started/installation/)的说明安装 `uv`。

### 2. 安装依赖

```bash
uv sync
```

### 3. 配置大模型（OpenAI 兼容接口）

本项目通过**任意 OpenAI 兼容接口**调用 LLM，服务商 / 模型 / 密钥全部由 `.env` 里的三个变量控制，**换服务商无需改代码**。在项目根目录创建 `.env` 文件（下面默认示例用 MiniMax）：

```bash
# .env
LLM_BASE_URL=https://api.minimax.cn/v1
LLM_MODEL=MiniMax-M3.1-Flash
LLM_API_KEY=your-api-key
```

> 换其他服务商只需替换这三行，例如 DeepSeek：`LLM_BASE_URL=https://api.deepseek.com/v1`、`LLM_MODEL=deepseek-chat`。更多示例见 `.env.example`。
> 注：服务端 `server/` 本身不需要任何 key；只有运行聊天机器人 `chatbot.py` 才需要。

### 4. 运行 FastAPI 应用

```bash
uv run uvicorn server.main:app --host 0.0.0.0 --port 8000 --reload
```

在 `http://localhost:8000/docs` 试用 FastAPI 应用

### 5. 运行聊天机器人

```bash
uv run chatbot.py
```

聊天机器人将在 `http://localhost:7860` 可用

## 使用示例

在聊天机器人中试试这些示例查询：

- "我需要买一个西瓜"
- "我的购物清单里有什么？"
- "帮我加上意大利面和番茄酱"
- "我刚买了西瓜"
- "把番茄酱去掉"
- "我还想再要一份意大利面"

## 依赖

- **LangGraph**：用于创建 ReAct Agent
- **Gradio**：用于聊天界面
- **LangChain OpenAI**：用于语言模型集成
- **LangChain Core**：用于工具定义
- **FastAPI**：用于 MCP Server
- **SQLAlchemy**：用于数据库操作

## 许可证

本项目开源，采用 MIT 许可证。
