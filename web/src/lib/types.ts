export type Severity = "info" | "warn" | "crit";

export interface EventItem {
  id: number;
  sev: Severity;
  ts: string;
  who: string;
  action: string;
  msg: string;
  owasp?: string;
  taint?: boolean;
  risk?: number;
  trace_id?: string;
  cwd?: string;
  session_id?: string;
}

export interface AgentInfo {
  id: string;
  name: string;
  desc: string;
  risk: number;
  paused: boolean;
  active?: boolean;
  events?: number;
  last_seen?: string;
}

export interface AlertItem {
  id: number;
  title: string;
  detail: string;
  code: string;
  ts: string;
  ack: boolean;
}

export interface ApprovalItem {
  id: number;
  agent: string;
  op: string;
  target: string;
  rule: string;
  status: "pending" | "ok" | "no";
}

export interface SparkData {
  risk: number[];
  blocked: number[];
  latency: number[];
}
