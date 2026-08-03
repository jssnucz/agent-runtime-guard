"use client";

import Panel from "@/components/Panel";
import Shell from "@/components/Shell";
import { useApp } from "@/lib/app-context";
import { API_BASE } from "@/lib/api";

export default function SettingsPage() {
  const { reduceMotion, intensity, toggleMotion, setIntensity } = useApp();

  return (
    <Shell>
      <Panel title="设置" tag="全局">
        <div className="flex flex-col gap-4 p-4">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-[13px] font-semibold">背景环境光</div>
              <div className="mt-0.5 text-[11px] text-t3">背景光晕强度（0-200%）</div>
            </div>
            <input
              type="range"
              min={0}
              max={200}
              value={intensity}
              onChange={(e) => setIntensity(Number(e.target.value))}
              className="w-48 accent-cyan"
            />
          </div>
          <div className="flex items-center justify-between border-t border-white/10 pt-4">
            <div>
              <div className="text-[13px] font-semibold">降低动效</div>
              <div className="mt-0.5 text-[11px] text-t3">所有脉冲/位移降级为静态（等同系统减弱动效）</div>
            </div>
            <button
              onClick={toggleMotion}
              className={`rounded-lg border px-3.5 py-1.5 text-[12.5px] transition-colors ${
                reduceMotion
                  ? "border-cyan/40 bg-cyan/10 text-cyan"
                  : "border-white/10 bg-panel2 text-t2 hover:text-t1"
              }`}
            >
              {reduceMotion ? "已开启" : "关闭"}
            </button>
          </div>
          <div className="flex items-center justify-between border-t border-white/10 pt-4">
            <div>
              <div className="text-[13px] font-semibold">后端 API</div>
              <div className="mt-0.5 text-[11px] text-t3">可通过 NEXT_PUBLIC_API_BASE 覆盖</div>
            </div>
            <code className="rounded bg-panel2 px-2.5 py-1 font-mono text-[11px] text-t2">{API_BASE}</code>
          </div>
        </div>
      </Panel>
    </Shell>
  );
}
