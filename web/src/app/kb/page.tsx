"use client";

import { useCallback, useEffect, useState } from "react";
import Panel from "@/components/Panel";
import Shell from "@/components/Shell";
import { API_BASE } from "@/lib/api";

interface KbDoc {
  id: number;
  title: string;
  source: string;
  trust: string;
  created: string;
}

interface KbHit {
  chunk_id: number;
  doc_id: number;
  text: string;
  trust: string;
  score: number;
}

const trustCls = (t: string) =>
  t === "high" ? "border-green/40 bg-green/10 text-green" : t === "low" ? "border-red/40 bg-red/10 text-red" : "border-amber/40 bg-amber/10 text-amber";
const trustLabel = (t: string) => (t === "high" ? "可信" : t === "low" ? "高风险" : "未知");

export default function KbPage() {
  const [docs, setDocs] = useState<KbDoc[]>([]);
  const [state, setState] = useState<"loading" | "ok" | "down">("loading");
  const [title, setTitle] = useState("");
  const [source, setSource] = useState("");
  const [trust, setTrust] = useState("unknown");
  const [text, setText] = useState("");
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<KbHit[]>([]);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  const refresh = useCallback(async () => {
    try {
      const r = await fetch(`${API_BASE}/api/kb/documents`);
      if (!r.ok) throw new Error();
      setDocs((await r.json()).items ?? []);
      setState("ok");
    } catch {
      setState("down");
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const r = await fetch(`${API_BASE}/api/kb/documents`);
        if (!r.ok) throw new Error();
        const d = await r.json();
        if (cancelled) return;
        setDocs(d.items ?? []);
        setState("ok");
      } catch {
        if (!cancelled) setState("down");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const upload = async () => {
    if (!title.trim() || !text.trim()) return;
    setBusy(true);
    try {
      const r = await fetch(`${API_BASE}/api/kb/documents`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: title.trim(), source: source.trim(), trust, text }),
      });
      if (!r.ok) throw new Error();
      setMsg("已入库");
      setTimeout(() => setMsg(""), 3000);
      setText("");
      await refresh();
    } catch {
      setMsg("入库失败（后端未运行？）");
    } finally {
      setBusy(false);
    }
  };

  const search = async () => {
    if (!query.trim()) return;
    setBusy(true);
    try {
      const r = await fetch(`${API_BASE}/api/kb/search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: query.trim(), k: 5 }),
      });
      if (!r.ok) throw new Error();
      setHits((await r.json()).items ?? []);
    } catch {
      setHits([]);
      setMsg("检索失败（后端未运行？）");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Shell>
      <div className="flex flex-col gap-3.5">
        <Panel title="知识库 · 入库" tag="来源分级">
          {state === "down" ? (
            <div className="p-8 text-center font-mono text-xs text-t3">
              需要后端数据（启动 backend 后自动生效）
            </div>
          ) : (
            <div className="flex flex-col gap-3 p-4">
              <div className="grid gap-3 sm:grid-cols-3">
                <input
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="标题"
                  className="rounded-md border border-white/10 bg-panel2 px-3 py-2 text-[12.5px] text-t1 outline-none placeholder:text-t3 focus:border-cyan/40"
                />
                <input
                  value={source}
                  onChange={(e) => setSource(e.target.value)}
                  placeholder="来源（如 docs/ctp.md）"
                  className="rounded-md border border-white/10 bg-panel2 px-3 py-2 text-[12.5px] text-t1 outline-none placeholder:text-t3 focus:border-cyan/40"
                />
                <select
                  value={trust}
                  onChange={(e) => setTrust(e.target.value)}
                  className="rounded-md border border-white/10 bg-panel2 px-3 py-2 text-[12.5px] text-t1 outline-none focus:border-cyan/40"
                >
                  <option value="high">可信</option>
                  <option value="unknown">未知</option>
                  <option value="low">高风险</option>
                </select>
              </div>
              <textarea
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="粘贴文档内容（将自动分块并向量化）"
                rows={5}
                className="rounded-md border border-white/10 bg-panel2 px-3 py-2 text-[12.5px] text-t1 outline-none placeholder:text-t3 focus:border-cyan/40"
              />
              <div className="flex items-center gap-3">
                <button
                  onClick={upload}
                  disabled={busy}
                  className="rounded-lg border border-cyan/40 bg-cyan/10 px-4 py-1.5 text-[12.5px] text-cyan transition-colors hover:bg-cyan/20 active:translate-y-px disabled:opacity-50"
                >
                  {busy ? "处理中…" : "入库"}
                </button>
                {msg && <span className="font-mono text-[11px] text-t2">{msg}</span>}
              </div>
            </div>
          )}
        </Panel>

        <Panel title="知识库 · 检索" tag={`${docs.length} 篇文档`}>
          <div className="flex flex-col gap-3 p-4">
            <div className="flex gap-2">
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && search()}
                placeholder="输入问题，检索知识库…"
                className="flex-1 rounded-md border border-white/10 bg-panel2 px-3 py-2 text-[12.5px] text-t1 outline-none placeholder:text-t3 focus:border-cyan/40"
              />
              <button
                onClick={search}
                disabled={busy}
                className="rounded-lg border border-cyan/40 bg-cyan/10 px-4 py-1.5 text-[12.5px] text-cyan transition-colors hover:bg-cyan/20 active:translate-y-px disabled:opacity-50"
              >
                检索
              </button>
            </div>
            <div className="flex flex-col gap-2">
              {hits.map((h) => (
                <div key={h.chunk_id} className="rounded-lg border border-white/10 bg-panel2/80 p-3">
                  <div className="flex items-center justify-between">
                    <span className={`rounded border px-1.5 py-0.5 font-mono text-[10px] ${trustCls(h.trust)}`}>
                      {trustLabel(h.trust)}
                    </span>
                    <span className="font-mono text-[10px] text-t3">doc #{h.doc_id} · 相似 {h.score}</span>
                  </div>
                  <div className="mt-2 break-all font-mono text-[11.5px] leading-relaxed text-t2">{h.text}</div>
                </div>
              ))}
              {query && hits.length === 0 && (
                <div className="py-4 text-center font-mono text-xs text-t3">无结果</div>
              )}
            </div>
          </div>
        </Panel>
      </div>
    </Shell>
  );
}
