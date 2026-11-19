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

结论：**规则（给模型）+ 结构（给落点）+ 门禁（给机器）** 三层一起，才接近「始终按规则执行」。

---

## 2. 本仓目标目录（渐进，不一次大爆炸）

```text
langgraph-ollama-hands-on/
├── AGENTS.md                 # 本仓 AI/人入口
├── .cursor/rules/            # Cursor 强制上下文
├── scripts/check_layout.py   # 布局门禁
├── agent/                    # 运行时包（过渡期扁平 + 目标分包）
│   ├── core/                 # 目标：graph / middleware
│   ├── tools/                # 目标：registry + 本地工具
│   ├── mcp/                  # 目标：server/client/demo
│   ├── rag/                  # 目标：检索 + rag_data
│   ├── eval/                 # 目标：黄金集 + run
│   └── cli/                  # 目标：demo / mcp_demo / rag_demo
├── docs/                     # 对照说明（非独立公众号文）
├── tests/
├── traces/                   # gitignore
└── rag_store/                # gitignore
```

**过渡策略**：现有 `agent/*.py` 可继续演进；**新增**文件优先进目标子包。拆包时用再导出保住 `python -m agent.*` 命令。

### 职责边界

| 包 | 可以 | 不可以 |
|---|---|---|
| tools | `@tool`、注册表、fixture | 起 MCP 进程、建向量库 |
| mcp | list/call、stdio/HTTP server | 复制政策长文第二真相 |
| rag | 切块、向量、retrieve tool | 替代 MCP 协议课 |
| eval | 断言与黄金集 | 改生产 graph 默认行为「顺便」大改 |
| cli | 人机入口 | 藏业务逻辑（逻辑下沉到上列包） |

---

## 3. AI 守规栈（本仓已落地）

```text
WorkSpace/AGENTS.md          → 工作区总路由（Git Flow、台账…）
    ↓
本仓 AGENTS.md               → 打开仓库先读
    ↓
.cursor/rules/*.mdc          → Cursor 每轮注入（always + glob）
    ↓
docs/项目结构与AI约定.md      → 详解与目标树
    ↓
scripts/check_layout.py      → 提交前/PR 可跑的硬检查
    ↓
pytest                       → 行为回归
```

### 写给「下一个 Agent」的操作清单

1. 读 `AGENTS.md` + 本文件 + `docs/待办.md`。  
2. `git checkout develop && git checkout -b feature/<topic>`。  
3. 按职责改文件；单一真相表（天气/政策）不复制。  
4. `poetry run python scripts/check_layout.py`  
5. `poetry run python -m pytest -m 'not integration' -q`  
6. 更新 docs 锚点与待办状态。  
7. 合入 `develop`；**push 交给用户**。

---

## 4. 可机器校验的红线（示例）

`check_layout.py` 当前检查：

- 仓库根目录不得新增业务 `*.py`（除已允许的极少入口若有）。  
- `agent/` 根目录文件名须在**允许清单**内（防止无限平铺）；新模块应进子包。  
- 禁止提交路径命中 `traces/`、`rag_store/`、`.venv/`（由 gitignore 配合）。

以后可加：ruff、import-linter（包依赖单向）、CI workflow——需要时再加，避免学习仓过重。

---

## 5. 和「不断写代码」的关系

| 风险 | 对策 |
|---|---|
| 会话失忆 | Rules `alwaysApply` + AGENTS 短入口 |
| 文件乱丢 | 目标树 + allowlist 门禁 |
| 复制第二真相 | 规则写死 fixture 路径 |
| 文档与代码分叉 | 「改行为必改 docs 锚点」写进 always 规则 |
| 范围膨胀 | 待办优先级；一次一个 feature 分支 |

**结构优化 ≠ 立刻微内核拆完**；先钉规则与门禁，再按待办 `layout-split-*` 渐进搬家。

---

## 6. 相关待办

见 [待办.md](./待办.md) 中 `layout-*` / `ai-guard-*` 条目。
