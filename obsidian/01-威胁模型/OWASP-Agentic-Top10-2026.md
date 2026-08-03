---
title: OWASP Agentic Top 10 2026
tags: [威胁模型, 标准]
trust: high
source: https://docs.modulos.ai/frameworks/owasp-top-10-agentic/index
---

# OWASP Top 10 for Agentic Applications 2026（ASI01-ASI10）

2025-12-09 由 OWASP GenAI Security Project 发布，专为"会规划、用工具、持久化记忆、多 Agent 协作"的自主智能体设计的风险分类（社区维护，无法律效力）。

## 十大风险

| 编号 | 风险 | 要点 |
|---|---|---|
| ASI01 | Agent Goal Hijack 目标劫持 | 对手重定向 Agent 的计划/目标（注入的行动后果版） |
| ASI02 | Tool Misuse 工具滥用 | 合法工具被以未授权方式调用（参数/时序越界） |
| ASI03 | Identity & Privilege Abuse 身份与权限滥用 | 身份/凭据/委托权限被复用或提升 |
| ASI04 | Agentic Supply Chain 供应链 | 第三方工具/MCP server/技能/预置 Agent 携带暴露 |
| ASI05 | Unexpected Code Execution 意外代码执行 | 沙箱边界被突破，任意代码执行 |
| ASI06 | Memory & Context Poisoning 记忆与上下文投毒 | 持久记忆/检索/上下文被塑造成误导后续步骤 |
| ASI07 | Insecure Inter-Agent Communication 不安全 Agent 间通信 | 消息被伪造/重放/未认证 |
| ASI08 | Cascading Failures 级联失效 | 单 Agent 故障/沦陷快速扩散 |
| ASI09 | Human-Agent Trust Exploitation 人机信任利用 | 人类过度信任 Agent 输出而做出有害动作 |
| ASI10 | Rogue Agents 失控 Agent | Agent 因设计缺陷/漂移/沦陷而在策略外运作 |

## 治理要点（摘）

- ASI01/ASI02 → 自主循环硬上限、计划校验点、不可逆操作审批门
- ASI03 → 每次调用身份断言、短生命周期令牌、审计委托链
- ASI05 → 默认隔离、最小网络出口、代码执行能力按特权功能评审
- ASI06 → 每次记忆写入带来源元数据、遗忘窗口、按真实值定期评估
- ASI08 → 每边界限流、工具调用熔断、爆炸半径上限、可观测性
- ASI10 → 每 Agent 遥测、行为基线、异常告警、**一键 Kill Switch**、去激活流程

## 与本项目的关系

本项目实现集中覆盖 **ASI02/ASI03/ASI10**（工具白名单与拦截、虚拟身份与暂停、行为基线 + Kill Switch），并部分覆盖 ASI01/ASI06/ASI08（事件追溯、污染标记、限流基础）。

## 关联

- [[威胁全景]] · [[OWASP-LLM-Top10-2025]] · [[行为基线与异常检测]] · [[Agent-Runtime-Guard]]
