"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV = [
  { href: "/", icon: "▦", label: "总览" },
  { href: "/events", icon: "≋", label: "实时事件" },
  { href: "/agents", icon: "◉", label: "Agent 列表" },
  { href: "/policy", icon: "⌁", label: "策略与规则" },
  { href: "/kb", icon: "▤", label: "知识库" },
  { href: "/replay", icon: "↺", label: "时间旅行回放" },
  { href: "/settings", icon: "⚙", label: "设置" },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="flex flex-col border-r border-white/10 bg-panel/90 p-4 backdrop-blur-xl">
      <div className="mb-4 flex items-center gap-2.5 border-b border-white/10 pb-4 pl-2">
        <div className="grid h-8 w-8 place-items-center rounded-lg bg-gradient-to-br from-cyan to-sky-500 font-mono text-sm font-extrabold text-[#04121a]">
          G
        </div>
        <div>
          <div className="text-[13px] font-semibold tracking-wide">Agent Runtime Guard</div>
          <div className="mt-0.5 font-mono text-[10px] text-t3">安全控制台</div>
        </div>
      </div>
      <nav className="flex flex-col gap-0.5">
        {NAV.map((n) => {
          const active = pathname === n.href;
          return (
            <Link
              key={n.href}
              href={n.href}
              className={`flex cursor-pointer items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] ${
                active ? "bg-cyan/10 text-cyan" : "text-t2 hover:bg-panel2 hover:text-t1"
              }`}
            >
              <span className="w-[18px] text-center text-[13px] opacity-85">{n.icon}</span>
              {n.label}
            </Link>
          );
        })}
      </nav>
      <div className="mt-auto rounded-lg border border-white/10 bg-panel2 p-2.5 font-mono text-[10.5px] leading-relaxed text-t2">
        <div>
          <span className="live-dot" />
          网关运行中
        </div>
        <div className="mt-1">网关延迟 38ms · 埋点开销 3.2%</div>
      </div>
    </aside>
  );
}
