"use client";

import { useEffect, useMemo, useState } from "react";
import type { AgentInfo, EventItem } from "@/lib/types";

const NODES = [
  { id: "a1", name: "交易Agent", y: 150 },
  { id: "a2", name: "客服Agent", y: 252 },
  { id: "a3", name: "数据Agent", y: 354 },
];
const TOOLS = [
  { id: "t1", name: "文件系统", y: 96, key: "read_file" },
  { id: "t2", name: "数据库", y: 220, key: "db_query" },
  { id: "t3", name: "飞书 API", y: 344, key: "send_message" },
  { id: "t4", name: "外部 HTTP", y: 468, key: "http_call" },
];
const GATE = { x: 325, y: 260 };
const TOOL_ALIAS: Record<string, string> = { shell_exec: "http_call" };

function secOfDay(ts: string): number {
  const p = ts.split(":");
  if (p.length !== 3) return -1;
  return Number(p[0]) * 3600 + Number(p[1]) * 60 + Number(p[2]);
}

interface Props {
  agents: AgentInfo[];
  edgeCrit: string | null;
  events: EventItem[];
}

export default function Topology({ agents, edgeCrit, events }: Props) {
  const pausedIds = new Set(agents.filter((a) => a.paused).map((a) => a.id));
  // 客户端时钟：首帧 0（SSR/CSR 确定性一致，防 hydration mismatch），rAF/interval 异步更新
  const [now, setNow] = useState(0);
  useEffect(() => {
    const tick = () => setNow(secOfDay(new Date().toTimeString().slice(0, 8)));
    const raf = requestAnimationFrame(tick);
    const id = setInterval(tick, 1000);
    return () => {
      cancelAnimationFrame(raf);
      clearInterval(id);
    };
  }, []);

  const { byAgent, byTool } = useMemo(() => {
    const agentMap = new Map(NODES.map((n) => [n.name, n.id]));
    const ba = new Map<string, { eventId: number; sev: string; secondsAgo: number }>();
    const bt = new Map<string, { eventId: number; sev: string; secondsAgo: number }>();
    for (const e of events) {
      const aid = agentMap.get(e.who);
      const es = secOfDay(e.ts);
      const secondsAgo = now >= 0 && es >= 0 ? (now - es + 86400) % 86400 : 999;
      if (e.action === "工具调用" || e.action === "LLM 调用") {
        if (aid && !ba.has(aid)) {
          ba.set(aid, { eventId: e.id, sev: e.sev, secondsAgo });
        }
      }
      if (e.action === "工具调用") {
        const raw = e.msg.split(" :: ")[0].trim();
        const key = TOOL_ALIAS[raw] ?? raw;
        if (key && !bt.has(key)) {
          bt.set(key, { eventId: e.id, sev: e.sev, secondsAgo });
        }
      }
    }
    return { byAgent: ba, byTool: bt };
  }, [events, now]);

  const edgeClass = (id: string) => {
    if (edgeCrit === id) return "edge-flow edge-crit";
    if (pausedIds.has(id)) return "edge-flow edge-off";
    const act = byAgent.get(id);
    if (act && act.secondsAgo < 6) return "edge-active";
    return "edge-flow edge-hot";
  };

  return (
    <div className="p-2.5">
      <svg viewBox="0 0 700 540" className="block w-full">
        {NODES.map((a) => (
          <line
            key={`ea-${a.id}`}
            className={edgeClass(a.id)}
            x1={95}
            y1={a.y}
            x2={GATE.x - 30}
            y2={GATE.y}
          />
        ))}
        {TOOLS.map((t) => (
          <line
            key={`et-${t.id}`}
            className="edge-flow"
            x1={GATE.x + 30}
            y1={GATE.y}
            x2={555}
            y2={t.y}
          />
        ))}
        {NODES.map((a) => (
          <g key={`n-${a.id}`}>
            <rect
              x={15}
              y={a.y - 16}
              width={80}
              height={32}
              rx={8}
              className="fill-panel2 stroke-cyan/40"
            />
            <text x={55} y={a.y + 3} textAnchor="middle" className="fill-t2 text-[10.5px]">
              {a.name}
            </text>
          </g>
        ))}
        <g>
          <rect
            x={GATE.x - 52}
            y={GATE.y - 24}
            width={104}
            height={48}
            rx={8}
            className="fill-cyan/10 stroke-cyan"
          />
          <text
            x={GATE.x}
            y={GATE.y - 2}
            textAnchor="middle"
            fontWeight={700}
            className="fill-cyan text-[11px]"
          >
            安全网关
          </text>
          <text x={GATE.x} y={GATE.y + 14} textAnchor="middle" fontSize={9} className="fill-t3">
            策略执行 · 采集
          </text>
        </g>
        {TOOLS.map((t) => {
          const act = byTool.get(t.key);
          const flashCls =
            act && (act.sev === "crit" || act.sev === "warn")
              ? "node-flash-block"
              : act
                ? "node-flash-ok"
                : "";
          return (
            <g key={`nt-${t.id}`}>
              {act && (
                <circle
                  key={`${t.key}-${act.eventId}`}
                  cx={615}
                  cy={t.y}
                  r={26}
                  fill="none"
                  className={flashCls}
                />
              )}
              <rect
                x={555}
                y={t.y - 16}
                width={120}
                height={32}
                rx={8}
                className="fill-panel2 stroke-white/20"
              />
              <text x={615} y={t.y + 3} textAnchor="middle" className="fill-t2 text-[10.5px]">
                {t.name}
              </text>
              {act && act.secondsAgo < 30 && (
                <text
                  x={615}
                  y={t.y + 42}
                  textAnchor="middle"
                  className="fill-t3 font-mono text-[9px]"
                >
                  {act.secondsAgo}s 前
                </text>
              )}
            </g>
          );
        })}
      </svg>
    </div>
  );
}
