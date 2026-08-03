import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import TrendChart from "./TrendChart";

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
});
