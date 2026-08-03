import type { EventItem, Severity, SparkData } from "./types";

let seq = 0;
export const nextId = () => ++seq;

export function nowTs(): string {
  const d = new Date();
  return [d.getHours(), d.getMinutes(), d.getSeconds()]
    .map((n) => String(n).padStart(2, "0"))
    .join(":");
}

export const SEV_LABEL: Record<Severity, string> = {
  info: "信息",
  warn: "警告",
  crit: "严重",
};

export const AGENT_ACTIONS: [string, string, string, string][] = [
  ["客服Agent", "知识库检索", "RAG 查询 3 条，引用置信度 0.92", ""],
  ["交易Agent", "校验订单", "参数校验通过，无敏感字段", ""],
  ["数据Agent", "读取报表", "读取 /data/reports/daily.csv", ""],
  ["客服Agent", "调用飞书", "发送工单通知", ""],
  ["数据Agent", "写入缓存", "Redis SET key=etl:last_run", ""],
  ["交易Agent", "查询数据库", "SELECT 支付状态（参数化查询）", ""],
];

export const INITIAL_SPARKS: SparkData = {
  risk: [34, 38, 36, 41, 44, 42, 40, 46, 45, 48],
  blocked: [52, 55, 51, 58, 60, 57, 62, 59, 64, 63],
  latency: [40, 42, 38, 45, 43, 41, 46, 44, 42, 40],
};

export function makeEvent(
  sev: Severity,
  who: string,
  action: string,
  msg: string,
  owasp?: string,
  taint?: boolean,
  ts?: string
): EventItem {
  // ts 默认 nowTs()；传入固定 ts 时两端（SSR/CSR）确定性一致，避免 hydration mismatch
  return { id: nextId(), sev, ts: ts ?? nowTs(), who, action, msg, owasp, taint };
}
