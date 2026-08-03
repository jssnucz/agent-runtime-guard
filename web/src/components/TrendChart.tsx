"use client";

import { useEffect, useMemo, useState } from "react";

const W = 760;
const H = 170;
const P = 26;

// 固定种子 PRNG（mulberry32）：服务端与客户端生成完全一致的数据序列，
// 避免 Math.random 导致的 SSR/CSR hydration mismatch（数据确定性）。
export function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function genTrendData(n: number, seed = 20260803): number[] {
  const rand = mulberry32(seed);
  const data: number[] = [];
  let v = 34 + rand() * 8;
  for (let i = 0; i < n; i++) {
    v = Math.max(8, Math.min(92, v + (rand() * 9 - 4.2)));
    data.push(v);
  }
  return data;
}

// 模块加载时生成一次趋势（render 保持纯函数，确定性种子保证 SSR/CSR 一致）
const TREND_DATA = genTrendData(40);

export default function TrendChart() {
  const [draw, setDraw] = useState(false);

  const { line, area, lastX, lastY, grid } = useMemo(() => {
    const n = TREND_DATA.length;
    const data = TREND_DATA;
    const xs = (i: number) => P + (i * (W - 2 * P)) / (n - 1);
    const ys = (d: number) => H - P - (d / 100) * (H - 2 * P);
    let line = "";
    data.forEach((d, i) => {
      line += (i ? "L" : "M") + xs(i).toFixed(1) + " " + ys(d).toFixed(1) + " ";
    });
    const area =
      line +
      "L" +
      xs(n - 1).toFixed(1) +
      " " +
      (H - P) +
      " L" +
      xs(0).toFixed(1) +
      " " +
      (H - P) +
      " Z";
    const grid = [10, 35, 65, 90].map((d) => {
      const y = H - P - (d / 100) * (H - 2 * P);
      return { y, label: d };
    });
    return { line, area, lastX: xs(n - 1), lastY: ys(data[n - 1]), grid };
  }, []);

  useEffect(() => {
    const t = requestAnimationFrame(() =>
      requestAnimationFrame(() => setDraw(true))
    );
    return () => cancelAnimationFrame(t);
  }, []);

  return (
    <div className="px-4 pb-2.5 pt-3.5">
      <svg viewBox={`0 0 ${W} ${H}`} className="block w-full">
        <defs>
          <linearGradient id="trendGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#22D3EE" stopOpacity="0.22" />
            <stop offset="1" stopColor="#22D3EE" stopOpacity="0" />
          </linearGradient>
        </defs>
        {grid.map((g) => (
          <g key={g.label}>
            <line x1={P} y1={g.y} x2={W - P} y2={g.y} stroke="rgba(148,163,184,.08)" />
            <text x={4} y={g.y + 3} className="fill-t3 font-mono text-[9.5px]">
              {g.label}
            </text>
          </g>
        ))}
        <path d={area} fill="url(#trendGrad)" className={`trend-area ${draw ? "show" : ""}`} />
        <path d={line} pathLength={1} className={`trend-line ${draw ? "draw" : ""}`} />
        <circle
          cx={lastX.toFixed(1)}
          cy={lastY.toFixed(1)}
          r={3.5}
          className="dot-pulse fill-cyan"
        />
      </svg>
    </div>
  );
}
