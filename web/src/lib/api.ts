import type { EventItem } from "./types";

export const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export interface ApiAgent {
  id: string;
  name: string;
  desc: string;
  key: string;
  paused: boolean;
  active?: boolean;
  events?: number;
  last_seen?: string;
}

export async function getAgents(): Promise<ApiAgent[]> {
  const r = await fetch(`${API_BASE}/api/agents`);
  if (!r.ok) throw new Error(`agents ${r.status}`);
  const d = await r.json();
  return d.items ?? [];
}

export async function getEvents(): Promise<EventItem[]> {
  const r = await fetch(`${API_BASE}/api/events?limit=60`);
  if (!r.ok) throw new Error(`events ${r.status}`);
  const d = await r.json();
  return (d.items ?? []).map((e: Record<string, unknown>) => ({
    id: Number(e.id),
    sev: (e.sev as EventItem["sev"]) ?? "info",
    ts: String(e.ts ?? ""),
    who: String(e.who ?? ""),
    action: String(e.action ?? ""),
    msg: String(e.msg ?? ""),
    owasp: e.owasp ? String(e.owasp) : undefined,
    taint: Boolean(e.taint),
    risk: e.risk !== undefined ? Number(e.risk) : undefined,
    trace_id: e.trace_id ? String(e.trace_id) : undefined,
    cwd: e.cwd ? String(e.cwd) : undefined,
    session_id: e.session_id ? String(e.session_id) : undefined,
  }));
}

export async function setAgentPaused(id: string, paused: boolean): Promise<void> {
  const r = await fetch(`${API_BASE}/api/agents/${id}/${paused ? "pause" : "resume"}`, {
    method: "POST",
  });
  if (!r.ok) throw new Error(`pause ${r.status}`);
}

export async function triggerIncidentDemo(): Promise<void> {
  const r = await fetch(`${API_BASE}/api/incident/demo`, { method: "POST" });
  if (!r.ok) throw new Error(`incident ${r.status}`);
}
