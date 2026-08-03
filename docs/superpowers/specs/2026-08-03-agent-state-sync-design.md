# 设计：跨进程 Kill Switch 状态同步

> 日期：2026-08-03 ｜ 状态：已定稿（用户授权自行决策） ｜ 对应方案 W3

## 1. 问题

- 控制台"暂停/恢复"目前只作用于 API 进程内存（`keys.py`），运行中的 MCP relay 是启动时快照（`GUARD_PAUSED`），无法实时响应。
- 目标：控制台一个按钮，实时掐停该 Agent 的 LLM 网关与所有运行中的 MCP relay；状态跨重启持久。

## 2. 方案对比

| 方案 | 机制 | 优点 | 缺点 | 结论 |
|---|---|---|---|---|
| A. SQLite 共享状态表 | 新增 `agent_state` 表，与事件同库；调用时按需读 | 零新依赖、与现有架构一致、重启持久、毫秒级生效 | 无推送（调用时检查，无感知延迟） | **采用** |
| B. Redis pub/sub | API 发布，relay 订阅 | 实时推送、可扩展 | 需引入 Redis 服务，本机运行负担重 | 未来可选 |
| C. JSON 文件轮询 | 状态文件 + 轮询 | 最简单 | 锁/并发脆弱 | 不采用 |

## 3. 架构与数据流

```
控制台暂停 ──POST /api/agents/a3/pause──▶ state.set_paused(a3, True)
                                             │ 写入 agent_state 表（SQLite, WAL）
        ┌────────────────────────────────────┤
        ▼                                    ▼
 LLM 网关（每次 chat 请求读状态→403）    MCP relay（每次 tools/call 读状态→拦截）
```

## 4. 组件改动

### 4.1 新增 `backend/app/state.py`

- `get_paused(agent_id) -> bool`：默认 `False`；表不存在视为未暂停（幂等初始化）
- `set_paused(agent_id, paused) -> None`：UPSERT + `updated_at`
- 同库 `guard_events.db`，`PRAGMA journal_mode=WAL`，短事务

### 4.2 `backend/app/keys.py`

- 移除内存 `paused` 权威（`Agent.paused` 字段删除）
- 保留静态注册表（key → Agent 映射）
- `list_agents()` 每项 `paused` 改从 `state.get_paused` 读取

### 4.3 `backend/app/gateway.py`

- `handle_chat` 中暂停判断：`agent.paused` → `state.get_paused(agent.id)`

### 4.4 `backend/app/mcp_gateway.py`

- `tools/call` 暂停判断：`agent.paused` → `state.get_paused(agent.id)`
- 删除 `GUARD_PAUSED` 启动快照逻辑

### 4.5 `backend/app/main.py`

- `pause_agent` / `resume_agent` 改调 `state.set_paused`（响应结构不变）

### 4.6 前端

- 无改动（已调 `/api/agents/{id}/pause|resume`）

## 5. 边界与错误处理

- 状态表不存在 → 视为未暂停（幂等初始化建表）
- SQLite 并发：WAL + 短事务
- 状态读取失败（DB 锁等）→ **fail-open**（放行并记 warn 事件，保证 Agent 可用性）
- 状态跨进程、跨重启持久（Kill Switch 不应因重启失效）

## 6. 测试

- `tests/test_state.py`：get/set 幂等、持久化（重开连接仍读到）
- `tests/test_mcp_gateway.py`：暂停场景改为先 `state.set_paused` 再起 relay → `tools/call` 被拦；resume 后放行
- `tests/test_state_sync.py`：跨进程验证（写状态 → LLM 网关 403 + relay 拦截）
- 手动：起 API + relay，curl pause → relay 拒绝

## 7. 验收标准

- [ ] 控制台"暂停"后，运行中的 MCP relay 下一次 `tools/call` 被拦截
- [ ] 控制台"恢复"后，relay 正常放行
- [ ] LLM 网关 chat 请求同步 403
- [ ] 重启 API/relay 后暂停状态保持
- [ ] 现有 7 项 relay 测试仍通过（暂停场景改用共享状态）
