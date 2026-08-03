"use client";

import { useEffect, useState } from "react";
import { useApp } from "@/lib/app-context";

interface Props {
  p0Count: number;
}

export default function Topbar({ p0Count }: Props) {
  const { mode, reduceMotion, intensity, toggleMotion, setIntensity } = useApp();
  const [clock, setClock] = useState("");

  useEffect(() => {
    const tick = () => {
      const d = new Date();
      setClock(d.toTimeString().slice(0, 8));
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, []);

  return (
    <header className="flex items-center gap-4 border-b border-white/10 bg-[#0D1118]/85 px-5 py-3 backdrop-blur-xl">
      <div>
        <h1 className="text-[15px] font-semibold">Agent Runtime Guard</h1>
        <div className="mt-0.5 font-mono text-[11px] text-t3">guard.console</div>
      </div>
      <div className="ml-auto flex items-center gap-2.5">
        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-[10.5px] ${
            mode === "live"
              ? "border-green/40 bg-green/10 text-green"
              : "border-amber/40 bg-amber/10 text-amber"
          }`}
        >
          <span
            className={`h-1.5 w-1.5 rounded-full ${mode === "live" ? "badge-p0 bg-green" : "bg-amber"}`}
          />
          {mode === "live" ? "实时数据 · API" : "模拟数据"}
        </span>
        {p0Count > 0 && (
          <span className="inline-flex items-center gap-1.5 rounded-full border border-red/40 bg-red/10 px-2.5 py-0.5 font-mono text-[11px] text-red">
            <span className="badge-p0 h-1.5 w-1.5 rounded-full bg-red" />
            P0 · {p0Count}
          </span>
        )}
        <label className="flex items-center gap-1.5 font-mono text-[12px] text-t3">
          环境光
          <input
            type="range"
            min={0}
            max={200}
            value={intensity}
            onChange={(e) => setIntensity(Number(e.target.value))}
            className="h-1 w-20 accent-cyan"
          />
        </label>
        <button
          onClick={() => {
            void fetch(`${process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000"}/api/incident/demo`, {
              method: "POST",
            }).catch(() => {});
          }}
          className="rounded-lg border border-red/45 bg-red/10 px-3.5 py-1.5 text-[12.5px] text-red transition-colors hover:bg-red/20 active:translate-y-px"
        >
          ▶ 触发事故
        </button>
        <button
          onClick={toggleMotion}
          className={`rounded-lg border px-3.5 py-1.5 text-[12.5px] transition-colors active:translate-y-px ${
            reduceMotion
              ? "border-cyan/40 bg-cyan/10 text-cyan"
              : "border-white/10 bg-panel2 text-t2 hover:text-t1"
          }`}
        >
          ♿ 降低动效
        </button>
        <span className="font-mono text-[12px] text-t3 tabular-nums">{clock}</span>
      </div>
    </header>
  );
}
