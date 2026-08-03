# 侧栏路由化 + 时间旅行回放页 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sidebar 真实路由；策略/回放/事件/Agent/设置独立页。

**Architecture:** AppContext 全局状态 + Shell 共享 chrome + usePathname 高亮 + TimeTravelReplay 时间轴。

**Tech Stack:** Next.js 16 App Router、React 19、Tailwind v4。

## Global Constraints

- 全部页面为 client 组件包裹 Shell
- 后端不可达页面显示"需要后端数据"，总览保留模拟模式
- 复用现有组件（AgentList/EventFeed/PolicySandbox）
- 无 git：跳过 commit

---

### Task 1: AppContext + Shell + Panel + Sidebar/Topbar 重构

**Files:**
- Create: `web/src/lib/app-context.tsx`、`web/src/components/Shell.tsx`、`web/src/components/Panel.tsx`
- Rewrite: `web/src/components/Sidebar.tsx`（Link + usePathname）、`web/src/components/Topbar.tsx`（消费 useApp + p0Count prop）

- [ ] **Step 1: app-context.tsx**（AppProvider + useApp；matchMedia 初始化、documentElement class/var 副作用、/api/agents 探测 mode）
- [ ] **Step 2: Shell.tsx**（AppProvider 包裹 chrome；Topbar 内联，轮询 crit 数作 p0Count）
- [ ] **Step 3: Panel.tsx**（title/tag/children 卡片）
- [ ] **Step 4: Sidebar.tsx**（nav 六项 href + usePathname active + Link）
- [ ] **Step 5: Topbar.tsx**（useApp 消费 mode/intensity/reduceMotion；props 仅 p0Count）

---

### Task 2: 总览页接入 Shell

**Files:** Rewrite `web/src/app/page.tsx`

- [ ] **Step 1: 移除自带 bgfx/Sidebar/Topbar**，外层包 `<Shell>`，顶部内容为 Topbar（由 Shell 渲染）
- [ ] **Step 2: 移除 PolicySandbox 面板**（迁往 /policy）
- [ ] **Step 3: 保留全部状态与模拟逻辑**

---

### Task 3: 新页面

**Files:**
- Create: `web/src/app/policy/page.tsx`、`web/src/app/agents/page.tsx`、`web/src/app/events/page.tsx`、`web/src/app/settings/page.tsx`
- Create: `web/src/components/TimeTravelReplay.tsx`、`web/src/app/replay/page.tsx`

- [ ] **Step 1: policy/page.tsx**（PolicySandbox + 当前策略展示）
- [ ] **Step 2: agents/page.tsx**（getAgents + AgentList + 暂停调 API；down 提示）
- [ ] **Step 3: events/page.tsx**（轮询 getEvents + EventFeed；down 提示）
- [ ] **Step 4: TimeTravelReplay.tsx + replay/page.tsx**（滑杆/播放/步进/详情/色带；down/空态）
- [ ] **Step 5: settings/page.tsx**（useApp 控制环境光/动效 + API 地址展示）

---

### Task 4: 构建验证

- [ ] npm run build 通过
- [ ] 手动：六路由可访问；/policy 回放+应用；/replay 播放步进
