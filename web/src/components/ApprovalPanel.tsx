"use client";

import { useEffect, useState } from "react";
import { API_BASE } from "@/lib/api";
import type { ApprovalItem } from "@/lib/types";

interface Props {
  approvals: ApprovalItem[];
  onDecide: (id: number, status: "ok" | "no") => void;
  live?: boolean;
}

export default function ApprovalPanel({ approvals: mockApprovals, onDecide, live }: Props) {
  const [fetched, setFetched] = useState<ApprovalItem[] | null>(null);
  const [ready, setReady] = useState<boolean>(!live);
  const items = live ? (fetched ?? []) : mockApprovals;

  useEffect(() => {
    if (!live) return;
    let stop = false;
    (async () => {
      try {
        const r = await fetch(`${API_BASE}/api/approvals?status=pending`);
        if (!r.ok) throw new Error();
        const d = await r.json();
        if (stop) return;
        setFetched(
          (d.items ?? []).map((x: { id: number; agent_id: string; op: string; target: string; rule: string; status: string }) => ({
            id: x.id,
            agent: x.agent_id,
            op: x.op,
            target: x.target,
            rule: x.rule,
            status: x.status === "allow" ? "ok" : x.status === "deny" ? "no" : "pending",
          }))
        );
        setReady(true);
      } catch {
        if (!stop) {
          setFetched(mockApprovals);
          setReady(true);
        }
      }
    })();
    return () => {
      stop = true;
    };
  }, [live, mockApprovals]);

  const decide = async (id: number, status: "ok" | "no") => {
    if (live) {
      setFetched((prev) => (prev ?? []).map((a) => (a.id === id ? { ...a, status } : a)));
      try {
        await fetch(`${API_BASE}/api/approvals/${id}/decide?status=${status === "ok" ? "allow" : "deny"}`, {
          method: "POST",
        });
      } catch {
        onDecide(id, status);
      }
    } else {
      onDecide(id, status);
    }
  };

  return (
    <div className="flex flex-col gap-2.5 p-3.5">
      {!ready ? (
        <div className="py-6 text-center font-mono text-xs text-t3">加载审批…</div>
      ) : items.length === 0 ? (
        <div className="py-6 text-center font-mono text-xs text-t3">暂无待审批操作</div>
      ) : (
        items.map((ap) => (
          <div
            key={ap.id}
            className={`rounded-lg border p-3 transition-all duration-300 ${
              ap.status === "ok"
                ? "border-green/50 opacity-0"
                : ap.status === "no"
                  ? "border-red/50 opacity-0"
                  : "border-amber/30 bg-amber/5"
            }`}
          >
            <div className="flex items-center gap-2 text-[12.5px] font-semibold">
              <span className="rounded bg-amber/15 px-1.5 py-0.5 font-mono text-[10px] font-extrabold text-amber">
                审批
              </span>
              {ap.agent}
            </div>
            <div className="mt-1.5 font-mono text-[11.5px] text-t2">
              {ap.op} → {ap.target} · {ap.rule}
            </div>
            {ap.status === "pending" && (
              <div className="mt-2 flex gap-2">
                <button
                  onClick={() => decide(ap.id, "ok")}
                  className="rounded-md border border-green/40 px-2.5 py-1 text-[11px] text-green transition-colors hover:bg-green/10 active:translate-y-px"
                >
                  允许
                </button>
                <button
                  onClick={() => decide(ap.id, "no")}
                  className="rounded-md border border-red/40 px-2.5 py-1 text-[11px] text-red transition-colors hover:bg-red/10 active:translate-y-px"
                >
                  拒绝
                </button>
              </div>
            )}
          </div>
        ))
      )}
    </div>
  );
}