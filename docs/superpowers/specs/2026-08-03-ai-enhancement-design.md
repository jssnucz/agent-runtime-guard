# 设计：AI 增强层（LLM 语义研判 + 知识库 RAG + 行为基线 + HITL）

> 日期：2026-08-03 ｜ 状态：已定稿（用户授权自行决策） ｜ 对照《AI Agent安全架构设计》PDF 补齐差距

## 1. 目标

对照五层防御体系补齐四块：输入层（LLM 提示注入语义研判 + 知识库来源分级检索）、决策层（行为基线异常检测 + HITL 审批后端化）。知识库内容由用户后续补充，本期只建基础设施。

## 2. 组件

### 2.1 `app/llm.py`（接入大模型统一客户端）
- `chat_json(messages, schema_hint) -> dict`：OpenAI 兼容 `/chat/completions`；配置 `AI_BASE_URL/AI_API_KEY/AI_CHAT_MODEL`
- `embed(texts) -> list[list[float]]`：`/embeddings`；配置 `AI_EMBED_MODEL`
- 无 key / 请求失败 → **Mock 兜底**（确定性，fail-open，离线可测）
- `classify_prompt(text) -> dict {score, verdict, reason}`：提示注入语义研判；无 key 时启发式兜底

### 2.2 `app/kb.py`（知识库，来源分级）
- 表：`kb_docs(id, title, source, trust, created)`、`kb_chunks(id, doc_id, idx, text, trust, vector)`
- `trust` ∈ {high 可信, unknown 未知, low 高风险}
- `ingest(title, source, trust, text) -> doc_id`：分块（~512 字符）→ embed → 落库
- `search(query, k, min_trust?) -> [{doc, text, trust, score}]`：纯 Python 余弦相似度
- Mock embed = 字符 bigram TF 向量（关键词重叠即相似，离线可测）；配置真实 key 后自动用真向量

### 2.3 `app/baseline.py`（行为基线）
- 按 agent 从事件表统计：工具集、事件率（minute 均值/标准差）、风险分布
- `evaluate(agent_id) -> [anomaly]`：未见过的工具、事件率 > mean+3σ、风险突增
- `run_analyzer()`：对活跃 agent 计算，新异常写 `sev=warn action=异常行为` 事件（按 msg 前缀 10 分钟去重）

### 2.4 `app/approvals.py`（HITL）
- 表 `approvals(id, agent_id, op, target, rule, status, created)`；status ∈ pending/allow/deny
- 接口：`GET /api/approvals`、`POST /api/approvals`、`POST /api/approvals/{id}/decide`

### 2.5 API（main.py 新增）
- `POST /api/kb/documents`、`GET /api/kb/documents`、`POST /api/kb/search`
- `POST /api/analytics/run`、`GET /api/analytics/status`
- 审批三接口

### 2.6 语义研判接入
- `GUARD_AI_SEMANTIC=1` 时，cc_policy / LLM 网关对规则风险落在 (10,60) 的输入调 `classify_prompt` 二次研判，升级风险分（默认 0，不动现有行为）

### 2.7 前端
- 新路由 `/kb`：文档列表 + 文本上传 + 检索（结果带可信度徽标）
- 侧栏加"知识库"；ApprovalPanel 改接真实接口（后端不可达回退模拟）

## 3. 边界

- KB 内容用户稍后补充；本期提供 ingest 接口与测试样本
- 向量检索纯 Python 实现（< 数千块规模），无新依赖
- LLM 全部 fail-open：无 key/失败走 Mock，绝不阻塞
- 审批"记录 + 人工决定"，运行中网关的强制等待不在本期（诚实边界）

## 4. 测试

- `test_llm.py`：Mock chat/embed/classify 确定性、fail-open
- `test_kb.py`：ingest 分块落库、search 命中关键词重叠块、trust 标记随结果返回
- `test_baseline.py`：构造事件 → 未见工具/率突增被检出；去重
- `test_approvals.py`：创建/查询/决定闭环
- 全量回归 + CI 追加 4 个测试 + npm build

## 5. 验收

- [ ] KB：上传文档 → 检索返回带来源/可信度的分块
- [ ] LLM：配置 key 用真模型，无 key 走 Mock（两类都验证）
- [ ] 分析器产出"异常行为"事件并在控制台可见
- [ ] 审批页真实数据闭环
- [ ] 6+4 套测试全绿；CI 全绿；build 通过
