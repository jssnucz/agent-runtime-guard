"use client";

import { useCallback, useEffect, useState } from "react";
import AgentList from "@/components/AgentList";
import Panel from "@/components/Panel";
import Shell from "@/components/Shell";
import { getAgents, setAgentPaused } from "@/lib/api";
import type { AgentInfo } from "@/lib/types";

export default function AgentsPage() {
  const [agents, setAgents] = useState<AgentInfo[]>([]);
  const [state, setState] = useState<"loading" | "ok" | "down">("loading");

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
          }))
        );
        setState("ok");
      } catch {
        if (!cancelled) setState("down");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const toggle = useCallback(
    (id: string) => {
      const ag = agents.find((a) => a.id === id);
      if (!ag) return;
      setAgents((prev) => prev.map((a) => (a.id === id ? { ...a, paused: !a.paused } : a)));
      void setAgentPaused(id, !ag.paused).catch(() => {});
    },
    [agents]
  );

  return (
    <Shell>
      <Panel title="Agent 列表" tag="Kill Switch">
        {state === "down" ? (
          <div className="p-8 text-center font-mono text-xs text-t3">
            需要后端数据（启动 backend 后自动生效）
          </div>
        ) : state === "loading" ? (
          <div className="p-8 text-center font-mono text-xs text-t3">加载中…</div>
        ) : (
          <AgentList agents={agents} onTogglePause={toggle} />
        )}
      </Panel>
    </Shell>
  );
}
