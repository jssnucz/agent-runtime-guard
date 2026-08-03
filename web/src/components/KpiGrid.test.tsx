import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import KpiGrid from "./KpiGrid";
import type { SparkData } from "@/lib/types";

const sparks: SparkData = {
  risk: [30, 40, 35],
  blocked: [50, 55, 52],
  latency: [40, 38, 42],
};

describe("KpiGrid", () => {
  it("reduce 模式直接显示数值（不做动画）", () => {
    render(<KpiGrid riskScore={1284} blockedCount={99} latency={1.8} sparks={sparks} reduce={true} />);
    // CountUp reduce 分支直接渲染 value.toLocaleString()
    expect(screen.getByText("1,284")).toBeInTheDocument();
    expect(screen.getByText("99")).toBeInTheDocument();
    expect(screen.getByText("1.8s")).toBeInTheDocument();
  });

  it("展示 KPI 标签", () => {
    render(<KpiGrid riskScore={42} blockedCount={5} latency={1.2} sparks={sparks} reduce={true} />);
    expect(screen.getByText("总风险分")).toBeInTheDocument();
    expect(screen.getByText("在线 Agent")).toBeInTheDocument();
    expect(screen.getByText("24 小时拦截事件")).toBeInTheDocument();
    expect(screen.getByText("告警送达延迟 (p95)")).toBeInTheDocument();
  });
});
