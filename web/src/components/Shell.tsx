"use client";

import { useEffect, useState } from "react";
import { API_BASE } from "@/lib/api";
import Sidebar from "@/components/Sidebar";
import Topbar from "@/components/Topbar";

function ShellInner({ children }: { children: React.ReactNode }) {
  const [p0, setP0] = useState(0);

  useEffect(() => {
    let stop = false;
    const poll = async () => {
      try {
        const r = await fetch(`${API_BASE}/api/events?limit=30`);
        if (!r.ok) throw new Error();
        const d = await r.json();
        if (!stop) {
          setP0((d.items ?? []).filter((e: { sev?: string }) => e.sev === "crit").length);
        }
      } catch {
        /* keep last */
      }
    };
    void poll();
    const id = setInterval(poll, 5000);
    return () => {
      stop = true;
      clearInterval(id);
    };
  }, []);

  return (
    <>
      <div className="bgfx" aria-hidden="true">
        <div className="blob b1" />
        <div className="blob b2" />
        <div className="blob b3" />
        <div className="sweep" />
      </div>
      <div className="relative z-[1] grid h-dvh grid-cols-[224px_1fr]">
        <Sidebar />
        <main className="overflow-y-auto px-5 py-4">
          <div className="flex flex-col gap-3.5">
            <Topbar p0Count={p0} />
            {children}
          </div>
        </main>
      </div>
    </>
  );
}

export default function Shell({ children }: { children: React.ReactNode }) {
  return <ShellInner>{children}</ShellInner>;
}
