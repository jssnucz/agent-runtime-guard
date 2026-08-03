"use client";

import { useEffect, useRef, useState } from "react";
import type { SparkData } from "@/lib/types";

function CountUp({ value, reduce }: { value: number; reduce: boolean }) {
  const [disp, setDisp] = useState(value);
  const prev = useRef(value);

  useEffect(() => {
    if (reduce) {
      prev.current = value;
      return;
    }
    const from = prev.current;
    const to = value;
    const t0 = performance.now();
    const dur = 700;
    let raf = 0;
    const step = (now: number) => {
      const p = Math.min(1, (now - t0) / dur);
      setDisp(Math.round(from + (to - from) * (1 - Math.pow(1 - p, 3))));
      if (p < 1) {
        raf = requestAnimationFrame(step);
      } else {
        prev.current = value;
      }
    };
    raf = requestAnimationFrame(step);
    return () => {
      cancelAnimationFrame(raf);
      prev.current = value;
    };
  }, [value, reduce]);

  return <>{reduce ? value.toLocaleString() : disp.toLocaleString()}</>;
}

function Spark({ data }: { data: number[] }) {
  const max = Math.max(...data);
  return (
    <div className="spark flex h-6 items-end gap-[3px]">
      {data.map((v, i) => (
        <i
          key={i}
          className="w-1.5 rounded-[2px] bg-cyan/30"
          style={{ height: `${Math.max(10, Math.round((v * 100) / max))}%` }}
        />
      ))}
    </div>
  );
}

interface Props {
  riskScore: number;
  blockedCount: number;
  latency: number;
  sparks: SparkData;
  reduce: boolean;
}

export default function KpiGrid({ riskScore, blockedCount, latency, sparks, reduce }: Props) {
  return (
    <section className="grid grid-cols-2 gap-3 xl:grid-cols-4">
      <div
        className="kpi-in rounded-xl border border-white/10 bg-panel/90 p-4 transition-all hover:-translate-y-px hover:border-cyan/35"
        style={{ animationDelay: "0ms" }}
      >
        <div className="text-[11.5px] text-t3">总风险分</div>
        <div className="mt-1.5 font-mono text-2xl font-bold tabular-nums">
          <span key={riskScore} className="kpi-flash inline-block">
            <CountUp value={riskScore} reduce={reduce} />
          </span>
        </div>
        <div className="mt-1 font-mono text-[11px] text-green">▲ 较昨日 +6</div>
        <Spark data={sparks.risk} />
      </div>

      <div
        className="kpi-in rounded-xl border border-white/10 bg-panel/90 p-4 transition-all hover:-translate-y-px hover:border-cyan/35"
        style={{ animationDelay: "70ms" }}
      >
        <div className="text-[11.5px] text-t3">在线 Agent</div>
        <div className="mt-1.5 font-mono text-2xl font-bold tabular-nums">3/4</div>
        <div className="mt-1 font-mono text-[11px] text-t3">1 台已暂停</div>
      </div>

      <div
        className="kpi-in rounded-xl border border-white/10 bg-panel/90 p-4 transition-all hover:-translate-y-px hover:border-cyan/35"
        style={{ animationDelay: "140ms" }}
      >
        <div className="text-[11.5px] text-t3">24 小时拦截事件</div>
        <div className="mt-1.5 font-mono text-2xl font-bold tabular-nums">
          <span key={blockedCount} className="kpi-flash inline-block">
            <CountUp value={blockedCount} reduce={reduce} />
          </span>
        </div>
        <div className="mt-1 font-mono text-[11px] text-green">拦截率 99.2%</div>
        <Spark data={sparks.blocked} />
      </div>

      <div
        className="kpi-in rounded-xl border border-white/10 bg-panel/90 p-4 transition-all hover:-translate-y-px hover:border-cyan/35"
        style={{ animationDelay: "210ms" }}
      >
        <div className="text-[11.5px] text-t3">告警送达延迟 (p95)</div>
        <div className="mt-1.5 font-mono text-2xl font-bold tabular-nums">
          <span key={latency.toFixed(1)} className="kpi-flash inline-block">
            {latency.toFixed(1)}s
          </span>
        </div>
        <div className="mt-1 font-mono text-[11px] text-red">目标 &lt; 2s ✓</div>
        <Spark data={sparks.latency} />
      </div>
    </section>
  );
}