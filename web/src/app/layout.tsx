import type { Metadata } from "next";
import { AppProvider } from "@/lib/app-context";
import "./globals.css";

export const metadata: Metadata = {
  title: "Agent Runtime Guard · 控制台",
  description: "可监控任意 Agent 的运行安全平台 - 检测、告警、处置闭环",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN" className="h-full">
            <body className="min-h-full bg-bg font-sans text-t1 antialiased">
        <AppProvider>{children}</AppProvider>
      </body>
    </html>
  );
}
