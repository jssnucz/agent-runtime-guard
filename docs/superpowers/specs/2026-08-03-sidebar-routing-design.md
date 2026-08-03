# 设计：侧栏路由化 + 时间旅行回放页

> 日期：2026-08-03 ｜ 状态：已定稿（用户授权自行决策）

## 1. 目标

Sidebar 导航真实可跳转（usePathname 高亮）；策略沙箱移到独立 /policy 页；新增 /replay 时间旅行回放页；/events、/agents、/settings 独立页。

## 2. 路由与内容

| 路由 | 内容 |
|---|---|
| / | 总览（移除沙箱面板，专注 KPI/趋势/拓扑/告警/审批/事件流；保留模拟回退） |
| /events | 全页事件流（轮询 /api/events） |
| /agents | 全页 Agent 卡片 + 暂停/恢复（调 API） |
| /policy | 策略沙箱（现有 PolicySandbox）+ 当前策略 |
| /replay | 时间旅行回放（新） |
| /settings | 环境光 / 降低动效 / API 地址 |

## 3. 架构

- `src/lib/app-context.tsx`：AppProvider + useApp()，全局状态 reduceMotion / intensity / mode（探测后端）；documentElement class/var 副作用收敛于此
- `src/components/Shell.tsx`：共享 chrome（bgfx + Sidebar + Topbar + main），Topbar 内联 p0 徽标（轮询 crit 数）
- `src/components/Sidebar.tsx`：Link + usePathname active
- `src/components/Topbar.tsx`：消费 useApp（mode 徽标/环境光/降低动效/时钟/触发事故）+ p0Count prop
- `src/components/Panel.tsx`：共享卡片容器
- `src/components/TimeTravelReplay.tsx`：时间轴拖拽 + 播放/步进 + 详情卡 + 风险色带
- 各页为 client 组件包裹 `<Shell>`；后端不可达页面显示提示

## 4. 时间旅行回放设计

- 数据：getEvents()（最近 60 条）
- 交互：range 滑杆（0..N-1）、⏮/◀/▶(播放/暂停)/▶| 步进、自动播放 1.2s/条、到末尾停止
- 展示：风险色带（每事件一个色点：crit 红 / warn 琥珀 / info 青）、当前事件详情卡（sev 徽标、ts、who、action、msg、risk、owasp、taint、agent_id、trace_id）
- 空态：无事件显示提示

## 5. 边界

- 依赖后端的页面（events/agents/policy/replay）后端不可达时显示"需要后端数据"；总览保留模拟模式
- p0 徽标为轮询 crit 事件数（前端确认状态不跨页共享）

## 6. 验收

- [ ] Sidebar 六项可导航、当前页高亮
- [ ] /policy 可回放并应用策略；/replay 可播放/步进/拖拽
- [ ] npm run build 通过
