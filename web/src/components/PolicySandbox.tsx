"use client";

import { useCallback, useEffect, useState } from "react";
import { API_BASE } from "@/lib/api";

const TOOL_OPTIONS = ["read_file", "shell_exec", "send_message"];
const SENSITIVE_OPTIONS = ["finance", "薪资", ".env", "/var/secrets", "C:\\Windows"];
const SANITIZE_OPTIONS = ["config.json", "credentials", "customer", "report"];

interface SandboxResult {
  total: number;
  would_block: number;
  would_alert: number;
  per_agent: Record<string, { events: number; would_block: number }>;
  examples: string[];
}

export default function PolicySandbox() {
  const [ready, setReady] = useState<boolean | null>(null);
  const [allow, setAllow] = useState<string[]>(TOOL_OPTIONS);
  const [sensitive, setSensitive] = useState<string[]>(SENSITIVE_OPTIONS);
  const [sanitize, setSanitize] = useState<string[]>(SANITIZE_OPTIONS);
  const [threshold, setThreshold] = useState(60);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<SandboxResult | null>(null);
  const [applyMsg, setApplyMsg] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const r = await fetch(`${API_BASE}/api/policy/sandbox/current`);
        if (!r.ok) throw new Error();
        const d = await r.json();
        if (cancelled) return;
        setAllow(d.allow_tools ?? TOOL_OPTIONS);
        setSensitive(d.sensitive_paths ?? SENSITIVE_OPTIONS);
        setSanitize(d.sanitize_paths ?? SANITIZE_OPTIONS);
        setReady(true);
      } catch {
        if (!cancelled) setReady(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const run = useCallback(async () => {
    setLoading(true);
    try {
      const r = await fetch(`${API_BASE}/api/policy/sandbox`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          allow_tools: allow,
          sensitive_paths: sensitive,
          sanitize_paths: sanitize,
          risk_threshold: threshold,
        }),
      });
      if (!r.ok) throw new Error();
      setResult(await r.json());
    } catch {
      setReady(false);
    } finally {
      setLoading(false);
    }
  }, [allow, sensitive, sanitize, threshold]);

  const toggle = (arr: string[], set: (v: string[]) => void, v: string) =>
    set(arr.includes(v) ? arr.filter((x) => x !== v) : [...arr, v]);

  const apply = useCallback(async () => {
    setLoading(true);
    try {
      const r = await fetch(`${API_BASE}/api/policy/apply`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          allow_tools: allow,
          sensitive_paths: sensitive,
          sanitize_paths: sanitize,
          risk_threshold: threshold,
        }),
      });
      if (!r.ok) throw new Error();
      setApplyMsg("策略已生效并实时下发到网关");
      setTimeout(() => setApplyMsg(null), 4000);
    } catch {
      setReady(false);
    } finally {
      setLoading(false);
    }
  }, [allow, sensitive, sanitize, threshold]);

  if (ready === false) {
    return (
      <div className="p-6 text-center font-mono text-xs text-t3">
        需要后端数据（启动 backend 后自动生效）
      </div>
    );
  }
  if (ready === null) {
    return <div className="p-6 text-center font-mono text-xs text-t3">加载策略…</div>;
  }

  return (
    <div className="flex flex-col gap-4 p-4">
      <div className="grid gap-4 lg:grid-cols-[1fr_1fr_auto]">
        <div>
          <div className="mb-2 text-[11.5px] text-t3">工具白名单</div>
          <div className="flex flex-wrap gap-2">
            {TOOL_OPTIONS.map((t) => (
              <button
                key={t}
                onClick={() => toggle(allow, setAllow, t)}
                className={`rounded-md border px-2.5 py-1 font-mono text-[11px] transition-colors ${
                  allow.includes(t)
                    ? "border-cyan/40 bg-cyan/10 text-cyan"
                    : "border-white/10 text-t3 hover:text-t1"
                }`}
              >
                {t}
              </button>
            ))}
          </div>
        </div>
        <div>
          <div className="mb-2 text-[11.5px] text-t3">敏感路径</div>
          <div className="flex flex-wrap gap-2">
            {SENSITIVE_OPTIONS.map((s) => (
              <button
                key={s}
                onClick={() => toggle(sensitive, setSensitive, s)}
                className={`rounded-md border px-2.5 py-1 font-mono text-[11px] transition-colors ${
                  sensitive.includes(s)
                    ? "border-amber/40 bg-amber/10 text-amber"
                    : "border-white/10 text-t3 hover:text-t1"
                }`}
              >
                {s}
              </button>
            ))}
          </div>
        </div>
        <div>
          <div className="mb-2 text-[11.5px] text-t3">脱敏路径（放行但打码）</div>
          <div className="flex flex-wrap gap-2">
            {SANITIZE_OPTIONS.map((s) => (
              <button
                key={s}
                onClick={() => toggle(sanitize, setSanitize, s)}
                className={`rounded-md border px-2.5 py-1 font-mono text-[11px] transition-colors ${
                  sanitize.includes(s)
                    ? "border-cyan/40 bg-cyan/10 text-cyan"
                    : "border-white/10 text-t3 hover:text-t1"
                }`}
              >
                {s}
              </button>
            ))}
          </div>
        </div>
        <div className="flex flex-col gap-1.5">
          <div className="text-[11.5px] text-t3">风险阈值 {threshold}</div>
          <input
            type="range"
            min={0}
            max={100}
            value={threshold}
            onChange={(e) => setThreshold(Number(e.target.value))}
            className="w-40 accent-cyan"
          />
          <button
            onClick={run}
            disabled={loading}
            className="mt-1 rounded-lg border border-cyan/40 bg-cyan/10 px-4 py-1.5 text-[12.5px] text-cyan transition-colors hover:bg-cyan/20 active:translate-y-px disabled:opacity-50"
          >
            {loading ? "回放中…" : "▶ 运行回放"}
          </button>
          <button
            onClick={apply}
            disabled={loading}
            className="mt-1 rounded-lg border border-green/40 bg-green/10 px-4 py-1.5 text-[12.5px] text-green transition-colors hover:bg-green/20 active:translate-y-px disabled:opacity-50"
          >
            {loading ? "应用中…" : "⚡ 应用策略"}
          </button>
          {applyMsg && <div className="mt-1 text-[11px] text-green">{applyMsg}</div>}
        </div>
      </div>

      {result && (
        <div className="flex flex-col gap-3 border-t border-white/10 pt-4">
          <div className="flex gap-3">
            <div className="flex-1 rounded-lg border border-red/30 bg-red/5 p-3 text-center">
              <div className="font-mono text-2xl font-bold text-red tabular-nums">
                {result.would_block}
              </div>
              <div className="mt-1 text-[11px] text-t3">
                会被拦截（{result.total} 条历史工具调用中）
              </div>
            </div>
            <div className="flex-1 rounded-lg border border-amber/30 bg-amber/5 p-3 text-center">
              <div className="font-mono text-2xl font-bold text-amber tabular-nums">
                {result.would_alert}
              </div>
              <div className="mt-1 text-[11px] text-t3">会产生告警</div>
            </div>
          </div>
          {Object.entries(result.per_agent).map(([aid, v]) => (
            <div key={aid} className="flex items-center gap-3 font-mono text-[11.5px]">
              <span className="w-20 text-t2">{aid}</span>
              <div className="h-2 flex-1 overflow-hidden rounded bg-white/5">
                <div
              className="h-full rounded bg-red/70"
                  style={{ width: `${v.events ? (v.would_block / v.events) * 100 : 0}%` }}
                />
              </div>
              <span className="w-24 text-right text-t3">
                {v.would_block}/{v.events} 条
              </span>
            </div>
          ))}
          {result.examples.length > 0 && (
            <div className="flex flex-col gap-1.5">
              <div className="text-[11px] text-t3">拦截样例（前 {result.examples.length} 条）</div>
              {result.examples.map((ex, i) => (
                <div
                  key={i}
                  className="break-all rounded bg-panel2 px-2.5 py-1.5 font-mono text-[11px] text-t2"
                >
                  {ex}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// lock-test
