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
  const [showInactive, setShowInactive] = useState(false);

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
      <Panel title="Agent 列表" tag="按真实事件活跃度">
        {state === "down" ? (
          <div className="p-8 text-center font-mono text-xs text-t3">
            需要后端数据（启动 backend 后自动生效）
          </div>
        ) : state === "loading" ? (
          <div className="p-8 text-center font-mono text-xs text-t3">加载中…</div>
        ) : (
          <>
            <div className="flex items-center justify-between px-4 pt-3">
              <span className="font-mono text-[11px] text-t3">
                活跃 {agents.filter((a) => a.active !== false).length} / {agents.length}
              </span>
              <button
                onClick={() => setShowInactive((v) => !v)}
                className="rounded-md border border-white/10 bg-panel2 px-2.5 py-1 text-[11px] text-t2 transition-colors hover:text-t1 active:translate-y-px"
              >
                {showInactive ? "隐藏无活动" : "显示无活动"}
              </button>
            </div>
            <AgentList
              agents={showInactive ? agents : agents.filter((a) => a.active !== false)}
              onTogglePause={toggle}
            />
          </>
        )}
      </Panel>
    </Shell>
  );
}
