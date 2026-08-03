import { describe, expect, it } from "vitest";
import { makeEvent, nowTs, nextId, SEV_LABEL } from "./sim";

describe("sim helpers", () => {
  it("makeEvent 组装完整事件结构", () => {
    const e = makeEvent("warn", "数据Agent", "读取文件", "命中敏感路径", "OWASP-MCP-04", true);
    expect(e.sev).toBe("warn");
    expect(e.who).toBe("数据Agent");
    expect(e.action).toBe("读取文件");
    expect(e.msg).toBe("命中敏感路径");
    expect(e.owasp).toBe("OWASP-MCP-04");
    expect(e.taint).toBe(true);
    expect(typeof e.id).toBe("number");
    expect(e.ts).toMatch(/^\d{2}:\d{2}:\d{2}$/);
  });

  it("nextId 自增且唯一", () => {
    const a = nextId();
    const b = nextId();
    expect(b).toBe(a + 1);
  });

  it("nowTs 返回 HH:MM:SS", () => {
    expect(nowTs()).toMatch(/^\d{2}:\d{2}:\d{2}$/);
  });

  it("SEV_LABEL 覆盖全部级别", () => {
    expect(SEV_LABEL).toEqual({ info: "信息", warn: "警告", crit: "严重" });
  });
});
