"use client";

import Panel from "@/components/Panel";
import PolicySandbox from "@/components/PolicySandbox";
import Shell from "@/components/Shell";

export default function PolicyPage() {
  return (
    <Shell>
      <Panel title="策略沙箱 · 影响分析" tag="回放 + 实时下发">
        <PolicySandbox />
      </Panel>
    </Shell>
  );
}
