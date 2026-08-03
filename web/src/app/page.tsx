"use client";

import { useCallback, useEffect, useState } from "react";
import AgentList from "@/components/AgentList";
import AlertPanel from "@/components/AlertPanel";
import ApprovalPanel from "@/components/ApprovalPanel";
import EventFeed from "@/components/EventFeed";
import KpiGrid from "@/components/KpiGrid";
import Panel from "@/components/Panel";
import Shell from "@/components/Shell";
import { useApp } from "@/lib/app-context";
import Topology from "@/components/Topology";
import TrendChart from "@/components/TrendChart";
import { getAgents, getEvents, setAgentPaused } from "@/lib/api";
import { AGENT_ACTIONS, INITIAL_SPARKS, makeEvent, nowTs, nextId } from "@/lib/sim";
import type { AgentInfo, AlertItem, ApprovalItem, EventItem, SparkData } from "@/lib/types";

function LiveDot() {
  return <span className="live-dot" />;
}

export default function OverviewPage() {
  const { reduceMotion } = useApp();
  const [live, setLive] = useState<boolean | null>(null);
  const [riskScore, setRiskScore] = useState(42);
  const [blockedCount, setBlockedCount] = useState(1284);
  const [latency, setLatency] = useState(1.8);
  const [sparks, setSparks] = useState<SparkData>(INITIAL_SPARKS);
  const [agents, setAgents] = useState<AgentInfo[]>([
    { id: "a1", name: "交易Agent", desc: "支付/订单处理 · LLM 网关接入", risk: 22, paused: false },
    { id: "a2", name: "客服Agent", desc: "知识库问答 · MCP 网关接入", risk: 38, paused: false },
    { id: "a3", name: "数据Agent", desc: "ETL 分析 · SDK 接入", risk: 64, paused: false },
  ]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [approvals, setApprovals] = useState<ApprovalItem[]>([
    { id: 1, agent: "数据Agent", op: "git push --force", target: "repo: ai-etl", rule: "OWASP-MCP-08 高危命令", status: "pending" },
    { id: 2, agent: "交易Agent", op: "写库 DELETE", target: "orders_staging", rule: "OWASP-MCP-05 数据写操作", status: "pending" },
  ]);
  const [events, setEvents] = useState<EventItem[]>([]);

  const [edgeCrit, setEdgeCrit] = useState<string | null>(null);

  /* ---- sim mode：首帧后异步填充模拟事件（SSR 首帧为空，SSR/CSR 一致，防 hydration mismatch） ---- */
  useEffect(() => {
    if (live) return;
    const t = setTimeout(() => {
      setEvents([
        makeEvent("info", "系统", "初始化", "Agent Runtime Guard v0.1 已就绪（模拟模式）"),
        makeEvent("info", "网关", "MCP", "透明网关已连接 3 个 Agent、4 个工具"),
        makeEvent("warn", "策略引擎", "规则", "新策略 guard:taint-rule-v3 已通过沙箱回放（影响 2 条调用）"),
      ]);
    }, 0);
    return () => clearTimeout(t);
  }, [live]);
  /* ---- probe backend ---- */
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const ags = await getAgents();
        if (cancelled) return;
        setAgents(
          ags.map((a) => ({
            id: a.id,
            name: a.name,
            desc: a.desc,
            risk: 25 + ((a.id.charCodeAt(1) % 3) + 1) * 15,
            paused: a.paused,
            active: a.active,
            events: a.events,
            last_seen: a.last_seen,
          }))
        );
        setLive(true);
      } catch {
        if (!cancelled) setLive(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  /* ---- live mode: poll events ---- */
  useEffect(() => {
    if (!live) return;
    let stop = false;
    const poll = async () => {
      try {
        const evs = await getEvents();
        if (!stop) setEvents(evs.slice(0, 60));
      } catch {
        /* keep last known events */
      }
    };
    void poll();
    const id = setInterval(poll, 3000);
    return () => {
      stop = true;
      clearInterval(id);
    };
  }, [live]);

  const pushEvent = useCallback((e: EventItem) => {
    setEvents((prev) => [e, ...prev].slice(0, 60));
  }, []);

  const addAlert = useCallback((title: string, detail: string, code: string) => {
    setAlerts((prev) => [{ id: nextId(), title, detail, code, ts: nowTs(), ack: false }, ...prev]);
    setRiskScore((r) => Math.min(95, r + 12));
  }, []);

  const togglePause = useCallback(
    (id: string) => {
      const ag = agents.find((a) => a.id === id);
      if (!ag) return;
      const next = !ag.paused;
      setAgents((prev) => prev.map((a) => (a.id === id ? { ...a, paused: next } : a)));
      if (live) {
        void setAgentPaused(id, next).catch(() => {});
      }
      pushEvent(makeEvent("info", ag.name, "控制台", next ? "已被管理员暂停（Kill Switch 生效）" : "已恢复运行"));
    },
    [agents, live, pushEvent]
  );

  const ackAlert = useCallback((id: number) => {
    setAlerts((prev) => prev.map((a) => (a.id === id ? { ...a, ack: true } : a)));
  }, []);

  const decide = useCallback(
    (id: number, status: "ok" | "no") => {
      setApprovals((prev) => prev.map((a) => (a.id === id ? { ...a, status } : a)));
      const ap = approvals.find((a) => a.id === id);
      if (ap) {
        pushEvent(makeEvent("warn", "审批", "人工审批", status === "ok" ? "已允许高危操作（HITL）" : "已拒绝高危操作（HITL）"));
      }
    },
    [approvals, pushEvent]
  );

  /* ---- sim mode ---- */
  const simMode = live !== true;


  useEffect(() => {
    if (!simMode) return;
    const id = setInterval(() => {
      setBlockedCount((b) => b + 1 + Math.floor(Math.random() * 4));
      setLatency(1.6 + Math.random() * 0.5);
      setSparks((s) => ({
        risk: Math.random() < 0.45 ? [...s.risk.slice(1), 30 + Math.floor(Math.random() * 22)] : s.risk,
        blocked: [...s.blocked.slice(1), 55 + Math.floor(Math.random() * 15)],
        latency: [...s.latency.slice(1), 36 + Math.floor(Math.random() * 14)],
      }));
      if (Math.random() < 0.45) {
        setRiskScore((r) => Math.max(25, Math.min(75, r + (Math.random() < 0.5 ? -1 : 1) * (1 + Math.floor(Math.random() * 2)))));
      }
    }, 3200);
    return () => clearInterval(id);
  }, [simMode]);

  useEffect(() => {
    if (!simMode) return;
    const id = setInterval(() => {
      setAgents((prev) => {
        const idx = Math.floor(Math.random() * prev.length);
        return prev.map((a, i) =>
          i === idx && !a.paused
            ? { ...a, risk: Math.max(8, Math.min(92, a.risk + (Math.random() < 0.5 ? -1 : 1) * (1 + Math.floor(Math.random() * 3)))) }
            : a
        );
      });
    }, 5200);
    return () => clearInterval(id);
  }, [simMode]);

  useEffect(() => {
    if (!simMode) return;
    const id = setInterval(() => {
      const r = Math.random();
      if (r < 0.06) {
        pushEvent(makeEvent("warn", "数据Agent", "文件系统", "读取 /var/secrets/.env，命中敏感源标记", "OWASP-MCP-04", true));
        setEdgeCrit("a3");
        setTimeout(() => setEdgeCrit((c) => (c === "a3" ? null : c)), 2600);
      } else if (r < 0.015) {
        addAlert(
          "疑似密钥外发",
          "数据Agent 将 <code>API_KEY</code> 作为参数传入 <code>外部 HTTP</code> 工具，污点链: .env → 工具参数 → 外部出口",
          "OWASP-MCP-03 · TAINT"
        );
        setEdgeCrit("a3");
        setTimeout(() => setEdgeCrit((c) => (c === "a3" ? null : c)), 2600);
      } else {
        const [who, action, msg] = AGENT_ACTIONS[Math.floor(Math.random() * AGENT_ACTIONS.length)];
        pushEvent(makeEvent("info", who, action, msg));
      }
    }, 1600);
    return () => clearInterval(id);
  }, [addAlert, pushEvent, simMode]);

  return (
    <Shell>
      <KpiGrid riskScore={riskScore} blockedCount={blockedCount} latency={latency} sparks={sparks} reduce={reduceMotion} />
      <section className="grid grid-cols-1 gap-3.5 xl:grid-cols-[1fr_372px]">
        <Panel title="风险趋势（近 2 小时）" tag={<><LiveDot />RAGAS · 实时</>}>
          <TrendChart />
        </Panel>
        <Panel title="Agent 健康度" tag={<><LiveDot />实时</>}>
          <AgentList agents={live ? agents.filter((a) => a.active !== false) : agents} onTogglePause={togglePause} />
        </Panel>
      </section>
      <section className="grid grid-cols-1 gap-3.5 xl:grid-cols-[1fr_372px]">
        <Panel title="调用拓扑 · 实时" tag="MCP 网关">
          <Topology agents={agents} edgeCrit={edgeCrit} events={events} />
        </Panel>
        <div className="flex flex-col gap-3.5">
          <Panel title="P0 告警" tag="需处理">
            <AlertPanel alerts={alerts} onAck={ackAlert} />
          </Panel>
          <Panel title="待审批操作" tag="HITL">
            <ApprovalPanel approvals={approvals} onDecide={decide} live={live === true} />
          </Panel>
        </div>
      </section>
      <Panel title="实时事件流" tag={<><LiveDot />统一事件模型 · agent_id + trace_id</>}>
        <EventFeed events={events} />
      </Panel>
    </Shell>
  );
}
