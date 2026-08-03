"use client";

import { SEV_LABEL } from "@/lib/sim";
import type { EventItem } from "@/lib/types";

interface Props {
  events: EventItem[];
}

export default function EventFeed({ events }: Props) {
  const sevCls = (s: string) =>
    s === "crit" ? "bg-red/15 text-red" : s === "warn" ? "bg-amber/10 text-amber" : "bg-cyan/10 text-cyan";

  return (
    <div className="h-[302px] overflow-y-auto px-4 py-2 font-mono text-xs" role="log" aria-live="off">
      {events.length === 0 ? (
        <div className="py-8 text-center text-t3">等待事件流…</div>
      ) : (
        events.map((e) => (
          <div key={e.id} className="ev-in flex gap-2.5 border-b border-dashed border-white/5 py-1.5">
            <span className={`h-fit w-[46px] flex-none rounded px-0 py-0.5 text-center text-[10px] ${sevCls(e.sev)}`}>
              {SEV_LABEL[e.sev]}
            </span>
            <span className="flex-none text-t3">{e.ts}</span>
            <span className="break-all text-t2">
              <b className="font-semibold text-t1">{e.who}</b> → {e.action} :: {e.msg}
              {e.owasp && <span className="text-t3"> [{e.owasp}]</span>}
              {e.taint && <span className="text-amber"> ◆</span>}
            </span>
          </div>
        ))
      )}
    </div>
  );
}
