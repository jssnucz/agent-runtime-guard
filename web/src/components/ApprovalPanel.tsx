"use client";

import type { ApprovalItem } from "@/lib/types";

interface Props {
  approvals: ApprovalItem[];
  onDecide: (id: number, status: "ok" | "no") => void;
}

export default function ApprovalPanel({ approvals, onDecide }: Props) {
  return (
    <div className="flex flex-col gap-2.5 p-3.5">
      {approvals.map((ap) => (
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
                onClick={() => onDecide(ap.id, "ok")}
                className="rounded-md border border-green/40 px-2.5 py-1 text-[11px] text-green transition-colors hover:bg-green/10 active:translate-y-px"
              >
                允许
              </button>
              <button
                onClick={() => onDecide(ap.id, "no")}
                className="rounded-md border border-red/40 px-2.5 py-1 text-[11px] text-red transition-colors hover:bg-red/10 active:translate-y-px"
              >
                拒绝
              </button>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
