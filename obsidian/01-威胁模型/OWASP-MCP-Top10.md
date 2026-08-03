---
title: OWASP MCP Top 10
tags: [威胁模型, MCP]
trust: unknown
source: https://www.gravitee.io/blog/the-owasp-mcp-top-10-and-ai-iam-why-agents-need-identity-first-security
---

# OWASP MCP Top 10（模型上下文协议安全）

MCP（Model Context Protocol）是 Agent 连接工具的事实标准（2026 已是 Claude Desktop/Cursor/主流框架的通用工具协议）。OWASP MCP Top 10 编目"最可能危害 MCP 部署的十类风险"（工具投毒、影子 MCP server、上下文过度共享等）。2026 年初已针对 MCP server/client/基础设施提交 30+ CVE。

> 该清单仍属 beta 阶段，类别编号可能变动；实施时以 OWASP 最新版本为准。

## 已确认的风险类别（部分编号）

| 编号 | 风险 | 说明 |
|---|---|---|
| MCP01 | Token Mismanagement & Secret Exposure | 硬编码凭据、长生命周期 token 被注入/日志泄露 |
| MCP02 | Privilege Escalation via Scope Creep | 权限随时间越扩越大（作用域蔓延） |
| MCP07 | Insufficient Authentication & Authorization | 弱认证/无授权，无法最小权限与审计 |
| MCP08 | Lack of Audit & Telemetry | 工具调用无日志，事故无法溯源 |
| - | Tool Poisoning（工具投毒） | 恶意工具描述/参数诱导 Agent 执行危险操作 |
| - | Shadow MCP Servers（影子服务器） | 未受管的 MCP server 私自接入 |
| - | Context Over-Sharing（上下文过度共享） | 会话把不必要上下文透传给工具 |

## 核心结论

多数 MCP 风险源于**身份架构错配**：传统 IAM 面向"每服务一个身份"，而 Agent 需要**任务级身份、短生命周期令牌、委托链（RFC 8693）、按请求授权（如 OpenFGA/ReBAC）与不可变审计轨迹**。

## 与本项目的关系

- MCP01/MCP08 → 本项目虚拟 key + 统一事件流（agent_id/trace_id/cwd/session）
- MCP02 → 策略沙箱 + 实时下发（防止权限蔓延）
- Tool Poisoning → MCP 网关白名单 + 敏感路径/密钥拦截

## 关联

- [[MCP协议安全]] · [[Agent身份与最小权限]] · [[OWASP-Agentic-Top10-2026]] · [[Agent-Runtime-Guard]]
