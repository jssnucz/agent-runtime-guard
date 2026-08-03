import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import TrendChart, { genTrendData } from "./TrendChart";

describe("TrendChart", () => {
  it("渲染趋势 SVG 与网格", () => {
    const { container } = render(<TrendChart />);
    const svg = container.querySelector("svg");
    expect(svg).not.toBeNull();
    // 网格 4 条线 + 面积 path + 折线 path
    expect(container.querySelectorAll("line").length).toBe(4);
    expect(container.querySelectorAll("path").length).toBe(2);
    expect(container.querySelector(".trend-line")).not.toBeNull();
  });

  it("固定种子生成确定性数据（SSR/CSR 一致，防 hydration mismatch）", () => {
    const a = genTrendData(40, 20260803);
    const b = genTrendData(40, 20260803);
    expect(a).toEqual(b);
    // 数据落在有效区间
    expect(Math.min(...a)).toBeGreaterThanOrEqual(8);
    expect(Math.max(...a)).toBeLessThanOrEqual(92);
  });
});
