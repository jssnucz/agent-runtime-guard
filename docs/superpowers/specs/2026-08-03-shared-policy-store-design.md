# 设计：共享策略存储 + 实时下发

> 日期：2026-08-03 ｜ 状态：已定稿（用户授权自行决策） ｜ 收尾闭环

## 1. 问题

策略沙箱只能"预览"；策略实际存在 `mcp_policy` 模块级常量（env 启动固化），MCP relay 无法在运行中切换，LLM 网关也不执行风险阈值拦截。目标：控制台"应用策略"后，运行中的网关**实时**采用新策略（白名单/敏感路径/风险阈值），且跨重启持久。

## 2. 方案取舍

| 决策 | 选项 | 结论 |
|---|---|---|
| 存储 | SQLite 共享 policy 表（单行 JSON） vs Redis pub/sub | SQLite（零新依赖、与 agent_state 同模式、调用时读 μs 级、实时生效、重启持久） |
| 读取 | 每次调用动态读 vs 启动缓存+轮询 | 动态读（relay 无需改动即可实时响应） |
| LLM 网关 | 仅记录 vs 执行风险阈值 | 执行阈值（prompt risk >= threshold -> 400 + crit 事件，策略跨网关一致） |
| API | GET/POST /api/policy + 沙箱接口改读共享策略 | 采用 |

## 3. 数据流

```
控制台"应用策略" -> POST /api/policy/apply -> policy 表（id=1, payload JSON）
        ├─ LLM 网关：每请求读 risk_threshold -> 超阈值 400
        └─ MCP relay：每次 tools/call 读 allow_tools/sensitive_paths -> 动态拦截
空表/损坏 -> 回退 env 默认（行为与现状一致）
```

## 4. 组件改动

### 4.1 新增 `backend/app/policy.py`

- `policy` 表：`id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT, updated_at TEXT`
- `get_policy() -> dict`：空表/JSON 损坏回退 `{allow_tools(env GUARD_ALLOW_TOOLS 默认), sensitive_paths(常量), risk_threshold=60}`
- `set_policy(allow_tools, sensitive_paths, risk_threshold) -> None`（UPSERT）
- 只依赖 stdlib，避免循环导入（默认值定义在本模块）

### 4.2 `backend/app/mcp_policy.py` 重构为动态门面

- `get_allow_tools()` / `get_sensitive_paths()` -> `policy.get_policy()`
- `check_tool(name)` / `hits_sensitive(text)` 每次调用读库（删除模块级常量缓存）

### 4.3 `backend/app/gateway.py`

- 风险检测后：`risk >= policy.get_policy()["risk_threshold"]` -> 记 crit 事件 + HTTP 400

### 4.4 `backend/app/main.py`

- `GET /api/policy` -> `policy.get_policy()`
- `POST /api/policy/apply`（body 同 SandboxRequest）-> `set_policy` -> 返回新策略
- `GET /api/mcp/policy` 与 `GET /api/policy/sandbox/current` 改读共享策略

### 4.5 前端 `web/src/components/PolicySandbox.tsx`

- 新增"应用策略"按钮 -> `POST /api/policy/apply` -> 内联反馈"已生效并实时下发"（数秒后消失）

## 5. 边界与错误处理

- 空表/JSON 损坏 -> env 默认（与现状一致）
- 策略持久跨重启
- 每次调用读库失败（sqlite 锁）-> fail-open + 沿用上次有效策略（get_policy 内部捕获）

## 6. 测试

- `tests/test_policy.py`：默认回退 / set 后 get / 持久化 / check_tool 动态变化 / hits_sensitive 随存储变化
- `tests/test_llm_sync.py`：追加阈值用例（threshold=30 拦 PII，threshold=100 放行）
- `tests/test_policy_sandbox.py`：追加 GET /api/policy 与 POST /api/policy/apply 断言
- `tests/test_mcp_gateway.py`：回归 8/8（relay 经 GUARD_DB 读共享 policy 表）

## 7. 验收标准

- [ ] 控制台改策略 -> 运行中 MCP relay 下一次 tools/call 立即生效（不用重启）
- [ ] LLM 网关按阈值拦截（400 + crit 事件）
- [ ] 策略跨重启保持
- [ ] 四套后端测试全绿；npm run build 通过
