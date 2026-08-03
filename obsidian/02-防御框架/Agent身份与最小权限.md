---
title: Agent身份与最小权限
tags: [防御框架, IAM]
trust: high
source: CISA Agentic AI 指南 / OAuth 2.1 / RFC 8693 / OpenFGA（综合）
---

# Agent 身份与最小权限

Agent 安全的根因之一是把"人类身份 + 长期凭据"直接交给 Agent：权限过大、不可撤销、无法审计。方向是给每个 Agent 独立身份、短生命周期凭据、按委托链收敛权限。

## CISA 五类 Agent 风险（身份相关摘录）

| 类别 | 含义 | 对应措施 |
|---|---|---|
| Privilege 特权 | 过度授权导致越权 | 最小权限、动态授权 |
| Design & Configuration 设计配置 | 默认不安全配置 | 安全默认值、配置校验 |
| Behavioral 行为 | 行为偏离预期 | 行为基线 + 异常检测 |
| Structural 结构 | 供应链/多 Agent 结构风险 | 来源验证、隔离 |
| Accountability 问责 | 无法追溯责任 | 全链路审计、委托链记录 |

## 关键机制

### 1. Agent 虚拟身份（短生命周期）
- 每个 Agent/会话签发独立身份与凭据，不用个人长期 Token。
- 凭据 TTL 短 + 可撤销；Kill/暂停即吊销。
- 本项目：虚拟 Key 机制（`/api/keys`）——Agent 持虚拟 Key，网关侧映射权限。

### 2. OAuth 2.1 + PKCE（协议层）
- 用 OAuth 2.1（合并授权码 + PKCE，弃用隐式流）做 Agent 接入授权。
- MCP 生态方向：`OAuth 2.1 + PKCE` 取代静态 Bearer Token（对标 MCP01 Token 泄露）。

### 3. 委托链（RFC 8693 Token Exchange）
- Agent 调用子 Agent / 工具时做**令牌交换**，传递完整委托链（谁 → 授权给谁 → 什么权限 → 何时过期）。
- 审计时可完整回答"这次操作是谁的哪个身份链触发的"（对应 ASI03 / MCP08）。

### 4. 细粒度授权：ReBAC（OpenFGA）
- 用关系型授权（ReBAC）表达"Agent A 可对资源 X 执行动作 Y，因为角色 R"，比硬编码 ACL 更可扩展、可审计。
- 对应 MCP02 权限蔓延的对策：授权集中管理 + 定期权限复审。

## 最小权限落地清单

1. 默认拒绝：未显式授权的工具/资源一律拒绝。
2. 工具级权限：按工具 + 参数模式授权（如只允许写 `/tmp` 下文件）。
3. 凭据短生命周期 + 自动轮换 + 可撤销。
4. 每次调用附带身份断言与委托链，写入审计。

## 关联

- 威胁：[[OWASP-Agentic-Top10-2026]]（ASI03）· [[OWASP-MCP-Top10]]（MCP01/02/07）
- 落地：[[Agent-Runtime-Guard]] · 监管：[[监管与治理框架]]
