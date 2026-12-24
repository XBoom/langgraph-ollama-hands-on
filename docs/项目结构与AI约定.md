# 项目结构与 AI 约定

> 解决两件事：①代码放哪；②AI 持续改代码时如何仍守规矩。  
> 机器入口：`AGENTS.md` · `.cursor/rules/` · `scripts/check_layout.py`。

---

## 1. 为什么「只靠 README」挡不住 AI 漂移？

| 手段 | 作用 | 局限 |
|---|---|---|
| 口头 / 聊天里提醒 | 当轮有效 | 下轮会话忘光 |
| README / docs | 人可读 | AI 不一定打开；无强制力 |
| **Cursor Rules / AGENTS.md** | 每轮自动注入 | 只约束「读到规则的 Agent」 |
| **目录边界** | 减少乱放文件 | 仍可硬塞 |
| **门禁脚本 / 测试** | 违例失败 | 要写进习惯与 CI |

结论：**规则（给模型）+ 结构（给落点）+ 门禁（给机器）** 三层一起。

---

## 2. 本仓目标目录（标准 FastAPI 分层）

```text
langgraph-ollama-hands-on/
├── AGENTS.md
├── .cursor/rules/
├── scripts/check_layout.py
├── app/                         # ★ 唯一业务包
│   ├── main.py                  # FastAPI 工厂 / ASGI 入口（同时挂 /mcp）
│   ├── api/                     # 路由层（HTTP）
│   │   ├── deps.py
│   │   └── v1/                  # health / chat / shopping_lists …
│   ├── core/                    # 配置、跨层基础设施
│   │   └── config.py            # Settings（pydantic-settings）
│   ├── schemas/                 # 请求/响应 Pydantic 模型
│   ├── services/                # 服务层（编排 Agent / 用例 / shopping 业务）
│   ├── models/                  # SQLAlchemy 2.0 ORM 模型（表结构）
│   ├── data/                    # 数据层（db.py 基础设施 / fixture / 语料 / RAG store）
│   │   ├── db.py                # async engine + sessionmaker + Base + get_db
│   │   ├── weather.py
│   │   ├── policy.py
│   │   └── rag/corpus/
│   ├── agents/                  # LangGraph 图 + 本地 @tool
│   ├── mcp/                     # MCP client + stdio servers + expose.py（自曝 MCP）
│   ├── cli/                     # 人机入口（demo / mcp / rag / eval）
│   └── eval/                    # 黄金集与 runner 逻辑
├── agent/                       # 仅兼容 shim → 转发到 app.*（勿长业务）
├── projects/                    # 第三方子树快照（git subtree），门禁显式豁免
├── docs/
├── tests/
├── data/                        # 运行时 SQLite（shopping.db），gitignore
├── traces/                      # gitignore
└── rag_store/                   # gitignore
```

### 职责边界（依赖方向）

```text
api → services → agents / data / mcp / models
cli → services / agents / mcp / data / eval
schemas ← api / services
models ← data.db.Base（只放表结构，不写业务）
core ← 各层（配置）
```

| 包 | 可以 | 不可以 |
|---|---|---|
| api | 路由、依赖注入、HTTP 状态码 | 直接拼 LangGraph、复制 fixture |
| services | 用例编排、调 agent/data | 定义 FastAPI Router |
| agents | create_agent、middleware、@tool | 起 HTTP、复制政策长文 |
| data | fixture、语料、向量库、engine/Base | 暴露 HTTP、藏业务编排 |
| models | 表结构（SQLAlchemy 2.0） | 写业务逻辑、直接碰 HTTP |
| mcp | list/call、stdio server、自曝 MCP | 第二套天气/政策真相 |
| eval | 断言与黄金集 | 顺便大改默认 graph 行为 |
| cli | 人机入口 | 藏业务逻辑（下沉到 services/agents） |
| agent/ | **仅**兼容 re-export | 新增真实实现 |
| projects/ | 第三方历史快照 | 往里加主线业务 |

---

## 3. AI 守规栈

```text
WorkSpace/AGENTS.md → 本仓 AGENTS.md → .cursor/rules → 本文件
    → scripts/check_layout.py → pytest
```

### 操作清单

1. 读 `AGENTS.md` + 本文件 + `docs/待办.md`。  
2. `git checkout develop && git checkout -b feature/<topic>`。  
3. **新代码只进 `app/`**；`agent/` 只做转发。  
4. `poetry run python scripts/check_layout.py`  
5. `poetry run python -m pytest -m 'not integration' -q`  
6. 更新 docs 锚点与待办。  
7. 合入 `develop`；**push 交给用户**。

---

## 4. 门禁红线

- 仓库根不得新增业务 `*.py`。  
- `app/` 根仅 `main.py` + `__init__.py`；一层目录须在 allowlist。  
- 必须存在 `app/{api,core,schemas,services,data,agents}/`。  
- `agent/` 不得再长新业务模块或子包。

---

## 5. 相关待办

见 [待办.md](./待办.md) 中 `fastapi-layout` / `layout-*` 条目。
