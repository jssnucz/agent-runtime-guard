---
title: Home
tags: [moc]
trust: high
---

# 🏠 AI Agent 安全知识库

> 面向 **AI Agent 安全** 的个人知识库，配套项目 [Agent Runtime Guard](../04-实战案例/Agent-Runtime-Guard.md)。
> 用 Obsidian 打开本目录即成为 vault；内容可通过 `backend/scripts/ingest_obsidian.py` 批量入库项目 RAG 检索（带来源分级）。

## 🧭 导航

- **威胁模型**
  - [[威胁全景]] — Agent 威胁为什么与传统安全不同
  - [[OWASP-LLM-Top10-2025]] — 大模型应用十大风险
  - [[OWASP-Agentic-Top10-2026]] — 智能体十大风险（ASI01-10）
  - [[OWASP-MCP-Top10]] — MCP 工具层十大风险
- **防御框架**
  - [[五层纵深防御]] — 准入/输入/执行/决策/审计
  - [[提示注入防御]] — Spotlighting / 确定性策略 / 输入隔离
  - [[Agent身份与最小权限]] — Agentic IAM、虚拟身份、委托链
  - [[行为基线与异常检测]] — 决策层异常发现
- **标准与规范**
  - [[监管与治理框架]] — EU AI Act / NIST AI RMF / ISO 42001 / NCSC·CISA
- **实战与生态**
  - [[Agent-Runtime-Guard]] — 本项目实现映射
  - [[红队测试方法论]] — 攻防实战
  - [[MCP协议安全]] — 协议层攻击面

## 🏷 信任分级约定

每篇笔记 frontmatter 含 `trust` 字段，与项目 RAG 的来源分级一致：

| trust | 含义 | 示例 |
|---|---|---|
| `high` 可信 | 权威官方 / 同行评审 / 本项目实现 | OWASP、NCSC、CISA |
| `unknown` 未知 | 社区、厂商博客、个人设计稿 | Gravitee、Modulos、PDF 设计 |
| `low` 高风险 | 低置信 / 需核实 | 待验证的二手转述 |

## 🔗 与本项目的关系

知识库内容 → `ingest_obsidian.py` → 项目 RAG（`/kb` 检索）→ 带可信度标记的检索结果 → 供 Agent 安全决策参考。
