"use client";

import Panel from "@/components/Panel";
import Shell from "@/components/Shell";
import TimeTravelReplay from "@/components/TimeTravelReplay";

export default function ReplayPage() {
  return (
    <Shell>
      <Panel title="时间旅行回放" tag="事件因果链">
        <TimeTravelReplay />
      </Panel>
    </Shell>
  );
}
