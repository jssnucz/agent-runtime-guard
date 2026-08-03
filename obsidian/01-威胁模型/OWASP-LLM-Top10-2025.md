---
title: OWASP LLM Top 10 2025
tags: [威胁模型, 标准]
trust: high
source: https://www.indusface.com/learning/owasp-top-10-llm/
---

# OWASP Top 10 for LLM Applications 2025

面向"纯 LLM 应用（对话 / RAG）"的十大风险分类（OWASP GenAI Security Project 维护）。智能体系统在此基础上叠加 [[OWASP-Agentic-Top10-2026]]。

## 清单

| 编号 | 风险 | 说明 |
|---|---|---|
| LLM01 | Prompt Injection 提示注入 | 恶意指令注入，诱导模型偏离预期行为 |
| LLM02 | Sensitive Information Disclosure 敏感信息泄露 | 模型泄露 PII、密钥等敏感数据 |
| LLM03 | Supply Chain Vulnerabilities 供应链漏洞 | 依赖、模型、插件被投毒或含漏洞 |
| LLM04 | Data and Model Poisoning 数据与模型投毒 | 训练/微调/检索数据被污染 |
| LLM05 | Improper Output Handling 输出处理不当 | 输出未校验导致注入下游（XSS/命令执行等） |
| LLM06 | Excessive Agency 过度自主 | Agent/工具被授予超出需要的权限 |
| LLM07 | System Prompt Leakage 系统提示泄露 | 系统指令被诱导泄露 |
| LLM08 | Vector and Embedding Weaknesses 向量库弱点 | 检索增强被投毒或弱实现 |
| LLM09 | Misinformation 错误信息 | 输出错误但看似可信 |
| LLM10 | Unbounded Consumption 资源失控 | 无限制消耗计算/配额（成本攻击） |

> 注：上表为业界通行版本，实施前请以 OWASP 官方仓库最新清单为准。

## 与本项目的关系

- LLM01/LLM02 → 本项目 LLM 网关风险检测 + 语义研判
- LLM06 → Kill Switch / 最小权限 / 策略实时下发
- LLM10 → 成本/延迟指标采集

## 关联

- [[威胁全景]] · [[OWASP-Agentic-Top10-2026]] · [[OWASP-MCP-Top10]]
