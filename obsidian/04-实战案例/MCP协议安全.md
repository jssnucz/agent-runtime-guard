---
title: MCP协议安全
tags: [实战, 协议]
trust: unknown
source: Model Context Protocol 规范 / OWASP MCP Top 10（综合）
---

# MCP 协议安全

MCP（Model Context Protocol）是 Agent 调用外部工具/数据的事实标准，其安全问题的本质是 **IAM 错配**：协议本身提供了扩展点，但部署方常把"工具权限 = 人类权限"。

## 攻击面（对应 MCP Top 10）

| 风险 | 机制 | 对策 |
|---|---|---|
| MCP01 Token 泄露/未托管 | 静态 Token 存配置、长期有效、可被读取 | 短生命周期令牌 + 虚拟身份 + 轮换 |
| MCP02 权限蔓延 | 一个 server 聚合过多权限，最小权限缺失 | 工具级授权 + ReBAC（OpenFGA）+ 定期复审 |
| MCP03 工具投毒 | 恶意/被篡改的 server 发布带毒工具 | 来源校验、签名、沙箱隔离 |
| MCP07 认证/授权不足 | 仅认证不授权或鉴权缺失 | OAuth 2.1 + PKCE + RFC 8693 委托链 |
| MCP08 审计缺失 | 无调用日志，无法溯源 | 不可变审计 + 事件流 |
| 影子服务器 | 未注册的 MCP server 被 Agent 发现并连接 | 网关强制注册表 + 默认拒绝未知 server |
| 上下文过度共享 | 一个 server 的上下文被其他工具读取 | 上下文隔离 + 最小数据传递 |

## 网关视角的防御设计

所有 MCP 调用经网关代理：

```text
Agent → 本地 MCP 客户端 → 网关(代理/校验/审计) → 目标 MCP server
                           ├─ 身份断言（虚拟 Key → 映射权限）
                           ├─ 工具白名单 + 参数校验
                           ├─ 事件落库（cwd/session/trace）
                           └─ 处置（告警/脱敏/暂停/阻断）
```

网关把"协议层能力"变成"安全层策略"，无需改造各 MCP server——这也是本项目"可监控任意 Agent"的实现路径之一。

## 协议演进关注点

- MCP 官方将 **OAuth 2.1 + PKCE** 作为推荐认证方向（替代静态 Bearer）。
- 客户端必须校验 server 来源（manifest/证书），防影子服务器与投毒。
- 工具调用应支持结构化参数 schema 校验，阻断异常载荷。

## 关联

- 威胁：[[OWASP-MCP-Top10]] · [[OWASP-Agentic-Top10-2026]]（ASI04 供应链）
- 防御：[[Agent身份与最小权限]] · [[五层纵深防御]]
- 落地：[[Agent-Runtime-Guard]]
