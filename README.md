# Agent Runtime Guard

![CI](https://github.com/jssnucz/agent-runtime-guard/actions/workflows/ci.yml/badge.svg)

可监控任意 Agent 的运行安全平台：三层无侵入接入面（LLM 网关 / MCP 网关 / Hook 适配器）+ 检测-告警-处置闭环，专注**信息泄露**与**权限越界**。

> 完整方案见 [PROJECT_PLAN.md](./PROJECT_PLAN.md)。

## 架构总览

```mermaid
flowchart TB
    subgraph A["任意 Agent（改配置不改代码）"]
        A1["Claude Code / Codex"]
        A2["自研 Agent"]
        A3["低代码平台"]
    end
    subgraph G["三层无侵入接入面"]
        G1["LLM 流量网关<br/>虚拟 key / 转发 / 风险检测"]
        G2["MCP 工具网关<br/>透传 / 白名单 / 敏感拦截"]
        G3["Hook 适配器"]
    end
    subgraph S["共享状态 · SQLite"]
        S1["统一事件流"]
        S2["agent_state 暂停"]
        S3["policy 策略"]
    end
    subgraph C["安全闭环"]
        C1["检测引擎<br/>规则 / 污点 / 复核"]
        C2["处置：阻断 / 审批 / 降级"]
        C3["策略沙箱"]
    end
    subgraph W["控制台"]
        W1["总览 / 拓扑实时化"]
        W2["策略 / 时间旅行回放"]
    end
    A1 & A2 & A3 --> G1 & G2 & G3
    G1 --> S1
    G2 --> S1
    G1 --> C1
    G2 --> C1
    C1 --> C2
    C2 --> S2
    C3 --> S3
    S1 --> W1
    S2 --> W1
    S3 --> W2
    W1 --> S2
    W2 --> C3
```

## 目录结构

```
.
├── web/                      # 前端控制台（Next.js 16 + TS + Tailwind v4）
│   └── src/
│       ├── app/              # 路由（/ 总览 /events /agents /policy /replay /settings）
│       ├── components/       # 控制台组件（Shell/Topbar/Kpi/趋势图/拓扑/告警/回放…）
│       └── lib/              # 类型、模拟数据源、全局 AppContext
├── obsidian/                 # W8 Obsidian 知识库（威胁模型/防御框架/标准/实战，可 ingest 入 RAG）
├── backend/                  # 后端 API（FastAPI，骨架）
│   └── app/main.py
├── console-preview.html      # 单文件交互原型（设计验证用）
├── docker-compose.yml        # 占位编排
└── PROJECT_PLAN.md           # 项目方案书（Why/What/How/设计规范/里程碑）
```

## 本地运行

### 前端

```bash
cd web
npm install
npm run dev        # http://localhost:3000
npm test           # vitest 单元测试（10 个用例）
npm run lint       # eslint
```

### 一键部署（Docker）

```bash
docker compose up --build
# 前端 http://localhost:3000 · 后端 http://localhost:8000（默认 Mock LLM，无需外部 key）
# 接入真实模型：编辑 docker-compose.yml 中 backend 环境变量（UPSTREAM_*/AI_*）
```

### 后端（骨架，Python 3.13）

```bash
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### API 速览（W1 已实现）

演示用虚拟 Key：

| Agent | Key |
|---|---|
| 交易Agent | `grk-a1-demo` |
| 客服Agent | `grk-a2-demo` |
| 数据Agent | `grk-a3-demo` |

任意 OpenAI 兼容客户端把 `base_url` 指向 `http://localhost:8000/v1`、用虚拟 key 认证，即可接入监控：

```bash
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/v1/chat/completions \
  -H "Authorization: Bearer grk-a3-demo" -H "Content-Type: application/json" \
  -d '{"model":"mock","messages":[{"role":"user","content":"hi"}]}'
```

默认 `MOCK_LLM=1`（无需真实 key 体验全链路）。接入真实模型：
`UPSTREAM_BASE=https://api.deepseek.com/v1 UPSTREAM_KEY=sk-xxx UPSTREAM_MODEL=deepseek-v4-flash MOCK_LLM=0`

**AI 增强层模型选型（DeepSeek 方案）**：chat（语义研判/审批辅助）用 DeepSeek `deepseek-v4-flash`（JSON 输出、1M context、低成本）；embedding（知识库 RAG）DeepSeek 官方暂未提供，需独立配置（推荐硅基流动 `BAAI/bge-m3`）。完整配置见 `backend/.env.example`：

```bash
AI_BASE_URL=https://api.deepseek.com/v1   AI_API_KEY=sk-xxx   AI_CHAT_MODEL=deepseek-v4-flash
EMBED_BASE_URL=https://api.siliconflow.cn/v1   EMBED_API_KEY=sk-xxx   EMBED_MODEL=BAAI/bge-m3
GUARD_AI_SEMANTIC=1        # 启用 LLM 提示注入语义研判
```

已实现接口：`POST /v1/chat/completions`（网关转发/拦截）、`GET /api/events`（事件流）、`GET /api/agents`、`POST /api/agents/{id}/pause|resume`（Kill Switch，跨进程实时生效）、`POST /api/incident/demo`（演示事故）、`GET /api/mcp/policy`、`POST /api/policy/sandbox`（策略回放预览）+ `GET /api/policy/sandbox/current`、`GET /api/policy` + `POST /api/policy/apply`（共享策略实时下发）。

**W5 已完成**：策略存共享 `policy` 表（SQLite），控制台"应用策略"后，LLM 网关（风险阈值）与 MCP relay（白名单/敏感路径）**运行时实时生效**、跨重启持久；空表回退环境默认。

**W6 已完成**：侧栏路由化（/ 总览、/events、/agents、/policy、/replay 时间旅行回放、/settings）；全局状态收敛到 AppContext；回放页支持时间轴拖拽/播放/步进与事件详情。

**W7 已完成（AI 增强层）**：接入大模型（OpenAI 兼容，`AI_BASE_URL/AI_API_KEY`，无 key 自动 Mock 兜底）；知识库 RAG（`/kb` 页，文档分块向量化 + 检索，带可信/未知/高风险来源分级，内容可随时补充入库）；行为基线异常检测（`/api/analytics/run` 产出"异常行为"事件）；HITL 审批后端化（`/api/approvals*`，控制台真实数据闭环）；`GUARD_AI_SEMANTIC=1` 启用 LLM 提示注入语义研判。

**W8 已完成（Obsidian 知识库 + RAG 打通）**
**W9 已完成（PDF 对齐 · 智能降级/通知/记忆防护）**：策略新增 `sanitize_paths` 智能降级——命中脱敏路径的工具调用放行，但返回内容中的密钥/PII 自动打码（`OWASP-MCP-04 · SANITIZE`，控制台策略页可配置，沙箱回放预览 `would_sanitize`）；通用 webhook 通知（`notify.py`：飞书卡片/通用 JSON，`GUARD_WEBHOOK_URL` 配置，crit/warn 后台触发 + 60s 同源去重）；记忆防护（`/api/memories*`：记忆写入带来源元数据与信任分级、SHA-256 完整性校验检出篡改、按 agent/单条擦除，对应 PDF"记忆投毒"维度与 ASI06）。：新增 `obsidian/` 知识库——13 篇笔记覆盖 OWASP LLM Top 10 2025 / Agentic Top 10 2026 / MCP Top 10、五层纵深防御、提示注入防御（Spotlighting / CaMeL）、Agent 身份与最小权限（OAuth 2.1 + PKCE / RFC 8693 委托链 / ReBAC）、行为基线、监管框架（EU AI Act / NIST AI RMF / ISO 42001 / NCSC·CISA）与攻防实战。每篇 frontmatter 带 `trust` 来源分级；用 Obsidian 打开 `obsidian/` 即成为 vault，可用 `python scripts\ingest_obsidian.py`（支持 `--trust-min` / `--clear`，幂等）批量灌入项目 RAG，检索结果带可信度供安全决策参考。

**W3/W4 已完成**：控制台拓扑图由真实工具调用事件驱动（放行绿闪/拦截红闪/最近调用标签）；策略沙箱可在历史事件上回放候选策略预览影响；`backend/scripts/demo_agent.py` 生成演示流量。


### MCP 透明网关（W2 已实现）

把 Agent 的 MCP server 地址指向本网关，即可透明采集/管控工具调用（协议级透传，上游 server 零改动）：

```powershell
cd backend
$env:GUARD_AGENT_ID = "a3"                            # 关联 Agent 身份
$env:GUARD_UPSTREAM = "python -m app.demo_mcp_server" # 上游真实 MCP server
python -m app.mcp_gateway                             # stdio relay
```

策略（在 `tools/call` 上执行）：
- 工具白名单：`GUARD_ALLOW_TOOLS=read_file,send_message`（默认不含 `shell_exec`，调用即拦截）
- 敏感路径：`finance` / `薪资` / `.env` / `/var/secrets` 等（命中即拦截，`OWASP-MCP-04`）
- 密钥/PII 参数：命中即拦截（`OWASP-MCP-04`），低风险命中放行但打 `taint` 标记
- Kill Switch：`GUARD_PAUSED=1` 启动即拒绝所有工具调用

内置 demo server 含 3 个工具（`read_file` / `shell_exec` / `send_message`），自测：

```bash
cd backend
python tests\test_mcp_gateway.py   # 7/7：透传/白名单/敏感路径/密钥/暂停
```

> 状态同步：控制台"暂停/恢复"写入共享 `agent_state` 表，LLM 网关（每次请求）与 MCP relay（每次 tools/call）实时读取，一个按钮全停；状态跨重启持久。状态读取失败 fail-open（放行 + warn 事件）。

### Claude Code 监控（Hook 接入）

通过 Claude Code hooks 把真实 IDE 会话接入监控：

```powershell
cd backend
python scripts\install_claude_hook.py    # 写入 ~/.claude/settings.json（自动备份）
# 卸载：python scripts\install_claude_hook.py --uninstall
```

安装后每次 Claude Code 会话的 SessionStart/PreToolUse/PostToolUse/Stop 都会进入统一事件流；PreToolUse 由共享策略实时裁决——敏感路径（finance/薪资/.env 等）、密钥参数、风险超阈值、Agent 被暂停时返回 `block`，其余放行（fail-open 保证不阻塞）。控制台 Agent 列表出现"Claude Code（cc1）"，可一键暂停。

```bash
# 手动验证 hook 脚本（模拟 PreToolUse）
cd backend
echo '{"hook_event_name":"PreToolUse","tool_name":"Read","tool_input":{"file_path":"D:/finance/x.xlsx"}}' | python scripts\claude_hook.py
# -> {"decision": "block", "reason": "tool input touches sensitive path: finance"}
```

升级说明（v0.5）：hook 现捕获 **UserPromptSubmit**——用户提问以"用户输入"事件入库（默认**脱敏摘要 200 字符**，`GUARD_CC_STORE_FULL=1` 存全文）；所有 CC 事件带 **cwd（项目路径）与 session_id**，控制台事件流/时间旅行回放可查看"哪个项目、问了什么、做了什么"。

## 设计规范

- 深色安全运维台风格（Dark Security Console）
- 动效三原则：Skeleton 先行（图表渲染 <500ms）、动效并行不阻塞数据、动效即状态
- `prefers-reduced-motion` 全量降级；设置内提供"降低动效"开关
- 无障碍：告警流 `aria-live`、对比度 WCAG AA
