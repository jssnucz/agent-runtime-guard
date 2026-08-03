"use client";

import { useEffect, useState } from "react";
import EventFeed from "@/components/EventFeed";
import Panel from "@/components/Panel";
import Shell from "@/components/Shell";
import { getEvents } from "@/lib/api";
import type { EventItem } from "@/lib/types";

export default function EventsPage() {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [state, setState] = useState<"loading" | "ok" | "down">("loading");

  useEffect(() => {
    let stop = false;
    const poll = async () => {
      try {
        const evs = await getEvents();
        if (stop) return;
        setEvents(evs.slice(0, 60));
        setState("ok");
      } catch {
        if (!stop) setState("down");
      }
    };
    void poll();
    const id = setInterval(poll, 3000);
    return () => {
      stop = true;
      clearInterval(id);
    };
  }, []);

  return (
    <Shell>
      <Panel title="实时事件流" tag="统一事件模型 · 轮询 3s">
        {state === "down" ? (
          <div className="p-8 text-center font-mono text-xs text-t3">
            需要后端数据（启动 backend 后自动生效）
          </div>
        ) : state === "loading" ? (
          <div className="p-8 text-center font-mono text-xs text-t3">加载中…</div>
        ) : (
          <EventFeed events={events} />
        )}
      </Panel>
    </Shell>
  );
}
