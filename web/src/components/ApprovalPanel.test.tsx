import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import ApprovalPanel from "./ApprovalPanel";
import type { ApprovalItem } from "@/lib/types";

const pending: ApprovalItem[] = [
  { id: 1, agent: "数据Agent", op: "git push --force", target: "repo: ai-etl", rule: "OWASP-MCP-08 高危命令", status: "pending" },
];

describe("ApprovalPanel（模拟模式）", () => {
  it("渲染待审批项", () => {
    render(<ApprovalPanel approvals={pending} onDecide={() => {}} />);
    expect(screen.getByText("数据Agent")).toBeInTheDocument();
    expect(screen.getByText(/git push --force/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "允许" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "拒绝" })).toBeInTheDocument();
  });

  it("点击允许触发 onDecide(id, ok)", async () => {
    const onDecide = vi.fn();
    render(<ApprovalPanel approvals={pending} onDecide={onDecide} />);
    await userEvent.click(screen.getByRole("button", { name: "允许" }));
    expect(onDecide).toHaveBeenCalledWith(1, "ok");
  });

  it("空列表显示占位文案", () => {
    render(<ApprovalPanel approvals={[]} onDecide={() => {}} />);
    expect(screen.getByText("暂无待审批操作")).toBeInTheDocument();
  });
});
