"use client";

import type { AgentInfo } from "@/lib/types";

interface Props {
  agents: AgentInfo[];
  onTogglePause: (id: string) => void;
}

export default function AgentList({ agents, onTogglePause }: Props) {
  return (
    <div className="flex flex-col gap-2.5 p-3.5">
      {agents.map((a) => {
        const c = 2 * Math.PI * 22;
        const off = c * (1 - a.risk / 100);
        const color = a.risk > 60 ? "#F87171" : a.risk > 35 ? "#FBBF24" : "#34D399";
        return (
          <div
            key={a.id}
            className={`flex items-center gap-3 rounded-lg border border-white/10 bg-panel2/80 p-3 backdrop-blur-md transition-all hover:border-cyan/30 ${
              a.paused ? "opacity-50 grayscale" : ""
            }`}
          >
            <div className="relative h-14 w-14 flex-none">
              <svg width={56} height={56} className="-rotate-90">
                <circle
                  cx={28}
                  cy={28}
                  r={22}
                  fill="none"
                  stroke="rgba(148,163,184,.15)"
                  strokeWidth={5}
                />
                <circle
                  cx={28}
                  cy={28}
                  r={22}
                  fill="none"
                  stroke={color}
                  strokeWidth={5}
                  strokeLinecap="round"
                  strokeDasharray={c.toFixed(1)}
                  strokeDashoffset={off.toFixed(1)}
                  className="transition-all duration-700"
                />
              </svg>
              <div className="absolute inset-0 grid place-items-center font-mono text-[13px] font-bold tabular-nums">
                {a.risk}
              </div>
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2 text-[13px] font-semibold">
                <span
                  className={`h-2 w-2 flex-none rounded-full ${
                    a.paused ? "bg-t3" : a.risk > 60 ? "bg-amber" : "bg-green"
                  }`}
                />
                {a.name}
              </div>
              <div className="mt-0.5 truncate font-mono text-[11px] text-t3">{a.desc}</div>
            </div>
            <button
              onClick={() => onTogglePause(a.id)}
              className={`rounded-md border px-2.5 py-1 text-[11px] transition-colors active:translate-y-px ${
                a.paused
                  ? "border-green/40 text-green hover:bg-green/10"
                  : "border-red/40 text-red hover:bg-red/10"
              }`}
            >
              {a.paused ? "恢复" : "暂停"}
            </button>
          </div>
        );
      })}
    </div>
  );
}
