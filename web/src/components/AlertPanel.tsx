"use client";

import type { AlertItem } from "@/lib/types";

interface Props {
  alerts: AlertItem[];
  onAck: (id: number) => void;
}

export default function AlertPanel({ alerts, onAck }: Props) {
  return (
    <div className="flex max-h-[238px] flex-col gap-2.5 overflow-y-auto p-3.5" aria-live="polite">
      {alerts.length === 0 ? (
        <div className="py-7 text-center font-mono text-xs text-t3">
          当前无未处理告警，系统运行正常
        </div>
      ) : (
        alerts.map((al) => (
          <div
            key={al.id}
            className={`relative rounded-lg border border-red/35 bg-red/5 p-3 ${
              al.ack ? "opacity-65 saturate-50" : "alert-pulse"
            }`}
          >
            <div className="flex items-center gap-2 text-[12.5px] font-semibold">
              <span className="rounded bg-red px-1.5 py-0.5 font-mono text-[10px] font-extrabold text-[#1a0505]">
                P0
              </span>
              {al.title}
            </div>
            <div
              className="mt-1.5 text-[11.5px] leading-relaxed text-t2"
              dangerouslySetInnerHTML={{ __html: al.detail }}
            />
            <div className="mt-2 flex items-center justify-between font-mono text-[10.5px] text-t3">
              <span>
                {al.code} · {al.ts}
              </span>
              <button
                onClick={() => onAck(al.id)}
                className="rounded-md border border-white/10 bg-panel2 px-2.5 py-0.5 text-[11px] text-t2 transition-colors hover:border-green/40 hover:text-green"
              >
                {al.ack ? "已确认" : "确认"}
              </button>
            </div>
          </div>
        ))
      )}
    </div>
  );
}
