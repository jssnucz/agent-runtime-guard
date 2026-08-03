# 设计：前端拓扑接真实事件 + 策略沙箱

> 日期：2026-08-03 ｜ 状态：已定稿（用户授权自行决策） ｜ 对应方案 W3/W4 增量

## 1. 目标

1. **前端拓扑接真实事件**：控制台拓扑图用 `/api/events` 中的真实工具调用驱动连线/节点动效，展示"谁在调什么工具、是否被拦"。
2. **策略沙箱**：在历史事件上回放候选策略（白名单/敏感路径/风险阈值），预览影响（会拦多少、告警多少、按 Agent 分布、样例），避免策略误伤业务。

## 2. 方案取舍

| 决策 | 选项 | 结论 |
|---|---|---|
| 拓扑数据源 | 从现有 /api/events 轮询派生 vs 新增 /api/topology | 派生（无新接口；字段已够用） |
| 沙箱回放位置 | 服务端重放 vs 客户端重放 | 服务端（单一数据源，规则与网关一致） |
| 策略应用 | 预览 vs 实时下发 | 本轮仅预览；实时应用需共享策略存储（独立增量） |
| 沙箱 UI 位置 | 总览页新面板 vs 侧栏路由 | 总览页面板（侧栏路由化是独立重构） |

## 3. Feature A：拓扑接真实事件

### 3.1 数据流

```
/api/events 轮询（已有） -> Topology(events) -> useMemo 派生：
  1. byAgent: {agentId: {ts, sev}}          -> agent->gateway 连线高亮/脉冲（6s 窗口）
  2. byTool:  {toolName: {ts, sev, eventId}} -> 工具节点 绿闪(放行)/红闪(拦截)；节点下"Xs 前"标签
  3. LLM 调用事件 -> 仅 agent 连线活动（无工具节点）
```

- 工具名解析：`msg` 中 `" :: "` 前段（如 `read_file`）；拦截事件按 `sev` 定色
- 动画重触发：节点用 `key={eventId}` 使 CSS 动画在事件更新时重放
- 模拟模式：sim 事件同样映射，演示不断档
- 暂停语义保留：暂停 Agent 连线置灰（已有）

### 3.2 组件改动

- `web/src/components/Topology.tsx`：新增 `events: EventItem[]` prop；派生 byAgent/byTool；渲染连线高亮、节点闪环、工具标签
- `web/src/app/page.tsx`：把 `events` 传给 Topology（live 与 sim 均传）
- `web/src/app/globals.css`：新增 `.edge-active`（更亮更快流动）、`.node-flash-ok/.node-flash-block`（1.2s 闪环）、工具标签样式
- `backend/scripts/demo_agent.py`（新增）：流量生成器——驱动 LLM 网关（正常/密钥触发）与 MCP relay（read_file 放行 / shell_exec 拦截 / 敏感路径拦截），供演示与联调

### 3.3 验证

- `npm run build` 通过；`test_mcp_gateway.py` 仍 8/8
- 手动：起 API + demo_agent -> 控制台拓扑随事件实时闪动；触发事故 -> 连线红闪

## 4. Feature B：策略沙箱

### 4.1 后端

- 新增 `backend/app/policy_sandbox.py`：
  - `replay(events, allow_tools, sensitive_paths, risk_threshold) -> dict`
  - 对 `action=="工具调用"` 事件判定：would_block = 工具不在白名单 或 命中敏感路径 或 risk >= threshold；would_alert = sev in (warn,crit) 或 risk>0
  - 聚合：total / would_block / would_alert / per_agent / examples(前5条被拦 msg)
- `main.py`：
  - `POST /api/policy/sandbox`：body {allow_tools, sensitive_paths, risk_threshold} -> replay(events.list_events(1000), ...)
  - `GET /api/policy/sandbox/current`：返回当前 ALLOWED_TOOLS / SENSITIVE_PATHS 供 UI 预填

### 4.2 前端

- 新增 `web/src/components/PolicySandbox.tsx`：挂载时 GET current 预填；工具勾选 + 敏感路径 chips + 风险阈值滑杆；"运行回放" -> POST sandbox -> 结果展示（大数字/按 Agent/样例）
- 后端不可达（sim 模式）-> 面板显示"需要后端数据"
- `page.tsx`：总览页底部新增 Panel "策略沙箱 · 影响分析"

### 4.3 验证

- `tests/test_policy_sandbox.py`：构造假事件 -> 白名单外工具/敏感路径/超阈值各拦一条；聚合计数正确
- API 测试：TestClient POST sandbox + GET current

## 5. 诚实边界

- 沙箱本轮只做"预览"；实时下发策略到运行中网关需共享策略存储（列入下一步）
- 拓扑工具解析依赖事件 msg 格式约定（<tool> :: ...）；脏数据解析失败则仅闪 agent 连线
- 回放范围：最近 1000 条事件（events.list_events(1000)）

## 6. 验收标准

- [ ] 控制台拓扑随真实工具调用实时闪动（放行绿/拦截红），暂停 Agent 仍置灰
- [ ] demo_agent 能产生稳定的真实流量供演示
- [ ] 策略沙箱可预览候选策略影响（数量 + 分布 + 样例）
- [ ] 后端新测试通过；test_mcp_gateway.py 回归 8/8；npm run build 通过
