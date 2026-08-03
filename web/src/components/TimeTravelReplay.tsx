"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { getEvents } from "@/lib/api";
import { SEV_LABEL } from "@/lib/sim";
import type { EventItem } from "@/lib/types";

const sevColor = (s: string) =>
  s === "crit" ? "bg-red" : s === "warn" ? "bg-amber" : "bg-cyan/60";

export default function TimeTravelReplay() {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [state, setState] = useState<"loading" | "ok" | "down">("loading");
  const [idx, setIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const evs = await getEvents();
        if (cancelled) return;
        setEvents(evs);
        setState("ok");
      } catch {
        if (!cancelled) setState("down");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const stop = useCallback(() => {
    setPlaying(false);
    if (timer.current) {
      clearInterval(timer.current);
      timer.current = null;
    }
  }, []);

  useEffect(() => {
    if (playing) {
      timer.current = setInterval(() => {
        setIdx((i) => {
          if (i >= events.length - 1) {
            stop();
            return i;
          }
          return i + 1;
        });
      }, 1200);
    }
    return stop;
  }, [playing, events.length, stop]);

  if (state === "down") {
    return (
      <div className="p-8 text-center font-mono text-xs text-t3">
        需要后端数据（启动 backend 后自动生效）
      </div>
    );
  }
  if (state === "loading") {
    return <div className="p-8 text-center font-mono text-xs text-t3">加载事件…</div>;
  }
  if (events.length === 0) {
    return (
      <div className="p-8 text-center font-mono text-xs text-t3">
        暂无事件，先运行 demo_agent 或触发事故产生数据
      </div>
    );
  }

  const cur = events[idx] ?? events[0];
  const max = events.length - 1;

  return (
    <div className="flex flex-col gap-4 p-4">
      <div className="flex flex-wrap items-center gap-3">
        <button
          onClick={() => {
            stop();
            setIdx(0);
          }}
          className="rounded-md border border-white/10 bg-panel2 px-2.5 py-1 font-mono text-[12px] text-t2 transition-colors hover:text-t1 active:translate-y-px"
        >
          ⏮
        </button>
        <button
          onClick={() => {
            stop();
            setIdx((i) => Math.max(0, i - 1));
          }}
          className="rounded-md border border-white/10 bg-panel2 px-2.5 py-1 font-mono text-[12px] text-t2 transition-colors hover:text-t1 active:translate-y-px"
        >
          ◀
        </button>
        <button
          onClick={() => {
            if (playing) {
              stop();
            } else if (idx >= max) {
              setIdx(0);
              setPlaying(true);
            } else {
              setPlaying(true);
            }
          }}
          className="rounded-md border border-cyan/40 bg-cyan/10 px-3 py-1 font-mono text-[12px] text-cyan transition-colors hover:bg-cyan/20 active:translate-y-px"
        >
          {playing ? "⏸ 暂停" : "▶ 播放"}
        </button>
        <button
          onClick={() => {
            stop();
            setIdx((i) => Math.min(max, i + 1));
          }}
          className="rounded-md border border-white/10 bg-panel2 px-2.5 py-1 font-mono text-[12px] text-t2 transition-colors hover:text-t1 active:translate-y-px"
        >
          ▶|
        </button>
        <span className="ml-auto font-mono text-[12px] text-t3 tabular-nums">
          第 {idx + 1} / {events.length} 条
        </span>
      </div>

      <input
        type="range"
        min={0}
        max={max}
        value={idx}
        onChange={(e) => {
          stop();
          setIdx(Number(e.target.value));
        }}
        className="w-full accent-cyan"
      />

      <div className="flex h-3 items-end gap-[2px] overflow-hidden rounded bg-panel2/60 p-1">
        {events.map((e, i) => (
          <div
            key={e.id}
            className={`h-full flex-1 rounded-sm transition-all ${
              i === idx ? "scale-y-125 bg-t1" : sevColor(e.sev)
            }`}
            title={`${e.ts} ${e.who} ${e.action}`}
          />
        ))}
      </div>

      <div className="rounded-lg border border-white/10 bg-panel2/80 p-4">
        <div className="flex items-center gap-2.5">
          <span
            className={`rounded px-2 py-0.5 font-mono text-[10px] font-bold ${
              cur.sev === "crit"
                ? "bg-red/15 text-red"
                : cur.sev === "warn"
                  ? "bg-amber/10 text-amber"
                  : "bg-cyan/10 text-cyan"
            }`}
          >
            {SEV_LABEL[cur.sev]}
          </span>
          <span className="font-mono text-[12px] text-t3">{cur.ts}</span>
          <span className="text-[13px] font-semibold">{cur.who}</span>
          <span className="text-[12px] text-t2">→ {cur.action}</span>
        </div>
        <div className="mt-3 break-all font-mono text-[12px] leading-relaxed text-t2">{cur.msg}</div>
        <div className="mt-3 grid grid-cols-2 gap-x-6 gap-y-1.5 font-mono text-[11px] text-t3 sm:grid-cols-4">
          <div>risk: <span className="text-t2">{cur.risk ?? 0}</span></div>
          <div>owasp: <span className="text-t2">{cur.owasp ?? "-"}</span></div>
          <div>taint: <span className="text-t2">{cur.taint ? "◆" : "-"}</span></div>
          <div>trace: <span className="text-t2">{cur.trace_id ?? "-"}</span></div>
        </div>
        {(cur.cwd || cur.session_id) && (
          <div className="mt-2 font-mono text-[11px] text-t3">
            cwd: <span className="text-t2">{cur.cwd ?? "-"}</span> · session: <span className="text-t2">{cur.session_id ?? "-"}</span>
          </div>
        )}
      </div>
    </div>
  );
}
