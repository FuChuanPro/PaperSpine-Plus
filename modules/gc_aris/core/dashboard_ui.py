"""Void Watcher v2.1 — Unslopped Obsidian Glass UI Template.

Craft principles synthesized from high-craft product dashboards + Bel'Veth Void palette:
- Strict 8px spatial rhythm & concentric border radii (16px outer well -> 10px inner card -> 7px pill)
- Container-in-Container tactile depth (matte obsidian well housing specular-lit elevated cards)
- Left collapsible tree sidebar with L-shaped branch connectors & clean right-aligned tabular counts
- Bespoke 3x24 dot-matrix quota micro-charts (replacing flat 2px progress bars)
- Calm Chinese hierarchy (zero ALL-CAPS AI-slop prefixes or decorative slashes)
- Uniform 13px / 12px typography + color-first 3-state alerts:
    Neon Green (#39FF14) = 待回复 | Electric Purple (#C084FC) = 工作中 | Amber Gold (#F5C469) = 待阅读
"""

from __future__ import annotations

DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>虚空监视者 · VOID WATCHER</title>
<link rel="icon" href="/assets/void_watcher_logo.ico?v=6" sizes="any" type="image/x-icon" />
<link rel="icon" href="/assets/void_watcher_36.png?v=6" sizes="36x36" type="image/png" />
<link rel="icon" href="/assets/void_watcher_48.png?v=6" sizes="48x48" type="image/png" />
<link rel="icon" href="/assets/void_watcher_32.png?v=6" sizes="32x32" type="image/png" />
<link rel="icon" href="/assets/void_watcher_64.png?v=6" sizes="64x64" type="image/png" />
<link rel="icon" href="/assets/void_watcher_128.png?v=6" sizes="128x128" type="image/png" />
<style>
  :root {
    /* Tonal obsidian layering (no harsh contrast boxes) */
    --bg-rail: #0A0B0F;
    --bg-canvas: #0E1015;
    --well-bg: #0A0B0F;
    --card-bg: #13151C;
    --card-elev: #171A23;
    --card-hover: #1B1E28;

    --line: rgba(255, 255, 255, 0.068);
    --line-hi: rgba(255, 255, 255, 0.13);
    --spec-top: inset 0 1px 0 rgba(255, 255, 255, 0.085);
    --shadow-card: 0 8px 24px rgba(0, 0, 0, 0.34), 0 1px 2px rgba(0, 0, 0, 0.4);
    --shadow-pill: 0 2px 8px rgba(0, 0, 0, 0.32), inset 0 1px 0 rgba(255, 255, 255, 0.10);

    --ink-1: #F3F4F6;
    --ink-2: #9CA3B2;
    --ink-3: #636978;

    /* Color-first semantic accents */
    --input: #39FF14;
    --live: #C084FC;
    --unread: #F5C469;
    --ok: #6EE7B7;
    --err: #FCA5A5;
    --void-gold: #E8D7B9;
    --prism: linear-gradient(115deg, #7C3AED 0%, #A855F7 42%, #D946EF 75%, #E8D7B9 100%);

    /* Concentric radii: R_outer(16) - pad(6) = R_inner(10) -> pill(7) */
    --r-well: 16px;
    --r-card: 10px;
    --r-pill: 7px;
    --sidebar-w: 236px;
  }

  * { box-sizing: border-box; -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; }
  html, body {
    margin: 0; padding: 0; height: 100%;
    background: var(--bg-canvas);
    color: var(--ink-1);
    font-family: "Inter", "SF Pro Display", "Segoe UI Variable", "PingFang SC", "Microsoft YaHei", sans-serif;
    font-size: 13px; line-height: 1.5;
    overflow: hidden;
  }

  /* Subtle Bel'Veth ambient atmosphere behind workspace */
  .ambient-bg {
    position: fixed; inset: 0; z-index: 0; pointer-events: none;
    background:
      radial-gradient(55% 45% at 24% -8%, rgba(124, 58, 237, 0.085), transparent 65%),
      radial-gradient(45% 40% at 92% 6%, rgba(192, 38, 211, 0.065), transparent 65%),
      radial-gradient(50% 45% at 55% 108%, rgba(232, 215, 185, 0.045), transparent 70%);
  }

  /* === App Shell: Left Collapsible Tree Sidebar + Right Workspace === */
  .app-shell {
    position: relative; z-index: 1;
    display: grid; grid-template-columns: var(--sidebar-w) minmax(0, 1fr);
    height: 100vh; width: 100vw;
    transition: grid-template-columns 0.22s cubic-bezier(0.2, 0.8, 0.2, 1);
  }
  .app-shell.collapsed { --sidebar-w: 68px; }

  /* === Left Sidebar Rail === */
  .sidebar {
    background: var(--bg-rail);
    border-right: 1px solid var(--line);
    display: flex; flex-direction: column;
    padding: 16px 12px 14px;
    overflow-y: auto; overflow-x: hidden;
    user-select: none;
  }
  .sb-head {
    display: flex; align-items: center; justify-content: space-between;
    height: 36px; padding: 0 4px; margin-bottom: 16px;
  }
  .brand { display: flex; align-items: center; gap: 10px; min-width: 0; }
  .brand-mark { width: 26px; height: 26px; display: block; flex-shrink: 0; }
  .brand-word {
    font-size: 13px; font-weight: 600; letter-spacing: 0.06em; color: var(--ink-1);
    white-space: nowrap; overflow: hidden;
  }
  .collapse-btn {
    width: 28px; height: 28px; border-radius: var(--r-pill);
    background: var(--card-bg); border: 1px solid var(--line);
    box-shadow: var(--shadow-pill); color: var(--ink-2);
    display: inline-flex; align-items: center; justify-content: center;
    cursor: pointer; flex-shrink: 0; transition: all 0.16s ease;
  }
  .collapse-btn:hover { background: var(--card-hover); color: #FFF; border-color: var(--line-hi); }

  /* Sidebar Navigation Items (strict vertical alignment at x = 10px) */
  .sb-group { display: flex; flex-direction: column; gap: 2px; margin-bottom: 16px; }
  .sb-section-btn {
    display: flex; align-items: center; justify-content: space-between;
    background: none; border: none; padding: 6px 10px; margin-bottom: 2px;
    color: var(--ink-3); font-family: inherit; font-size: 12px; font-weight: 500;
    cursor: pointer; border-radius: 6px; transition: color 0.15s;
  }
  .sb-section-btn:hover { color: var(--ink-2); }
  .sb-section-chev { transition: transform 0.18s ease; opacity: 0.7; }
  .sb-group.closed .sb-section-chev { transform: rotate(-90deg); }
  .sb-group.closed .sb-children { display: none; }

  .sb-item {
    position: relative;
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    width: 100%; padding: 8px 10px; border-radius: var(--r-pill);
    background: transparent; border: 1px solid transparent;
    color: var(--ink-2); font-family: inherit; font-size: 13px; font-weight: 500;
    cursor: pointer; text-align: left;
    transition: all 0.16s cubic-bezier(0.2, 0.8, 0.2, 1);
  }
  .sb-item:hover { background: rgba(255, 255, 255, 0.035); color: var(--ink-1); }
  .sb-item.active {
    background: var(--card-elev);
    border-color: var(--line-hi);
    box-shadow: var(--shadow-pill);
    color: #FFFFFF;
  }
  .sb-item-left { display: flex; align-items: center; gap: 10px; min-width: 0; }
  .sb-ico {
    width: 16px; height: 16px; flex-shrink: 0; opacity: 0.78;
    display: inline-flex; align-items: center; justify-content: center;
  }
  .sb-item.active .sb-ico { opacity: 1; color: #FFFFFF; }
  .sb-label { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  /* Right-aligned clean muted tabular count (no heavy pill capsules) */
  .sb-right { display: inline-flex; align-items: center; gap: 6px; flex-shrink: 0; }
  .sb-count {
    font-family: "JetBrains Mono", "Cascadia Code", Consolas, monospace;
    font-size: 12px; color: var(--ink-3); font-variant-numeric: tabular-nums;
  }
  .sb-count.has-wait { color: var(--input); font-weight: 600; }
  .sb-count.has-live { color: var(--live); font-weight: 600; }
  .sb-count.has-unread { color: var(--unread); font-weight: 600; }

  /* Delicate L-shaped Tree Branch Connectors (Yasir craft detail) */
  .sb-tree {
    position: relative; display: flex; flex-direction: column; gap: 2px;
    padding-left: 18px; margin-left: 17px;
  }
  .sb-tree::before {
    content: ""; position: absolute; left: 0; top: 0; bottom: 18px; width: 1px;
    background: rgba(255, 255, 255, 0.10);
  }
  .sb-tree .sb-item { padding: 7px 10px; }
  .sb-tree .sb-item::before {
    content: ""; position: absolute; left: -18px; top: 50%; width: 12px; height: 1px;
    background: rgba(255, 255, 255, 0.10);
  }
  .sb-tree .sb-item:last-child::after {
    content: ""; position: absolute; left: -18px; top: 0; width: 12px; height: 50%;
    border-left: 1px solid rgba(255, 255, 255, 0.10);
    border-bottom: 1px solid rgba(255, 255, 255, 0.10);
    border-bottom-left-radius: 6px;
    background: transparent;
  }

  /* Jewel-Tone Squircle Anchor Icons (Accounts / Controllers section) */
  .sq-badge {
    width: 22px; height: 22px; border-radius: 6px; flex-shrink: 0;
    display: inline-flex; align-items: center; justify-content: center;
    font-size: 12px; font-weight: 600; color: #FFFFFF;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.25), 0 2px 6px rgba(0, 0, 0, 0.35);
  }
  .sq-violet { background: linear-gradient(135deg, #7C3AED, #A855F7); }
  .sq-orchid { background: linear-gradient(135deg, #A21CAF, #D946EF); }
  .sq-emerald { background: linear-gradient(135deg, #059669, #34D399); }
  .sq-gold { background: linear-gradient(135deg, #B45309, #F59E0B); }

  .sb-foot {
    margin-top: auto; padding-top: 12px; border-top: 1px solid var(--line);
    display: flex; flex-direction: column; gap: 8px;
  }
  .sync-row {
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 6px; font-size: 12px; color: var(--ink-3);
  }

  /* Collapsed Sidebar State */
  .app-shell.collapsed .brand-word,
  .app-shell.collapsed .sb-label,
  .app-shell.collapsed .sb-right,
  .app-shell.collapsed .sb-section-btn,
  .app-shell.collapsed .sync-row,
  .app-shell.collapsed .sb-foot-btn-txt { display: none; }
  .app-shell.collapsed .sb-head { justify-content: center; padding: 0; gap: 0; }
  .app-shell.collapsed .brand { display: none; }
  .app-shell.collapsed .sb-tree { padding-left: 0; margin-left: 0; }
  .app-shell.collapsed .sb-tree::before,
  .app-shell.collapsed .sb-tree .sb-item::before,
  .app-shell.collapsed .sb-tree .sb-item::after { display: none; }
  .app-shell.collapsed .sb-item { justify-content: center; padding: 8px; }
  .app-shell.collapsed .collapse-btn svg { transform: rotate(180deg); }

  /* === Right Main Workspace === */
  .workspace {
    display: flex; flex-direction: column; min-width: 0; height: 100vh; overflow: hidden;
  }

  /* Clean Breadcrumb Top Bar (52px) */
  .topbar {
    height: 52px; flex-shrink: 0;
    padding: 0 28px;
    border-bottom: 1px solid var(--line);
    background: rgba(14, 16, 21, 0.78);
    -webkit-backdrop-filter: blur(20px); backdrop-filter: blur(20px);
    display: flex; align-items: center; justify-content: space-between; gap: 16px;
  }
  .breadcrumb {
    display: flex; align-items: center; gap: 8px;
    font-size: 13px; color: var(--ink-3);
  }
  .crumb-sep { opacity: 0.45; }
  .crumb-cur { color: var(--ink-1); font-weight: 500; }
  .topbar-actions { display: flex; align-items: center; gap: 8px; }

  /* Scrollable Canvas (Strict 8px Grid) */
  .canvas-scroll {
    flex: 1; overflow-y: auto; padding: 24px 28px 48px;
  }
  .canvas-inner { max-width: 1320px; margin: 0 auto; display: flex; flex-direction: column; gap: 20px; }

  /* Subtle Blur-Morph View Entrance (inspired by video transition) */
  .view-pane { animation: viewMorph 0.18s cubic-bezier(0.2, 0.8, 0.2, 1); display: flex; flex-direction: column; gap: 20px; }
  @keyframes viewMorph {
    from { opacity: 0; filter: blur(3px); transform: translateY(4px); }
    to { opacity: 1; filter: blur(0); transform: translateY(0); }
  }
  .hidden { display: none !important; }

  /* Page Title Block */
  .page-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; flex-wrap: wrap; }
  .page-title { margin: 0; font-size: 18px; font-weight: 600; color: #FFFFFF; letter-spacing: -0.015em; }
  .page-sub { margin: 4px 0 0; font-size: 12px; color: var(--ink-3); }

  /* === Tactile Buttons (Uniform 12px) === */
  .btn {
    background: var(--card-elev); color: var(--ink-2);
    border: 1px solid var(--line); border-radius: var(--r-pill);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
    padding: 5px 11px; font-size: 12px; font-weight: 500; cursor: pointer;
    font-family: inherit; transition: all 0.15s ease;
    display: inline-flex; align-items: center; justify-content: center; gap: 6px; white-space: nowrap;
  }
  .btn:hover { background: var(--card-hover); border-color: var(--line-hi); color: #FFFFFF; }
  .btn.stark {
    background: #F3F4F6; color: #090A0C; border-color: #F3F4F6; font-weight: 600;
    box-shadow: 0 2px 10px rgba(255, 255, 255, 0.12);
  }
  .btn.stark:hover { background: #FFFFFF; box-shadow: 0 4px 16px rgba(255, 255, 255, 0.20); }
  .btn.ghost { background: transparent; border-color: transparent; box-shadow: none; padding: 4px 8px; }
  .btn.ghost:hover { background: rgba(255, 255, 255, 0.06); color: #FFFFFF; }
  .btn.danger:hover { border-color: rgba(252, 165, 165, 0.35); color: var(--err); background: rgba(252, 165, 165, 0.08); }
  .btn.xs { padding: 4px 9px; font-size: 12px; border-radius: 6px; }
  .btn:disabled { opacity: 0.5; cursor: not-allowed; }

  /* === Container-in-Container Nested Wells (Core Luxury Depth) === */
  .well {
    background: var(--well-bg);
    border: 1px solid var(--line);
    border-radius: var(--r-well);
    padding: 6px;
    display: flex; flex-direction: column; gap: 6px;
  }
  .well-header {
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    padding: 8px 12px 4px; flex-wrap: wrap;
  }
  .well-title-wrap { display: flex; align-items: center; gap: 8px; }
  .well-title { font-size: 13px; font-weight: 600; color: var(--ink-1); }
  .well-meta { font-size: 12px; color: var(--ink-3); font-variant-numeric: tabular-nums; }

  .inner-card {
    background: var(--card-bg);
    border: 1px solid var(--line);
    border-radius: var(--r-card);
    box-shadow: var(--spec-top), var(--shadow-card);
    overflow: hidden;
  }
  .inner-card-prism { position: relative; }
  .inner-card-prism::before {
    content: ""; display: block; height: 2px; width: 100%; background: var(--prism); opacity: 0.92;
  }

  /* Semantic Status Dots & Pills */
  .dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; flex-shrink: 0; }
  .dot-input { background: var(--input); box-shadow: 0 0 12px #39FF14, 0 0 4px #39FF14; animation: breathe 1.15s ease-in-out infinite; }
  .dot-live { background: var(--live); box-shadow: 0 0 10px #A855F7; animation: breathe 1.6s ease-in-out infinite; }
  .dot-amber { background: var(--unread); box-shadow: 0 0 8px rgba(245, 196, 105, 0.72); }
  .dot-ok { background: var(--ok); }
  .dot-off { background: #3E434E; }
  @keyframes breathe { 0%,100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.38; transform: scale(0.76); } }

  .soft-pill {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 2px 9px; border-radius: 999px; font-size: 12px; font-weight: 600;
    border: 1px solid var(--line); background: rgba(255, 255, 255, 0.04); color: var(--ink-2);
  }
  .soft-pill.input { color: var(--input); border-color: rgba(57, 255, 20, 0.42); background: rgba(57, 255, 20, 0.10); }
  .soft-pill.live { color: var(--live); border-color: rgba(192, 132, 252, 0.42); background: rgba(168, 85, 247, 0.12); }
  .soft-pill.ok { color: var(--ok); border-color: rgba(110, 231, 183, 0.38); background: rgba(110, 231, 183, 0.10); }
  .soft-pill.amber { color: var(--unread); border-color: rgba(245, 196, 105, 0.42); background: rgba(245, 196, 105, 0.10); }

  /* === Band 1: 3-Column Nested Telemetry Bento === */
  .bento-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
  .tele-card {
    padding: 16px 18px; display: flex; flex-direction: column; justify-content: space-between; gap: 12px;
    height: 100%;
  }
  .tele-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
  .tele-brand { display: flex; align-items: center; gap: 10px; }
  .tele-name { font-size: 13px; font-weight: 600; color: var(--ink-1); }

  .kpi-row { display: flex; align-items: baseline; justify-content: space-between; gap: 10px; }
  .kpi-num {
    font-size: 40px; font-weight: 300; letter-spacing: -0.04em; line-height: 1;
    color: #FFFFFF; font-variant-numeric: tabular-nums;
  }
  .kpi-unit { font-size: 16px; color: var(--ink-3); margin-left: 2px; }
  .kpi-meta { text-align: right; font-size: 12px; color: var(--ink-3); line-height: 1.4; }
  .kpi-meta strong { color: var(--ink-2); font-weight: 500; display: block; }

  /* Bespoke 3x24 Dot-Matrix Quota Micro-Chart (Yasir signature polish) */
  .dot-matrix {
    display: grid; grid-template-columns: repeat(24, minmax(0, 1fr)); gap: 4px;
    padding: 8px 0 4px; align-items: end;
  }
  .dm-col { display: flex; flex-direction: column-reverse; gap: 4px; align-items: center; }
  .dm-dot {
    width: 4px; height: 4px; border-radius: 50%;
    background: rgba(255, 255, 255, 0.09);
    transition: background 0.35s ease, box-shadow 0.35s ease;
  }
  .dm-dot.on-violet { background: #C084FC; box-shadow: 0 0 6px rgba(192, 132, 252, 0.55); }
  .dm-dot.on-violet-hi { background: #E879F9; box-shadow: 0 0 8px rgba(232, 121, 249, 0.7); }
  .dm-dot.on-gold { background: #E8D7B9; box-shadow: 0 0 6px rgba(232, 215, 185, 0.45); }
  .dm-dot.on-gold-hi { background: #F5C469; box-shadow: 0 0 8px rgba(245, 196, 105, 0.65); }
  .dm-dot.on-warn { background: #F5C469; box-shadow: 0 0 6px rgba(245, 196, 105, 0.55); }
  .dm-dot.on-low { background: #FCA5A5; box-shadow: 0 0 7px rgba(248, 113, 113, 0.65); }

  .tele-foot {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    padding-top: 10px; border-top: 1px solid rgba(255, 255, 255, 0.055);
  }
  .stat-strip { display: flex; align-items: center; gap: 14px; }
  .st-pair { display: inline-flex; align-items: baseline; gap: 5px; font-size: 12px; color: var(--ink-3); }
  .st-v { font-family: "JetBrains Mono", Consolas, monospace; font-size: 13px; font-weight: 600; color: var(--ink-1); font-variant-numeric: tabular-nums; }
  .st-v.input { color: var(--input); }
  .st-v.live { color: var(--live); }
  .st-v.amber { color: var(--unread); }

  /* === Project Cards (Uniform 13px / 12px) === */
  .p0-item {
    padding: 16px 18px; border-bottom: 1px solid var(--line);
    transition: background 0.15s ease;
  }
  .p0-item:last-child { border-bottom: none; }
  .p0-row-top { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
  .code-pill {
    font-family: "JetBrains Mono", Consolas, monospace; font-size: 12px; font-weight: 600;
    padding: 2px 8px; border-radius: 6px;
    background: rgba(168, 85, 247, 0.14); border: 1px solid rgba(192, 132, 252, 0.45);
    color: var(--live);
  }
  .p0-name { font-size: 13px; font-weight: 600; color: #FFFFFF; }
  .p0-folder { font-family: "JetBrains Mono", Consolas, monospace; font-size: 12px; color: var(--ink-3); margin-top: 4px; }

  .handoff-rail {
    margin-top: 12px; padding: 11px 14px; border-radius: 8px;
    background: rgba(10, 11, 15, 0.65); border: 1px solid var(--line);
    display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
  }

  /* N-Step Progress Shell */
  .progress-shell {
    margin-top: 12px; padding: 12px 14px; border-radius: 8px;
    background: rgba(10, 11, 15, 0.65); border: 1px solid var(--line);
  }
  .progress-head {
    display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 8px;
  }
  .progress-summary { font-size: 12px; color: var(--ink-2); }
  .progress-nums {
    display: flex; align-items: center; gap: 12px;
    font-family: "JetBrains Mono", Consolas, monospace; font-size: 12px; color: var(--ink-2);
    font-variant-numeric: tabular-nums;
  }
  .progress-pct { font-size: 13px; font-weight: 600; color: #FFFFFF; }
  .progress-bar-track {
    height: 4px; width: 100%; border-radius: 999px;
    background: rgba(255, 255, 255, 0.08); overflow: hidden;
  }
  .progress-bar-fill {
    height: 100%; border-radius: 999px;
    transition: width 0.55s cubic-bezier(0.2, 0.8, 0.2, 1);
    background: linear-gradient(90deg, #A855F7, #E879F9);
  }
  .progress-bar-fill.maint { background: linear-gradient(90deg, #34D399, #6EE7B7, #C084FC); }
  .stage-track {
    display: grid; grid-template-columns: repeat(var(--cols, 6), minmax(0, 1fr));
    gap: 1px; background: var(--line); border: 1px solid var(--line);
    border-radius: 7px; overflow: hidden; margin-top: 10px;
  }
  .stage-node { background: #101218; padding: 8px 10px; position: relative; }
  .stage-node::before { content: ""; position: absolute; left: 0; right: 0; top: 0; height: 2px; background: rgba(255, 255, 255, 0.05); }
  .stage-node.done { background: rgba(110, 231, 183, 0.06); }
  .stage-node.done::before { background: rgba(110, 231, 183, 0.78); }
  .stage-node.active { background: rgba(192, 132, 252, 0.11); }
  .stage-node.active::before { background: var(--live); box-shadow: 0 0 8px var(--live); }
  .stage-node.pending { opacity: 0.62; }
  .stage-node.maint { background: rgba(110, 231, 183, 0.10); }
  .stage-node.maint::before { background: linear-gradient(90deg, #6EE7B7, #C084FC); }
  .stage-node-name { font-size: 12px; font-weight: 500; color: var(--ink-1); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .stage-node-meta { font-family: "JetBrains Mono", Consolas, monospace; font-size: 12px; color: var(--ink-3); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .stage-node.done .stage-node-meta { color: rgba(110, 231, 183, 0.9); }
  .stage-node.active .stage-node-meta { color: var(--live); }
  .stage-node.maint .stage-node-meta { color: var(--ok); }

  /* GC-ARIS v2.0 Panels (Journal Anchor, Dual Parallel Tracks, Dual Reports & Scores) */
  .v2-strip {
    margin-top: 10px; padding: 11px 14px; border-radius: 8px;
    background: rgba(10, 11, 15, 0.65); border: 1px solid var(--line);
    display: flex; flex-direction: column; gap: 8px;
  }
  .v2-strip-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
  .v2-label { font-size: 12px; font-weight: 500; color: var(--ink-2); }
  .v2-chips { display: flex; flex-wrap: wrap; gap: 8px; }
  .v2-chip {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 4px 10px; border-radius: 6px; font-size: 12px;
    background: rgba(255, 255, 255, 0.035); border: 1px solid var(--line); color: var(--ink-2);
  }
  .v2-chip.active { border-color: rgba(192, 132, 252, 0.55); background: rgba(168, 85, 247, 0.12); color: #FFFFFF; }
  .v2-chip.warn { border-color: rgba(245, 196, 105, 0.52); background: rgba(245, 196, 105, 0.11); color: var(--unread); }
  .v2-chip.alert { border-color: rgba(252, 165, 165, 0.58); background: rgba(239, 68, 68, 0.14); color: var(--err); }
  .v2-parallel-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
  .v2-track-box {
    padding: 9px 12px; border-radius: 8px;
    background: var(--card-bg); border: 1px solid var(--line);
    display: flex; flex-direction: column; gap: 4px;
  }
  .v2-track-box.live { border-color: rgba(192, 132, 252, 0.48); background: rgba(168, 85, 247, 0.08); }
  .v2-track-box.done { border-color: rgba(110, 231, 183, 0.42); background: rgba(110, 231, 183, 0.06); }
  .v2-score-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
  .v2-score-box {
    padding: 8px 12px; border-radius: 8px; background: var(--card-bg); border: 1px solid var(--line);
    display: flex; align-items: baseline; justify-content: space-between; gap: 8px;
  }

  /* === Dual Streams (Color-First, Strict Uniform 13px/12px) === */
  .dual-split { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
  .stream-list { display: flex; flex-direction: column; }

  .stream-row {
    padding: 12px 16px; border-bottom: 1px solid rgba(255, 255, 255, 0.05);
    display: grid; grid-template-columns: 14px minmax(0, 1fr) auto;
    gap: 12px; align-items: start; cursor: pointer;
    transition: background 0.14s ease;
  }
  .stream-row:last-child { border-bottom: none; }
  .stream-row:hover { background: rgba(255, 255, 255, 0.032); }
  .stream-row.waiting { background: rgba(57, 255, 20, 0.08); border-left: 3px solid #39FF14; padding-left: 13px; }
  .stream-row.waiting:hover { background: rgba(57, 255, 20, 0.125); }
  .stream-row.running { background: rgba(168, 85, 247, 0.075); border-left: 3px solid #C084FC; padding-left: 13px; }
  .stream-row.running:hover { background: rgba(168, 85, 247, 0.12); }
  .stream-row.unread { background: rgba(245, 196, 105, 0.065); border-left: 3px solid #F5C469; padding-left: 13px; }
  .stream-row.unread:hover { background: rgba(245, 196, 105, 0.105); }

  .row-gutter { padding-top: 6px; display: flex; justify-content: center; }
  .row-main { min-width: 0; }
  .row-headline { display: flex; align-items: center; gap: 8px; min-width: 0; }
  .row-title {
    font-size: 13px; font-weight: 500; color: var(--ink-1);
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .row-proj-tag {
    font-size: 12px; color: var(--ink-3);
    background: rgba(255, 255, 255, 0.04); border: 1px solid rgba(255, 255, 255, 0.065);
    padding: 0 7px; border-radius: 5px;
    flex-shrink: 0; max-width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .row-sub {
    font-size: 12px; color: var(--ink-3); margin-top: 3px;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .row-right { display: flex; flex-direction: column; align-items: flex-end; gap: 4px; flex-shrink: 0; }
  .row-time { font-family: "JetBrains Mono", Consolas, monospace; font-size: 12px; color: var(--ink-3); font-variant-numeric: tabular-nums; }
  .row-state-txt { font-size: 13px; font-weight: 600; letter-spacing: 0.01em; }
  .row-state-txt.input { color: var(--input); text-shadow: 0 0 10px rgba(57, 255, 20, 0.42); }
  .row-state-txt.live { color: var(--live); }
  .row-state-txt.amber { color: var(--unread); }
  .row-state-txt.muted { color: var(--ink-3); font-weight: 400; }

  .row-hover-actions { display: flex; gap: 4px; opacity: 0; transition: opacity 0.14s ease; }
  .stream-row:hover .row-hover-actions { opacity: 1; }

  .empty-box {
    padding: 18px 20px; font-size: 12px; color: var(--ink-3);
    display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  }
  .sec-divider {
    padding: 8px 18px; background: rgba(10, 11, 15, 0.55);
    border-top: 1px solid var(--line); border-bottom: 1px solid var(--line);
    font-size: 12px; font-weight: 500; color: var(--ink-3);
  }
  .mono { font-family: "JetBrains Mono", Consolas, monospace; font-size: 12px; font-variant-numeric: tabular-nums; }

  /* Minimal Toggle */
  .toggle { position: relative; display: inline-block; width: 38px; height: 20px; flex-shrink: 0; }
  .toggle input { opacity: 0; width: 0; height: 0; }
  .toggle-track {
    position: absolute; inset: 0; border-radius: 20px; cursor: pointer;
    background: rgba(255, 255, 255, 0.10); border: 1px solid var(--line-hi); transition: 0.18s;
  }
  .toggle-track::before {
    content: ""; position: absolute; left: 2px; top: 2px; width: 14px; height: 14px;
    border-radius: 50%; background: var(--ink-2); transition: transform 0.18s, background 0.18s;
  }
  .toggle input:checked + .toggle-track { background: rgba(168, 85, 247, 0.35); border-color: rgba(192, 132, 252, 0.65); }
  .toggle input:checked + .toggle-track::before { transform: translateX(18px); background: #FFFFFF; }

  /* Modals */
  .modal-bg {
    position: fixed; inset: 0; z-index: 80;
    background: rgba(5, 6, 9, 0.72);
    -webkit-backdrop-filter: blur(12px); backdrop-filter: blur(12px);
    display: flex; align-items: center; justify-content: center; padding: 20px;
  }
  .modal {
    width: 100%; max-width: 480px;
    background: var(--card-bg); border: 1px solid var(--line-hi);
    border-radius: var(--r-well); padding: 22px 24px;
    box-shadow: var(--spec-top), 0 24px 60px rgba(0, 0, 0, 0.65);
  }
  .modal h3 { margin: 0 0 6px; font-size: 15px; font-weight: 600; color: #FFFFFF; }
  .modal p { margin: 0 0 16px; font-size: 12px; color: var(--ink-2); line-height: 1.55; }
  .field { margin-bottom: 12px; }
  .field label { display: block; font-size: 12px; color: var(--ink-2); margin-bottom: 5px; font-weight: 500; }
  .input, .select {
    width: 100%; padding: 8px 11px; border-radius: var(--r-pill);
    background: var(--bg-rail); border: 1px solid var(--line-hi);
    color: var(--ink-1); font-size: 13px; font-family: inherit; outline: none;
  }
  .input:focus, .select:focus { border-color: var(--live); }
  .modal-foot { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; }

  /* Toast */
  .toast {
    position: fixed; right: 24px; bottom: 24px; z-index: 99;
    padding: 10px 16px; border-radius: var(--r-card);
    background: var(--card-elev); border: 1px solid var(--line-hi);
    box-shadow: var(--spec-top), 0 12px 32px rgba(0, 0, 0, 0.55);
    color: #FFFFFF; font-size: 13px; opacity: 0; transform: translateY(8px);
    pointer-events: none; transition: all 0.2s ease;
  }
  .toast.show { opacity: 1; transform: translateY(0); }

  @media (max-width: 1100px) {
    .bento-3, .dual-split, .v2-parallel-grid, .v2-score-grid { grid-template-columns: 1fr; }
  }
  @media (max-width: 820px) {
    .app-shell { grid-template-columns: 68px minmax(0, 1fr); }
  }
</style>
</head>
<body>
<div class="ambient-bg"></div>

<div id="appShell" class="app-shell">
  <!-- LEFT COLLAPSIBLE TREE SIDEBAR -->
  <aside class="sidebar">
    <div class="sb-head">
      <div class="brand">
        <img class="brand-mark" src="/assets/void_watcher_64.png?v=6" alt="虚空监视者" />
        <span class="brand-word">虚空监视者</span>
      </div>
      <button class="collapse-btn" onclick="toggleSidebar()" title="展开 / 收起侧边栏">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="11 17 6 12 11 7"/><polyline points="18 17 13 12 18 7"/></svg>
      </button>
    </div>

    <!-- Primary Views -->
    <div class="sb-group">
      <button class="sb-item active" data-view="overview" onclick="switchView('overview')">
        <span class="sb-item-left">
          <span class="sb-ico"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg></span>
          <span class="sb-label">总览</span>
        </span>
      </button>
      <button class="sb-item" data-view="collab" onclick="switchView('collab')">
        <span class="sb-item-left">
          <span class="sb-ico"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/><path d="M2 12l10 5 10-5"/></svg></span>
          <span class="sb-label">合作项目</span>
        </span>
        <span class="sb-right">
          <span id="sbCollabCnt" class="sb-count">0</span>
        </span>
      </button>
    </div>

    <!-- Collapsible Section: Real-time Conversations with L-shaped Tree Connectors -->
    <div id="grpStreams" class="sb-group">
      <button class="sb-section-btn" onclick="document.getElementById('grpStreams').classList.toggle('closed')">
        <span>实时对话</span>
        <svg class="sb-section-chev" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 12 15 18 9"/></svg>
      </button>
      <div class="sb-children sb-tree">
        <button class="sb-item" data-view="antigravity" onclick="switchView('antigravity')">
          <span class="sb-item-left">
            <span class="sb-ico"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><polygon points="12 2 15 9 22 12 15 15 12 22 9 15 2 12 9 9 12 2"/></svg></span>
            <span class="sb-label">Antigravity</span>
          </span>
          <span class="sb-right">
            <span id="sbAgyDot" class="dot hidden" style="width:6px;height:6px;"></span>
            <span id="sbAgyCnt" class="sb-count">0</span>
          </span>
        </button>
        <button class="sb-item" data-view="codex" onclick="switchView('codex')">
          <span class="sb-item-left">
            <span class="sb-ico"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="9"/><path d="M8 12h8M12 8v8"/></svg></span>
            <span class="sb-label">ChatGPT</span>
          </span>
          <span class="sb-right">
            <span id="sbCxDot" class="dot hidden" style="width:6px;height:6px;"></span>
            <span id="sbCxCnt" class="sb-count">0</span>
          </span>
        </button>
      </div>
    </div>

    <!-- Collapsible Section: Controllers & Shield with Jewel-Tone Squircle Anchors -->
    <div id="grpControl" class="sb-group">
      <button class="sb-section-btn" onclick="document.getElementById('grpControl').classList.toggle('closed')">
        <span>双端总控</span>
        <svg class="sb-section-chev" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 12 15 18 9"/></svg>
      </button>
      <div class="sb-children" style="display:flex;flex-direction:column;gap:2px;">
        <button class="sb-item" onclick="jumpMaster('antigravity')" title="一键跳转 Gemini 总控对话">
          <span class="sb-item-left">
            <span class="sq-badge sq-violet">G</span>
            <span class="sb-label">Gemini 总控</span>
          </span>
          <span class="sb-right"><span class="sb-count">↗</span></span>
        </button>
        <button class="sb-item" onclick="jumpMaster('codex')" title="一键跳转 GPT 总控对话">
          <span class="sb-item-left">
            <span class="sq-badge sq-orchid">C</span>
            <span class="sb-label">GPT 总控</span>
          </span>
          <span class="sb-right"><span class="sb-count">↗</span></span>
        </button>
        <button class="sb-item" data-view="dnd" onclick="switchView('dnd')">
          <span class="sb-item-left">
            <span class="sq-badge sq-emerald">盾</span>
            <span class="sb-label">专注免打扰</span>
          </span>
          <span class="sb-right"><span id="sbFocusDot" class="dot dot-ok" style="width:6px;height:6px;"></span></span>
        </button>
      </div>
    </div>

    <div class="sb-foot">
      <div class="sync-row">
        <span>实时同步</span>
        <span id="syncClock" class="mono">—</span>
      </div>
      <button class="btn stark" style="width:100%;" onclick="openCreateModal()">
        <span>+</span><span class="sb-foot-btn-txt">新建同名合作</span>
      </button>
    </div>
  </aside>

  <!-- RIGHT IMMERSIVE WORKSPACE -->
  <div class="workspace">
    <header class="topbar">
      <div class="breadcrumb">
        <span>虚空监视者</span>
        <span class="crumb-sep">›</span>
        <span id="crumbCurrent" class="crumb-cur">总览</span>
      </div>
      <div class="topbar-actions">
        <button class="btn" onclick="refreshAll(true)">刷新额度</button>
        <button class="btn" onclick="launchHarness('both')">启动双端</button>
        <button class="btn stark" onclick="openCreateModal()">+ 新建合作</button>
      </div>
    </header>

    <div class="canvas-scroll">
      <div class="canvas-inner">

        <!-- VIEW 01: OVERVIEW -->
        <div id="view-overview" class="view-pane">
          <div class="page-head">
            <div>
              <h1 class="page-title">双端态势总览</h1>
              <p class="page-sub">实时监看 Antigravity 与 ChatGPT 剩余额度、协作进度及待回复提醒</p>
            </div>
            <div style="display:flex;gap:8px;align-items:center;">
              <span class="soft-pill input"><span class="dot dot-input" style="width:5px;height:5px;"></span>待回复</span>
              <span class="soft-pill live"><span class="dot dot-live" style="width:5px;height:5px;"></span>工作中</span>
              <span class="soft-pill amber"><span class="dot dot-amber" style="width:5px;height:5px;"></span>待阅读</span>
            </div>
          </div>

          <!-- Band 1: 3-Column Nested Telemetry Wells + Dot-Matrix Quota Micro-Charts -->
          <section class="bento-3">
            <!-- Antigravity Quota Well -->
            <div class="well">
              <div class="inner-card tele-card">
                <div class="tele-top">
                  <div class="tele-brand">
                    <span class="sq-badge sq-violet">G</span>
                    <span class="tele-name">Antigravity</span>
                  </div>
                  <span id="pillAgyState" class="soft-pill"><span id="dotAgy" class="dot dot-off" style="width:6px;height:6px;"></span><span id="txtAgyRun">离线</span></span>
                </div>
                <div class="kpi-row">
                  <div><span id="heroAgyQuota" class="kpi-num">—</span><span id="heroAgyUnit" class="kpi-unit"></span></div>
                  <div class="kpi-meta">
                    <strong id="agyQuotaDesc">剩余额度</strong>
                    <span id="agyQuotaSub" class="mono">—</span>
                  </div>
                </div>
                <div id="dmAgy" class="dot-matrix" aria-label="Antigravity 剩余额度点阵"></div>
                <div class="tele-foot">
                  <div class="stat-strip">
                    <span class="st-pair"><span id="cntAgyWait" class="st-v">00</span><span>待回复</span></span>
                    <span class="st-pair"><span id="cntAgyRun" class="st-v live">00</span><span>工作中</span></span>
                    <span class="st-pair"><span id="cntAgyUnv" class="st-v">00</span><span>待阅读</span></span>
                  </div>
                  <button id="btnStartAgy" class="btn ghost xs hidden" onclick="launchHarness('antigravity')">启动</button>
                </div>
              </div>
            </div>

            <!-- ChatGPT / Codex Quota Well -->
            <div class="well">
              <div class="inner-card tele-card">
                <div class="tele-top">
                  <div class="tele-brand">
                    <span class="sq-badge sq-orchid">C</span>
                    <span class="tele-name">ChatGPT / Codex</span>
                  </div>
                  <span id="pillCxState" class="soft-pill"><span id="dotCx" class="dot dot-off" style="width:6px;height:6px;"></span><span id="txtCxRun">离线</span></span>
                </div>
                <div class="kpi-row">
                  <div><span id="heroCxQuota" class="kpi-num">—</span><span class="kpi-unit">%</span></div>
                  <div class="kpi-meta">
                    <strong id="cxQuotaDesc">剩余额度</strong>
                    <span id="cxQuotaReset" class="mono">—</span>
                  </div>
                </div>
                <div id="dmCx" class="dot-matrix" aria-label="ChatGPT 剩余额度点阵"></div>
                <div class="tele-foot">
                  <div class="stat-strip">
                    <span class="st-pair"><span id="cntCxWait" class="st-v">00</span><span>待回复</span></span>
                    <span class="st-pair"><span id="cntCxRun" class="st-v live">00</span><span>工作中</span></span>
                    <span class="st-pair"><span id="cntCxUnv" class="st-v">00</span><span>待阅读</span></span>
                  </div>
                  <span id="cxPlanTag" class="mono" style="color:var(--ink-3);">—</span>
                </div>
              </div>
            </div>

            <!-- Focus Shield Well -->
            <div class="well">
              <div class="inner-card tele-card">
                <div class="tele-top">
                  <div class="tele-brand">
                    <span class="sq-badge sq-emerald">盾</span>
                    <span class="tele-name">专注免打扰</span>
                  </div>
                  <label class="toggle" title="非游戏时段桌面提醒开关"><input id="topDndToggle" type="checkbox" checked onchange="toggleNotify(this.checked)" /><span class="toggle-track"></span></label>
                </div>
                <div>
                  <div style="display:flex;align-items:center;gap:8px;margin-bottom:6px;">
                    <span id="focusDot" class="dot dot-ok"></span>
                    <span id="heroFocusState" style="font-size:16px;font-weight:600;color:#FFFFFF;">桌面正常</span>
                  </div>
                  <div id="heroFocusDesc" style="font-size:12px;color:var(--ink-3);min-height:36px;">未检测到前台游戏，任一端待回复或完成时将实时提醒。</div>
                </div>
                <div class="tele-foot">
                  <div style="display:flex;gap:6px;">
                    <button class="btn xs" onclick="testToast()">测试提醒</button>
                    <button class="btn xs" onclick="openCalModal()">校准额度</button>
                  </div>
                  <button class="btn xs danger" onclick="shutdownServer()">停止后台</button>
                </div>
              </div>
            </div>
          </section>

          <!-- Band 2: Active Collaborations Outer Well (ONLY active/in-progress projects on Homepage) -->
          <section class="well">
            <div class="well-header">
              <div class="well-title-wrap">
                <span class="well-title">进行中的双端协作</span>
                <span id="p0Meta" class="well-meta">0 个进行中</span>
              </div>
              <div style="display:flex;gap:8px;align-items:center;">
                <button class="btn xs" onclick="switchView('collab')">总控与全部项目 →</button>
              </div>
            </div>
            <div class="inner-card inner-card-prism">
              <div id="ovP0Body"></div>
            </div>
          </section>

          <!-- Band 3: Dual Independent Live Streams -->
          <section class="dual-split">
            <div class="well">
              <div class="well-header">
                <span class="well-title">Antigravity 对话</span>
                <span id="ovAgyStreamMeta" class="well-meta">—</span>
              </div>
              <div class="inner-card">
                <div id="ovAgyStream" class="stream-list"></div>
              </div>
            </div>

            <div class="well">
              <div class="well-header">
                <span class="well-title">ChatGPT 对话</span>
                <span id="ovCxStreamMeta" class="well-meta">—</span>
              </div>
              <div class="inner-card">
                <div id="ovCxStream" class="stream-list"></div>
              </div>
            </div>
          </section>
        </div>

        <!-- VIEW 02: COLLAB HUB (Pinned Master Control without progress bar + Active & Maintenance) -->
        <div id="view-collab" class="view-pane hidden">
          <div class="page-head">
            <div>
              <h1 class="page-title">合作项目与双端总控</h1>
              <p class="page-sub">系统总控永久置顶，下方按进行中与后续维护阶段归档所有双端协作项目</p>
            </div>
            <button class="btn stark" onclick="openCreateModal()">+ 新建同名合作</button>
          </div>

          <section class="well">
            <div class="well-header">
              <span class="well-title">双端项目总览</span>
              <span id="fullP0Meta" class="well-meta">—</span>
            </div>
            <div class="inner-card inner-card-prism">
              <div id="fullP0Body"></div>
            </div>
          </section>
        </div>

        <!-- VIEW 03: ANTIGRAVITY FULL -->
        <div id="view-antigravity" class="view-pane hidden">
          <div class="page-head">
            <div>
              <h1 class="page-title">Antigravity 全部对话</h1>
              <p class="page-sub">实时同步原端查看状态，荧光绿代表待回复、紫色代表工作中、琥珀金代表待阅读</p>
            </div>
            <button class="btn" onclick="launchHarness('antigravity')">拉起 Antigravity ↗</button>
          </div>
          <section class="well">
            <div class="inner-card">
              <div id="fullAgyStream" class="stream-list"></div>
            </div>
          </section>
        </div>

        <!-- VIEW 04: CHATGPT / CODEX FULL -->
        <div id="view-codex" class="view-pane hidden">
          <div class="page-head">
            <div>
              <h1 class="page-title">ChatGPT / Codex 全部对话</h1>
              <p class="page-sub">支持异步提问卡片精准捕获，点击任一行立即跳转对应对话窗口</p>
            </div>
            <button class="btn" onclick="launchHarness('codex')">拉起 ChatGPT ↗</button>
          </div>
          <section class="well">
            <div class="inner-card">
              <div id="fullCxStream" class="stream-list"></div>
            </div>
          </section>
        </div>

        <!-- VIEW 05: FOCUS SHIELD / DND -->
        <div id="view-dnd" class="view-pane hidden">
          <div class="page-head">
            <div>
              <h1 class="page-title">专注与游戏免打扰</h1>
              <p class="page-sub">自动识别前台全屏或无边框游戏，游戏期间暂存提醒并在退出后统一补发</p>
            </div>
            <label class="toggle"><input id="dndToggle" type="checkbox" checked onchange="toggleNotify(this.checked)" /><span class="toggle-track"></span></label>
          </div>
          <div class="dual-split">
            <section class="well">
              <div class="well-header"><span class="well-title">当前前台检测</span><span id="dndPending" class="well-meta">暂存 0 条</span></div>
              <div class="inner-card" style="padding:18px;display:flex;flex-direction:column;gap:12px;">
                <div id="dndReason" style="font-size:13px;color:var(--ink-1);">—</div>
                <div id="dndProc" class="mono" style="color:var(--ink-3);">—</div>
                <div><button class="btn stark" onclick="testToast()">发送测试弹窗</button></div>
              </div>
            </section>
            <section class="well">
              <div class="well-header"><span class="well-title">最近提醒记录</span><span id="dndLogCount" class="well-meta">0 条</span></div>
              <div class="inner-card"><div id="dndLogList" class="stream-list"></div></div>
            </section>
          </div>
        </div>

      </div>
    </div>
  </div>
</div>

<!-- Modal: Create Same-Name Shared-Folder Collaborative Project -->
<div id="createModal" class="modal-bg hidden" onclick="if(event.target===this) closeModals()">
  <div class="modal">
    <h3>新建双端同名合作项目（GC-ARIS v2.0）</h3>
    <p>自动建立同名共同本地文件夹与八阶段脚手架（含目标期刊锚定、双端并行数据轮次、06A/06B 双级审稿目录），并写入 GEMINI.md 与 AGENTS.md。</p>
    <div class="field"><label>同名项目与文件夹名</label><input id="cTitle" class="input" type="text" placeholder="例如：海洋安全多源融合" /></div>
    <div class="field"><label>研究目标与核心构想</label><input id="cTopic" class="input" type="text" placeholder="简述主题、方法或已有素材" /></div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="field"><label>学科配置</label><select id="cProfile" class="select"><option value="general">通用学术</option><option value="ml_engineering">工科 / AI 算法</option><option value="empirical_social">社科 / 管理 / 医学实证</option></select></div>
      <div class="field"><label>交接模式</label><select id="cMode" class="select"><option value="gate">人工把关交接</option><option value="auto">自动闭环交接</option></select></div>
    </div>
    <div class="modal-foot">
      <button class="btn" onclick="closeModals()">取消</button>
      <button class="btn stark" onclick="createSharedProject()">创建共同文件夹</button>
    </div>
  </div>
</div>

<!-- Modal: Repeat Round (GC-ARIS v2.0 VM-04) -->
<div id="repeatRoundModal" class="modal-bg hidden" onclick="if(event.target===this) closeModals()">
  <div class="modal">
    <h3>加跑一轮（Repeat Round）</h3>
    <p>为项目 <span id="rrSlugLabel" class="mono">—</span> 追加新一轮独立归档目录（完整保留历史轮次），可附加新的检索条件、补充样本要求或审稿聚焦指令。</p>
    <div class="field">
      <label>目标重跑阶段</label>
      <select id="rrStage" class="select">
        <option value="02_data">02_data · 双端同题并行数据检索与互评</option>
        <option value="06a_first_review">06a_first_review · GPT 严谨性技术初审</option>
        <option value="06b_second_review">06b_second_review · 双端并行编辑视角二审</option>
        <option value="04_experiments">04_experiments · 实验与计算仿真</option>
        <option value="01b_journal_anchor">01b_journal_anchor · 目标期刊规范卡调整</option>
      </select>
    </div>
    <div class="field">
      <label>本轮追加检索 / 修订条件（选填）</label>
      <textarea id="rrExtra" class="input" rows="3" style="resize:vertical;line-height:1.5;" placeholder="例如：补充近三年 SSCI 一区对照文献，并在报告中补全仿真理想趋向表"></textarea>
    </div>
    <div class="modal-foot">
      <button class="btn" onclick="closeModals()">取消</button>
      <button class="btn stark" onclick="submitRepeatRound()">确认追加新一轮 ↻</button>
    </div>
  </div>
</div>

<!-- Modal: Master Control Handoff to GPT -->
<div id="masterHandoffModal" class="modal-bg hidden" onclick="if(event.target===this) closeModals()">
  <div class="modal">
    <h3>Project #01 · 交接给 GPT 总控协同优化</h3>
    <p>将通过无黑框交接桥唤醒 GPT 总控（<span id="mhSid" class="mono">—</span>），共同维护与优化「虚空监视者」。</p>
    <div class="field">
      <label>本轮交接优化指令</label>
      <textarea id="mhInstruction" class="input" rows="4" style="resize:vertical;line-height:1.5;" placeholder="输入给 GPT 总控的具体优化或测试任务"></textarea>
    </div>
    <div class="field">
      <label>沙箱权限</label>
      <select id="mhSandbox" class="select">
        <option value="workspace-write">允许修改代码并验证 (workspace-write)</option>
        <option value="read-only">仅只读评审与方案建议 (read-only)</option>
      </select>
    </div>
    <div class="modal-foot">
      <button class="btn" onclick="closeModals()">取消</button>
      <button class="btn stark" onclick="submitMasterHandoff()">立即交接给 GPT 总控 ↗</button>
    </div>
  </div>
</div>

<!-- Modal: Calibrate Antigravity Quota -->
<div id="calModal" class="modal-bg hidden" onclick="if(event.target===this) closeModals()">
  <div class="modal">
    <h3>校准 Antigravity 剩余额度</h3>
    <p>已接入官方 <span class="mono">agy</span> CLI 时会自动拉取；也可在此手动记录客户端当前数值。</p>
    <div class="field"><label>剩余百分比 (0–100)</label><input id="calRem" class="input" type="number" min="0" max="100" step="1" placeholder="85" /></div>
    <div class="field"><label>套餐名称</label><input id="calPlan" class="input" type="text" placeholder="Google AI Pro" /></div>
    <div class="field"><label>重置时间（选填）</label><input id="calReset" class="input" type="text" placeholder="2026-12-28 23:00" /></div>
    <div class="modal-foot">
      <button class="btn" onclick="closeModals()">取消</button>
      <button class="btn stark" onclick="saveAgyQuota()">保存</button>
    </div>
  </div>
</div>

<div id="toast" class="toast"></div>

<script>
let currentView = "overview";
const VIEW_NAMES = {
  overview: "总览",
  collab: "合作项目",
  antigravity: "Antigravity 对话",
  codex: "ChatGPT 对话",
  dnd: "专注免打扰",
};

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, m => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[m]));
}
function pad2(n) { return String(n || 0).padStart(2, "0"); }
function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => el.classList.remove("show"), 2600);
}
function toggleSidebar() {
  document.getElementById("appShell").classList.toggle("collapsed");
}
function switchView(v) {
  currentView = v;
  ["overview", "collab", "antigravity", "codex", "dnd"].forEach(k => {
    document.getElementById("view-" + k)?.classList.toggle("hidden", k !== v);
  });
  document.querySelectorAll(".sb-item[data-view]").forEach(b => b.classList.toggle("active", b.dataset.view === v));
  document.getElementById("crumbCurrent").textContent = VIEW_NAMES[v] || v;
}
function openCreateModal() { document.getElementById("createModal").classList.remove("hidden"); }
function openCalModal() { document.getElementById("calModal").classList.remove("hidden"); }
function openMasterHandoffModal() {
  document.getElementById("mhSid").textContent = (window._masterCtrl?.codex_master?.session_id || "未绑定");
  document.getElementById("masterHandoffModal").classList.remove("hidden");
}
function openRepeatRoundModal(slug, defaultStage) {
  window._repeatSlug = slug;
  document.getElementById("rrSlugLabel").textContent = slug;
  const sel = document.getElementById("rrStage");
  sel.value = (defaultStage && Array.from(sel.options).some(o => o.value === defaultStage)) ? defaultStage : "02_data";
  document.getElementById("rrExtra").value = "";
  document.getElementById("repeatRoundModal").classList.remove("hidden");
}
function closeModals() {
  ["createModal", "calModal", "masterHandoffModal", "repeatRoundModal"].forEach(id => {
    document.getElementById(id)?.classList.add("hidden");
  });
}

// Bespoke 3x24 Dot-Matrix Quota Micro-Chart renderer
const DM_WAVE = [2,3,2,3,4,3,2,3,4,3,4,4,3,4,3,2,3,4,3,2,3,4,3,2];
function renderDotMatrix(elId, percent, theme) {
  const el = document.getElementById(elId);
  if (!el) return;
  const p = (percent === null || percent === undefined || isNaN(percent)) ? 0 : Math.max(0, Math.min(100, Number(percent)));
  const activeCols = Math.round((p / 100) * 24);
  const clsBase = p <= 15 ? "on-low" : (p <= 35 ? "on-warn" : (theme === "violet" ? "on-violet" : "on-gold"));
  const clsPeak = p <= 15 ? "on-low" : (p <= 35 ? "on-warn" : (theme === "violet" ? "on-violet-hi" : "on-gold-hi"));

  let html = "";
  for (let c = 0; c < 24; c++) {
    const h = DM_WAVE[c];
    const lit = c < activeCols;
    const isEdge = lit && c >= activeCols - 3;
    html += `<div class="dm-col">`;
    for (let r = 0; r < 4; r++) {
      const visible = r < h;
      const cls = !visible ? "" : (lit ? (isEdge ? clsPeak : clsBase) : "");
      html += `<span class="dm-dot ${cls}" style="${visible ? "" : "opacity:0;"}"></span>`;
    }
    html += `</div>`;
  }
  el.innerHTML = html;
}

function renderLifecyclePill(prog) {
  if (!prog) return "";
  const isMaint = prog.lifecycle_phase === "maintenance";
  return `<span class="soft-pill ${isMaint ? "ok" : "live"}">
    <span class="dot ${isMaint ? "dot-ok" : "dot-live"}" style="width:5px;height:5px;"></span>
    <span>${esc(prog.lifecycle_label || (isMaint ? "后续维护阶段" : "进行中"))}</span>
  </span>`;
}

function renderProgressBlock(prog) {
  if (!prog || !Array.isArray(prog.steps) || !prog.steps.length) return "";
  const isMaint = prog.lifecycle_phase === "maintenance";
  const pct = Math.max(0, Math.min(100, Number(prog.percent || 0)));
  const cols = prog.steps.length + 1;
  const stepNodes = prog.steps.map(s => {
    const cls = s.status === "done" ? "done" : ((s.status === "active" || s.status === "in_progress" || s.status === "needs_revision") ? "active" : "pending");
    const icon = cls === "done" ? "✓" : (cls === "active" ? "●" : "○");
    const own = (s.owner || "dual").toUpperCase();
    return `<div class="stage-node ${cls}" title="${esc(s.name)} · ${esc(s.status_label || s.status)}">
      <div class="stage-node-name">${icon} ${pad2(s.index)} ${esc(s.name)}</div>
      <div class="stage-node-meta">${own} · ${esc(s.status_label || s.status)}</div>
    </div>`;
  }).join("");

  const maintNode = `<div class="stage-node ${isMaint ? "maint" : "pending"}" title="${esc(prog.maintenance_note || "核心阶段全部完成后进入后续维护阶段")}">
    <div class="stage-node-name">${isMaint ? "✦" : "○"} 后续维护</div>
    <div class="stage-node-meta">${isMaint ? "维护迭代中" : "待完成进入"}</div>
  </div>`;

  return `
    <div class="progress-shell">
      <div class="progress-head">
        <div class="progress-summary">${esc(prog.summary_text || "")}</div>
        <div class="progress-nums">
          <span>已完成 ${prog.completed_steps}/${prog.total_steps}</span>
          <span>剩余 ${prog.remaining_steps} 步</span>
          <span class="progress-pct">${isMaint ? "100% · 维护中" : pct + "%"}</span>
        </div>
      </div>
      <div class="progress-bar-track">
        <div class="progress-bar-fill ${isMaint ? "maint" : ""}" style="width:${isMaint ? 100 : pct}%"></div>
      </div>
      <div class="stage-track" style="--cols:${cols};">${stepNodes}${maintNode}</div>
      ${isMaint && prog.maintenance_note ? `<div style="margin-top:8px;font-size:12px;color:rgba(110,231,183,0.88);">✦ ${esc(prog.maintenance_note)}</div>` : ""}
    </div>`;
}

function renderMasterControlCard(mc) {
  if (!mc || !mc.project_number) return "";
  const agy = mc.antigravity_live || {};
  const cdx = mc.codex_live || {};
  const agyId = agy.conversation_id || mc.antigravity_master?.conversation_id || "";
  const cdxId = cdx.session_id || mc.codex_master?.session_id || "";
  const handing = !!mc.handoff_in_progress;
  const tasks = (mc.top_suggestions || []).map(t => {
    const badge = t.status === "done" ? "已完成" : (t.status === "in_progress" ? "进行中" : "待排期");
    const clr = t.status === "done" ? "var(--ok)" : (t.status === "in_progress" ? "var(--live)" : "var(--unread)");
    return `<div style="display:flex;align-items:center;justify-content:space-between;gap:10px;padding:7px 11px;border:1px solid var(--line);border-radius:7px;background:rgba(10,11,15,0.55);">
      <div style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">
        <span class="mono" style="color:${clr};margin-right:6px;">${esc(t.id)}</span>
        <span style="color:var(--ink-1);font-size:12px;">${esc(t.title)}</span>
      </div>
      <span style="font-size:12px;color:${clr};flex-shrink:0;">${badge}</span>
    </div>`;
  }).join("");

  // Master Control stays permanently in co-maintenance mode — intentionally NO progress bar
  return `
    <div class="p0-item" style="background:linear-gradient(125deg, rgba(124,58,237,0.065) 0%, rgba(192,38,211,0.025) 55%, transparent 100%);">
      <div class="p0-row-top">
        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
          <span class="code-pill">总控置顶</span>
          <span class="p0-name">${esc(mc.name)}</span>
          <span class="soft-pill ok"><span class="dot dot-ok" style="width:5px;height:5px;"></span>持续维护中 · 双端共管</span>
          <span class="mono" style="color:var(--ink-3);">第 ${pad2(mc.round || 1)} 轮</span>
        </div>
        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
          <button class="btn xs" onclick="jumpConv('antigravity','${esc(agyId)}')">Gemini 总控 ↗</button>
          ${cdxId ? `<button class="btn xs" onclick="jumpConv('codex','${esc(cdxId)}')">GPT 总控 ↗</button>` : ""}
          <button class="btn xs" onclick="openFolder(${JSON.stringify(mc.project_dir || "")})">项目分区 ↗</button>
          <button class="btn stark xs" ${handing ? "disabled" : ""} onclick="openMasterHandoffModal()">${handing ? "GPT 正在优化..." : "交接给 GPT 优化 ↗"}</button>
        </div>
      </div>

      <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px;">
        <div class="v2-track-box" style="cursor:pointer;" onclick="jumpConv('antigravity','${esc(agyId)}')" title="点击跳转 Gemini 总控">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span class="v2-label">Gemini 总控</span>
            <span style="font-size:12px;color:${agy.state === "responding" ? "var(--live)" : "var(--ok)"};">${esc(agy.state_label || "在线就绪")}</span>
          </div>
          <div style="font-size:12px;color:var(--ink-3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(mc.antigravity_master?.role || "")}</div>
        </div>
        <div class="v2-track-box" style="cursor:pointer;" onclick="jumpConv('codex','${esc(cdxId)}')" title="点击跳转 GPT 总控">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span class="v2-label">GPT 总控</span>
            <span style="font-size:12px;color:${cdx.state === "responding" ? "var(--live)" : (cdxId ? "var(--ok)" : "var(--ink-3)")};">${esc(cdx.state_label || "在线就绪")}</span>
          </div>
          <div style="font-size:12px;color:var(--ink-3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(handing ? (mc.handoff_live_message || "正在接收交接") : (mc.codex_master?.role || ""))}</div>
        </div>
      </div>

      ${mc.last_handoff_summary ? `<div style="margin-top:10px;font-size:12px;color:var(--ink-2);">${esc(mc.last_handoff_summary)}</div>` : ""}
      ${tasks ? `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px;margin-top:10px;">${tasks}</div>` : ""}
    </div>`;
}

function renderProofCard(item) {
  const p = item.project, t = item.link_receipt;
  const lead = p.codex_sessions.controller, ag = p.antigravity_conversation_id;
  const tone = t.ok ? "#6EE7B7" : "#FCA5A5";
  const jump = (h, sid, name) => '<button class="btn xs" data-session="' + esc(sid) + '" onclick="jumpConv(\'' + h + '\',this.dataset.session)">' + name + ' ↗</button>';
  const open = (path, name) => '<button class="btn xs" data-folder="' + esc(path) + '" onclick="openFolder(this.dataset.folder)">' + name + ' ↗</button>';
  const cells = t.ok ? [
    ["01 Codex 总控发码", t.ping],
    ["02 Gemini 读取并回写", t.ag],
    ["03 Codex 核对并返回", t.cx],
    ["04 Gemini 再次读回", t.cx + " ✓"]
  ].map(([label, val]) => `<div class="stage-node done" style="padding:10px 12px;"><div style="font-size:12px;color:var(--ink-2)">${esc(label)}</div><div class="mono" style="color:#e3fff5;margin-top:4px;">${esc(val)}</div></div>`).join("") : "";
  return `<div class="p0-item">
    <div class="p0-row-top">
      <div>
        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">
          <span class="p0-name">${esc(p.title)}</span>
          <span style="font-size:12px;font-weight:600;color:${tone}">${t.ok ? "✓ 双向联通通过" : "回执核验未通过"}</span>
        </div>
        <div class="p0-folder">${esc(p.shared_folder)}</div>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        ${jump("codex",lead,"Codex 总控")}${jump("antigravity",ag,"Gemini 协作端")}${open(p.shared_folder,"共同文件夹")}${open(t.folder,"查看回执")}
      </div>
    </div>
    ${t.ok ? `<div class="stage-track" style="--cols:4;margin-top:12px;">${cells}</div>` : ""}
  </div>`;
}

function _trackStateMeta(st) {
  const s = String(st || "pending").toLowerCase();
  if (s === "done" || s === "completed") return { cls: "done", txt: "已完成", dot: "dot-ok" };
  if (s === "in_progress" || s === "running" || s === "responding" || s === "dispatched") return { cls: "live", txt: "工作中", dot: "dot-live" };
  if (s === "ready" || s === "awaiting_review" || s === "needs_review") return { cls: "live", txt: "待互评", dot: "dot-input" };
  return { cls: "", txt: "待启动", dot: "dot-off" };
}

function renderV2ProjectPanels(p, v2) {
  if (!v2) return "";
  const curStage = p.current_stage || "";
  const agyCid = p.antigravity_conversation_id || "";
  const cxSids = p.codex_sessions || {};
  const cxSid = cxSids.second_review_codex || cxSids.first_review || cxSids.review || cxSids.experiments || cxSids.data_codex || cxSids.standby || "";
  let html = "";

  // VM-02: Journal Targets Anchor Card (1–3 Journals, auto-hides on legacy projects)
  const jTargets = v2.journal_targets || [];
  const jFiles = v2.journal_card_files || {};
  if (jTargets.length > 0 || jFiles.md || jFiles.xlsx) {
    const chips = jTargets.map(j => {
      const act = !!j.active || (v2.active_journal && v2.active_journal === j.name);
      const meta = [j.tier, j.word_limit, j.citation_style].filter(Boolean).join(" · ");
      return `<div class="v2-chip ${act ? "active" : ""}" title="${esc(j.style_focus || "")}">
        <span>${act ? "★" : "○"} ${esc(j.name || "目标刊")}</span>
        ${meta ? `<span style="color:var(--ink-3);">(${esc(meta)})</span>` : ""}
      </div>`;
    }).join("");
    html += `
      <div class="v2-strip">
        <div class="v2-strip-head">
          <span class="v2-label">锚定目标期刊（${jTargets.length || 1} 刊适配）</span>
          <div style="display:flex;gap:6px;flex-wrap:wrap;">
            ${jFiles.md ? `<button class="btn xs" onclick="openFile(${JSON.stringify(jFiles.md)})">期刊规范卡 .md ↗</button>` : ""}
            ${jFiles.xlsx ? `<button class="btn xs" onclick="openFile(${JSON.stringify(jFiles.xlsx)})">期刊对比表 .xlsx ↗</button>` : ""}
          </div>
        </div>
        ${chips ? `<div class="v2-chips">${chips}</div>` : ""}
      </div>`;
  }

  // VM-03: Dual-Track Real Parallel Monitor for 02_data & 06b_second_review
  const tracks = v2.parallel_tracks || {};
  const activeParallelKey = (curStage === "06b_second_review") ? "06b_second_review"
    : (curStage === "02_data" ? "02_data" : (p.schema_version === "2.0" ? "02_data" : ""));
  const tr = activeParallelKey ? tracks[activeParallelKey] : null;
  if (tr) {
    const isData = activeParallelKey === "02_data";
    const gM = _trackStateMeta(tr.gemini_status);
    const cM = _trackStateMeta(tr.codex_status);
    const jM = _trackStateMeta(isData ? (tr.merge_status !== "pending" ? tr.merge_status : tr.peer_review_status) : tr.consensus_status);
    const rd = isData ? (v2.data_round || tr.round || 1) : (tr.round || 1);
    const histCount = (v2.data_rounds_history || []).length;
    html += `
      <div class="v2-strip">
        <div class="v2-strip-head">
          <span class="v2-label">${isData ? `双端同题真并行与互评 · 第 ${rd} 轮` : `双端并行编辑视角二审 · 第 ${rd} 轮`}</span>
          <div style="display:flex;gap:6px;align-items:center;">
            ${isData && histCount > 1 ? `<span class="v2-chip">累计 ${histCount} 轮检索</span>` : ""}
            ${v2.has_simulation_or_manual_blueprint ? `<span class="v2-chip warn">✦ 含仿真/人工采集要求</span>` : ""}
          </div>
        </div>
        <div class="v2-parallel-grid">
          <div class="v2-track-box ${gM.cls}" style="${agyCid ? "cursor:pointer;" : ""}" ${agyCid ? `onclick="jumpConv('antigravity','${esc(agyCid)}')"` : ""}>
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span class="v2-label">Gemini 轨</span>
              <span style="display:inline-flex;align-items:center;gap:5px;font-size:12px;color:var(--ink-1);"><span class="dot ${gM.dot}"></span>${gM.txt}</span>
            </div>
            <div style="font-size:12px;color:var(--ink-3);">${isData ? "文献 / 公报 / 质性检索批次" : "目标刊主编视角独立评审"}</div>
          </div>
          <div class="v2-track-box ${cM.cls}" style="${cxSid ? "cursor:pointer;" : ""}" ${cxSid ? `onclick="jumpConv('codex','${esc(cxSid)}')"` : ""}>
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span class="v2-label">GPT / Codex 轨</span>
              <span style="display:inline-flex;align-items:center;gap:5px;font-size:12px;color:var(--ink-1);"><span class="dot ${cM.dot}"></span>${cM.txt}</span>
            </div>
            <div style="font-size:12px;color:var(--ink-3);">${isData ? "脚本采集 / 清洗 / 体检批次" : "编辑录用潜力与反防御审查"}</div>
          </div>
          <div class="v2-track-box ${jM.cls}">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span class="v2-label">${isData ? "交叉互评与择优汇合" : "双端编辑共识矩阵"}</span>
              <span style="display:inline-flex;align-items:center;gap:5px;font-size:12px;color:var(--ink-1);"><span class="dot ${jM.dot}"></span>${jM.txt}</span>
            </div>
            <div style="font-size:12px;color:var(--ink-3);">${isData ? `互评 ${esc(tr.peer_review_status || "待启动")} · 汇合 ${esc(tr.merge_status || "待启动")}` : `共识 ${esc(tr.consensus_status || "待启动")}`}</div>
          </div>
        </div>
      </div>`;
  }

  // VM-04: Dual-Format Reports + Review Scores + Anti-Defensiveness Warning
  const repMap = v2.reports_by_stage || {};
  const repBtns = [];
  const stageLabels = {
    "01_proposal": "方案", "01b_journal_anchor": "期刊卡", "02_data": `数据R${v2.data_round || 1}`,
    "03_draft": "初稿", "04_experiments": "实验", "05_conclusion": "结论",
    "06a_first_review": "初审06A", "06b_second_review": "二审06B",
  };
  Object.entries(repMap).forEach(([sk, pair]) => {
    if (!pair) return;
    const lbl = stageLabels[sk] || sk;
    if (pair.md) repBtns.push(`<button class="btn xs" onclick="openFile(${JSON.stringify(pair.md)})">${esc(lbl)} .md ↗</button>`);
    if (pair.xlsx) repBtns.push(`<button class="btn xs" onclick="openFile(${JSON.stringify(pair.xlsx)})">${esc(lbl)} .xlsx ↗</button>`);
  });

  const rev = v2.review_summary || {};
  const hasScores = (rev.first_review_rigor_score !== null && rev.first_review_rigor_score !== undefined)
    || (rev.second_review_editorial_score !== null && rev.second_review_editorial_score !== undefined)
    || (rev.innovation_edge_score !== null && rev.innovation_edge_score !== undefined)
    || !!rev.anti_defensiveness_warning;

  if (repBtns.length > 0 || hasScores) {
    html += `
      <div class="v2-strip">
        ${repBtns.length > 0 ? `
          <div class="v2-strip-head">
            <span class="v2-label">阶段双格式报告一键直达</span>
            ${v2.has_simulation_or_manual_blueprint && !tr ? `<span class="v2-chip warn">✦ 含仿真/人工采集蓝图</span>` : ""}
          </div>
          <div class="v2-chips">${repBtns.join("")}</div>` : ""}
        ${hasScores ? `
          <div class="v2-score-grid">
            <div class="v2-score-box">
              <span class="v2-label">06A 初审严谨性</span>
              <span class="mono" style="color:var(--ink-1);font-weight:600;">${rev.first_review_rigor_score ?? "—"} / 10</span>
            </div>
            <div class="v2-score-box">
              <span class="v2-label">06B 编辑录用潜力</span>
              <span class="mono" style="color:var(--live);font-weight:600;">${rev.second_review_editorial_score ?? "—"} / 10</span>
            </div>
            <div class="v2-score-box">
              <span class="v2-label">创新锋芒得分</span>
              <span class="mono" style="color:var(--ok);font-weight:600;">${rev.innovation_edge_score ?? "—"} / 10</span>
            </div>
          </div>
          ${rev.anti_defensiveness_warning ? `<div class="v2-chip alert">⚠ 反防御预警：${esc(rev.anti_defensiveness_notes || "检测到过度防御性或自我削弱结论，请按编辑二审建议保持创新锋芒！")}</div>` : ""}` : ""}
      </div>`;
  }
  return html;
}

function renderFormalP0(item) {
  if (item.link_receipt && item.project.current_stage === "maintenance") return renderProofCard(item);
  const p = item.project;
  const ho = item.handoff || {};
  const g = item.gpt_progress || {};
  const prog = item.progress || null;
  const v2 = item.v2 || null;
  const isMaint = prog && prog.lifecycle_phase === "maintenance";
  const folder = p.shared_folder || "";
  const act = ho.next_action;
  const nextMode = p.mode === "gate" ? "auto" : "gate";
  const agyCid = p.antigravity_conversation_id || "";
  const cxSids = p.codex_sessions || {};
  const cxSid = cxSids.second_review_codex || cxSids.first_review || cxSids.review || cxSids.experiments || cxSids.data_codex || cxSids.standby || cxSids.controller || "";
  const code = p.project_code || "001";
  const paperTitle = p.paper_title || p.title || p.slug;
  return `
    <div class="p0-item">
      <div class="p0-row-top">
        <div style="min-width:0;flex:1;">
          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
            <span class="code-pill">${esc(code)}</span>
            <span class="p0-name">${esc(paperTitle)}</span>
            ${renderLifecyclePill(prog)}
          </div>
          <div class="p0-folder">${esc(folder)}</div>
        </div>
        <div style="display:flex;gap:7px;align-items:center;flex-wrap:wrap;">
          ${agyCid ? `<button class="btn xs" onclick="jumpConv('antigravity','${esc(agyCid)}')">跳转 Gemini ↗</button>` : ""}
          ${cxSid ? `<button class="btn xs" onclick="jumpConv('codex','${esc(cxSid)}')">跳转 Codex ↗</button>` : ""}
          <button class="btn xs" onclick="openFolder(${JSON.stringify(folder)})">共同文件夹 ↗</button>
          <button class="btn xs" onclick="openRepeatRoundModal('${esc(p.slug)}','${esc(p.current_stage || "02_data")}')">加跑一轮 ↻</button>
          <button class="btn xs" onclick="toggleMode('${esc(p.slug)}','${nextMode}')">${p.mode === "gate" ? "人工把关" : "自动闭环"} ⇄</button>
          <button class="btn xs" onclick="setProjectLifecycle('${esc(p.slug)}','${isMaint ? "in_progress" : "maintenance"}')">${isMaint ? "恢复进行中" : "转入维护阶段"}</button>
        </div>
      </div>
      ${renderProgressBlock(prog)}
      ${renderV2ProjectPanels(p, v2)}
      <div class="handoff-rail">
        <div>
          <div style="font-size:13px;font-weight:500;color:#FFFFFF;">${esc(ho.handoff_arrow || "")}</div>
          <div style="font-size:12px;color:var(--ink-2);margin-top:2px;">${esc(ho.handoff_label || g.current_activity || "")}</div>
        </div>
        ${act && !isMaint ? `<button class="btn stark" onclick="triggerHandoff('${esc(p.slug)}','${esc(act.stage_key || '')}')">${esc(act.button_label)}</button>` : ""}
      </div>
    </div>`;
}

function renderCollabPair(pair) {
  if (pair.kind === "same_name_pair") {
    const anyLive = pair.antigravity_state === "responding" || pair.codex_state === "responding";
    return `
      <div class="p0-item">
        <div class="p0-row-top">
          <div>
            <div style="display:flex;align-items:center;gap:10px;">
              <span class="dot ${anyLive ? "dot-live" : (pair.unviewed_completed ? "dot-amber" : "dot-ok")}"></span>
              <span class="p0-name">${esc(pair.name)}</span>
              <span class="soft-pill">同名目录联动</span>
            </div>
            ${pair.shared_folder ? `<div class="p0-folder">${esc(pair.shared_folder)}</div>` : ""}
          </div>
          ${pair.shared_folder ? `<button class="btn xs" onclick="openFolder(${JSON.stringify(pair.shared_folder)})">打开共同文件夹 ↗</button>` : ""}
        </div>
        <div class="handoff-rail" style="display:grid;grid-template-columns:1fr 1fr;gap:16px;">
          <div>
            <div class="v2-label" style="margin-bottom:4px;">Antigravity · ${esc(pair.antigravity_label)}</div>
            <div style="font-size:12px;color:var(--ink-3);">${esc(pair.antigravity_activity || "—")}</div>
          </div>
          <div>
            <div class="v2-label" style="margin-bottom:4px;">ChatGPT (${pair.codex_count || 1}) · ${esc(pair.codex_label)}</div>
            <div style="font-size:12px;color:var(--ink-3);">${esc(pair.codex_activity || "—")}</div>
          </div>
        </div>
      </div>`;
  }
  return `
    <div class="p0-item">
      <div class="p0-row-top">
        <div style="display:flex;align-items:center;gap:10px;">
          <span class="dot ${pair.state === "responding" ? "dot-live" : (pair.unviewed_completed ? "dot-amber" : "dot-ok")}"></span>
          <span class="p0-name">${esc(pair.name)}</span>
          <span class="soft-pill">${esc(pair.harness)}</span>
        </div>
        <div style="display:flex;gap:8px;align-items:center;">
          ${pair.shared_folder ? `<button class="btn xs" onclick="openFolder(${JSON.stringify(pair.shared_folder)})">打开目录 ↗</button>` : ""}
          <button class="btn xs" onclick="toggleCollab('${esc(pair.item_key)}', false)">取消置顶</button>
        </div>
      </div>
      <div style="font-size:12px;color:var(--ink-2);margin-top:6px;">${esc(pair.current_activity || "")}</div>
    </div>`;
}

function renderStreamRow(s) {
  const isCx = s.harness === "codex";
  const waiting = s.state === "waiting_for_user";
  const running = s.state === "responding";
  const unv = !!s.unviewed_completed && !waiting && !running;
  const collab = !!s.is_collaborative;
  const isMaster = !!s.is_master_control;
  const targetId = isCx ? (s.session_id || "") : (s.conversation_id || "");
  const title = s.title || s.title_preview || s.project_name || targetId;
  const projTag = isCx ? (s.project_name || "") : (s.model || "Gemini");
  const sub = s.current_activity || "";

  // Color-first 3-state semantics: Neon Green = 待回复, Purple = 工作中, Amber = 待阅读
  const dotCls = waiting ? "dot-input" : (running ? "dot-live" : (unv ? "dot-amber" : "dot-off"));
  const stTxt = waiting ? "待回复" : (running ? "工作中" : (unv ? "待阅读" : "已读"));
  const stCls = waiting ? "input" : (running ? "live" : (unv ? "amber" : "muted"));
  const rowCls = waiting ? "waiting" : (running ? "running" : (unv ? "unread" : ""));

  return `
    <div class="stream-row ${rowCls}" onclick="jumpConv('${isCx ? "codex" : "antigravity"}','${esc(targetId)}')" title="点击立即跳转到该对话">
      <div class="row-gutter"><span class="dot ${dotCls}" title="${stTxt}"></span></div>
      <div class="row-main">
        <div class="row-headline">
          <span class="row-title" style="${waiting ? "color:#E8FFE3;" : ""}" title="${esc(title)}">${esc(title)}</span>
          ${isMaster ? `<span class="row-proj-tag">总控</span>` : (projTag && projTag !== title ? `<span class="row-proj-tag" title="${esc(projTag)}">${esc(projTag)}</span>` : "")}
        </div>
        <div class="row-sub" style="${waiting ? "color:rgba(134,255,112,0.92);" : ""}" title="${esc(sub)}">${esc(sub)}</div>
      </div>
      <div class="row-right">
        <div style="display:flex;align-items:center;gap:10px;">
          <span class="row-state-txt ${stCls}">${stTxt}</span>
          <span class="row-time">${esc((s.updated_at || "").slice(11, 16))}</span>
        </div>
        <div class="row-hover-actions" onclick="event.stopPropagation()">
          <button class="btn ghost xs" onclick="jumpConv('${isCx ? "codex" : "antigravity"}','${esc(targetId)}')">跳转 ↗</button>
          ${isCx && s.cwd ? `<button class="btn ghost xs" onclick="openFolder(${JSON.stringify(s.cwd)})">目录</button>` : ""}
          ${!isMaster ? `<button class="btn ghost xs" onclick="toggleCollab('${esc(s.item_key)}', ${!collab})">${collab ? "取消P0" : "标合作"}</button>` : ""}
        </div>
      </div>
    </div>`;
}

function renderAll(data) {
  const agy = data.harnesses?.antigravity || {};
  const cx = data.harnesses?.codex || {};
  const rt = data.runtime || {};
  const qAgy = data.quotas?.antigravity || {};
  const qCx = data.quotas?.codex || {};
  const projs = data.projects || [];
  const pairs = data.collab_sessions || [];
  const agyList = data.antigravity_sessions || [];
  const cxList = data.associated_sessions || [];
  const notif = data.notifications || {};
  const g = notif.game_state || {};

  document.getElementById("syncClock").textContent = new Date().toLocaleTimeString("en-GB");

  const agyWait = agy.waiting_count || 0;
  const cxWait = cx.waiting_count || 0;
  const agyRun = agy.active_count || 0;
  const cxRun = cx.active_count || 0;
  const agyUnv = agy.unviewed_completed_count || 0;
  const cxUnv = cx.unviewed_completed_count || 0;

  // Sidebar clean right-aligned counts & semantic dots
  document.getElementById("sbCollabCnt").textContent = String(projs.length + pairs.length);
  const sbAgyCnt = document.getElementById("sbAgyCnt");
  const sbAgyDot = document.getElementById("sbAgyDot");
  const agyHot = agyWait || agyRun || agyUnv;
  sbAgyCnt.textContent = String(agyHot || agyList.length);
  sbAgyCnt.className = "sb-count" + (agyWait > 0 ? " has-wait" : (agyRun > 0 ? " has-live" : (agyUnv > 0 ? " has-unread" : "")));
  sbAgyDot.className = "dot " + (agyWait > 0 ? "dot-input" : (agyRun > 0 ? "dot-live" : (agyUnv > 0 ? "dot-amber" : "hidden")));

  const sbCxCnt = document.getElementById("sbCxCnt");
  const sbCxDot = document.getElementById("sbCxDot");
  const cxHot = cxWait || cxRun || cxUnv;
  sbCxCnt.textContent = String(cxHot || cxList.length);
  sbCxCnt.className = "sb-count" + (cxWait > 0 ? " has-wait" : (cxRun > 0 ? " has-live" : (cxUnv > 0 ? " has-unread" : "")));
  sbCxDot.className = "dot " + (cxWait > 0 ? "dot-input" : (cxRun > 0 ? "dot-live" : (cxUnv > 0 ? "dot-amber" : "hidden")));

  // Telemetry Cell 01: Antigravity + Dot-Matrix Quota
  const agyStateCls = agyWait > 0 ? "input" : (agyRun > 0 ? "live" : (rt.antigravity?.running ? "ok" : ""));
  document.getElementById("pillAgyState").className = "soft-pill " + agyStateCls;
  document.getElementById("dotAgy").className = "dot " + (agyWait > 0 ? "dot-input" : (rt.antigravity?.running ? (agyRun > 0 ? "dot-live" : "dot-ok") : "dot-off"));
  document.getElementById("txtAgyRun").textContent = agyWait > 0 ? "待回复" : (rt.antigravity?.running ? (agyRun > 0 ? "工作中" : "在线") : "离线");
  document.getElementById("btnStartAgy").classList.toggle("hidden", !!rt.antigravity?.running);

  const agyRem = qAgy.primary?.remaining_percent;
  const agySec = qAgy.secondary;
  document.getElementById("heroAgyQuota").textContent = agyRem !== null && agyRem !== undefined ? agyRem : "—";
  document.getElementById("heroAgyUnit").textContent = agyRem !== null && agyRem !== undefined ? "%" : "";
  document.getElementById("agyQuotaDesc").textContent = qAgy.available
    ? `${qAgy.primary?.label || "5小时窗口"}${qAgy.primary?.resets_in ? " · " + qAgy.primary.resets_in + "重置" : ""}`
    : "等待额度同步";
  document.getElementById("agyQuotaSub").textContent = agySec
    ? `周额度 ${agySec.remaining_percent}% · ${agySec.resets_in || ""}`
    : (qAgy.source === "agy_cli_usage" ? "agy CLI 实时" : "点击刷新接入");
  renderDotMatrix("dmAgy", agyRem, "violet");

  const elAgyWait = document.getElementById("cntAgyWait");
  elAgyWait.textContent = pad2(agyWait);
  elAgyWait.className = "st-v" + (agyWait > 0 ? " input" : "");
  document.getElementById("cntAgyRun").textContent = pad2(agyRun);
  const elAgyUnv = document.getElementById("cntAgyUnv");
  elAgyUnv.textContent = pad2(agyUnv);
  elAgyUnv.className = "st-v" + (agyUnv > 0 ? " amber" : "");

  // Telemetry Cell 02: ChatGPT / Codex + Dot-Matrix Quota
  const cxStateCls = cxWait > 0 ? "input" : (cxRun > 0 ? "live" : (rt.codex?.running ? "ok" : ""));
  document.getElementById("pillCxState").className = "soft-pill " + cxStateCls;
  document.getElementById("dotCx").className = "dot " + (cxWait > 0 ? "dot-input" : (rt.codex?.running ? (cxRun > 0 ? "dot-live" : "dot-ok") : "dot-off"));
  document.getElementById("txtCxRun").textContent = cxWait > 0 ? "待回复" : (rt.codex?.running ? (cxRun > 0 ? "工作中" : "在线") : "离线");

  const cxRem = qCx.primary?.remaining_percent;
  document.getElementById("heroCxQuota").textContent = cxRem !== null && cxRem !== undefined ? cxRem : "—";
  document.getElementById("cxQuotaDesc").textContent = qCx.primary?.label || "剩余额度";
  document.getElementById("cxQuotaReset").textContent = qCx.primary?.resets_in ? `${qCx.primary.resets_in}后重置` : "—";
  document.getElementById("cxPlanTag").textContent = (qCx.plan_type || "ChatGPT").toUpperCase();
  renderDotMatrix("dmCx", cxRem, "gold");

  const elCxWait = document.getElementById("cntCxWait");
  elCxWait.textContent = pad2(cxWait);
  elCxWait.className = "st-v" + (cxWait > 0 ? " input" : "");
  document.getElementById("cntCxRun").textContent = pad2(cxRun);
  const elCxUnv = document.getElementById("cntCxUnv");
  elCxUnv.textContent = pad2(cxUnv);
  elCxUnv.className = "st-v" + (cxUnv > 0 ? " amber" : "");

  // Telemetry Cell 03: Focus Shield
  document.getElementById("topDndToggle").checked = !!notif.enabled;
  document.getElementById("dndToggle").checked = !!notif.enabled;
  const sbFocusDot = document.getElementById("sbFocusDot");
  if (!notif.enabled) {
    document.getElementById("heroFocusState").textContent = "提醒已暂停";
    document.getElementById("focusDot").className = "dot dot-off";
    sbFocusDot.className = "dot dot-off";
  } else if (g.is_gaming) {
    document.getElementById("heroFocusState").textContent = "游戏中 · 自动静默";
    document.getElementById("focusDot").className = "dot dot-amber";
    sbFocusDot.className = "dot dot-amber";
  } else {
    document.getElementById("heroFocusState").textContent = "桌面正常";
    document.getElementById("focusDot").className = "dot dot-ok";
    sbFocusDot.className = "dot dot-ok";
  }
  document.getElementById("heroFocusDesc").textContent = `${g.reason || "等待前台状态"} · 当前前台 ${g.foreground_process || "—"}`;
  document.getElementById("dndReason").textContent = g.reason || "—";
  document.getElementById("dndProc").textContent = `前台进程：${g.foreground_process || "—"} ${g.foreground_fullscreen ? "（全屏）" : ""}`;
  document.getElementById("dndPending").textContent = `暂存 ${notif.pending_count || 0} 条`;

  // Homepage (01) shows ONLY currently active/in-progress collaborative projects
  // Tab 02 (合作项目) pins Master Control (no progress bar) at top + Active + Idle/Maintenance
  window._masterCtrl = data.master_control || null;
  const hasMaster = !!(data.master_control && data.master_control.project_number);

  const activeProjs = projs.filter(p => (p.progress?.lifecycle_phase || "in_progress") !== "maintenance");
  const idleProjs = projs.filter(p => (p.progress?.lifecycle_phase || "in_progress") === "maintenance");
  const activePairs = pairs.filter(pair =>
    pair.antigravity_state === "responding" || pair.codex_state === "responding" || pair.state === "responding"
  );
  const idlePairs = pairs.filter(pair =>
    !(pair.antigravity_state === "responding" || pair.codex_state === "responding" || pair.state === "responding")
  );

  const activeCount = activeProjs.length + activePairs.length;
  const idleCount = idleProjs.length + idlePairs.length;

  document.getElementById("p0Meta").textContent = `${activeCount} 个进行中`;
  const ovActiveHtml = activeProjs.map(renderFormalP0).join("") + activePairs.map(renderCollabPair).join("");
  const emptyOvP0 = `<div class="empty-box">
    <span>当前暂无正在进行的双端协作项目（系统总控与 ${idleCount} 个后续维护/闲置项目收纳在「合作项目」）</span>
    <button class="btn xs" onclick="switchView('collab')">前往合作项目 →</button>
  </div>`;
  document.getElementById("ovP0Body").innerHTML = ovActiveHtml || emptyOvP0;

  document.getElementById("fullP0Meta").textContent = `${hasMaster ? "总控置顶 · " : ""}${activeCount} 进行中 · ${idleCount} 维护/闲置`;
  const divider = (label) => `<div class="sec-divider">${label}</div>`;
  const masterHtml = hasMaster ? renderMasterControlCard(data.master_control) : "";
  const activeSecHtml = ovActiveHtml ? (divider("进行中的协作项目") + ovActiveHtml) : "";
  const idleHtml = idleProjs.map(renderFormalP0).join("") + idlePairs.map(renderCollabPair).join("");
  const idleSecHtml = idleHtml ? (divider("后续维护与闲置合作项目") + idleHtml) : "";
  const noOtherCollabHint = (!ovActiveHtml && !idleHtml)
    ? `<div class="empty-box"><span>暂无其他科研或论文合作项目 — 点击右上角「+ 新建合作」创建新项目。</span></div>`
    : "";
  document.getElementById("fullP0Body").innerHTML = masterHtml + activeSecHtml + idleSecHtml + noOtherCollabHint;

  // Dual Streams
  document.getElementById("ovAgyStreamMeta").textContent = `${pad2(agyWait)} 待回复 · ${pad2(agyRun)} 工作中 · ${pad2(agyUnv)} 待阅读`;
  document.getElementById("ovCxStreamMeta").textContent = `${pad2(cxWait)} 待回复 · ${pad2(cxRun)} 工作中 · ${pad2(cxUnv)} 待阅读`;
  document.getElementById("ovAgyStream").innerHTML = agyList.slice(0, 7).map(renderStreamRow).join("") || `<div class="empty-box">暂无 Antigravity 对话</div>`;
  document.getElementById("ovCxStream").innerHTML = cxList.slice(0, 9).map(renderStreamRow).join("") || `<div class="empty-box">暂无 ChatGPT 对话</div>`;
  document.getElementById("fullAgyStream").innerHTML = agyList.map(renderStreamRow).join("") || `<div class="empty-box">暂无 Antigravity 对话</div>`;
  document.getElementById("fullCxStream").innerHTML = cxList.map(renderStreamRow).join("") || `<div class="empty-box">暂无 ChatGPT 对话</div>`;

  // Notification Logs
  const hist = notif.history || [];
  document.getElementById("dndLogCount").textContent = `${hist.length} 条`;
  document.getElementById("dndLogList").innerHTML = hist.length
    ? hist.slice().reverse().map(h => `
      <div class="stream-row">
        <div class="row-gutter"><span class="dot ${h.suppressed ? "dot-amber" : "dot-ok"}"></span></div>
        <div class="row-main">
          <div class="row-title">${esc(h.title)}</div>
          <div class="row-sub">[${esc(h.harness)}] ${esc(h.message)}</div>
        </div>
        <div class="row-right"><span class="row-time">${esc((h.time || "").slice(11, 19))}</span></div>
      </div>`).join("")
    : `<div class="empty-box">暂无桌面提醒记录</div>`;
}

async function createSharedProject() {
  const title = document.getElementById("cTitle").value.trim();
  const topic = document.getElementById("cTopic").value.trim();
  if (!title) { showToast("请输入同名项目名称"); return; }
  const r = await fetch("/api/projects/create", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      slug: title, title, topic: topic || title,
      profile: document.getElementById("cProfile").value,
      mode: document.getElementById("cMode").value,
    }),
  });
  const d = await r.json();
  if (r.ok && d.ok) {
    closeModals();
    document.getElementById("cTitle").value = "";
    document.getElementById("cTopic").value = "";
    showToast(`已创建共同文件夹并接入 v2.0 八阶段：${title}`);
    refreshAll(false);
  } else { showToast("创建失败：" + (d.error || "")); }
}
function jumpMaster(harness) {
  const mc = window._masterCtrl || {};
  const id = harness === "codex"
    ? (mc.codex_master?.session_id || "")
    : (mc.antigravity_master?.conversation_id || "8560803e-7072-4c5e-aa0d-c261f8d8ff00");
  if (!id) { showToast("该端总控会话尚未绑定"); return; }
  jumpConv(harness, id);
}
async function submitMasterHandoff() {
  const instruction = document.getElementById("mhInstruction").value.trim();
  const sandbox = document.getElementById("mhSandbox").value;
  closeModals();
  showToast("正在向 GPT 总控派发协同优化任务...");
  const r = await fetch("/api/master-control/handoff", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ instruction, sandbox }),
  });
  const d = await r.json();
  if (r.ok && d.ok) { showToast(d.message || "已交接给 GPT 总控"); refreshAll(false); }
  else { showToast("交接失败：" + (d.error || "")); }
}
async function jumpConv(harness, id) {
  if (!id) return;
  showToast(`正在跳转至 ${harness === "codex" ? "ChatGPT" : "Antigravity"} 对话...`);
  const r = await fetch("/api/jump-conversation", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ harness, id }),
  });
  const d = await r.json();
  if (!d.ok) showToast("跳转失败：" + (d.error || ""));
}
async function openFolder(path) {
  if (!path) return;
  const r = await fetch("/api/open-folder", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ path }),
  });
  const d = await r.json();
  if (!d.ok) showToast("无法打开目录：" + (d.error || ""));
}
async function openFile(path) {
  if (!path) return;
  const r = await fetch("/api/open-file", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ path }),
  });
  const d = await r.json();
  if (!d.ok) showToast("无法打开报告文件：" + (d.error || ""));
}
async function submitRepeatRound() {
  const slug = window._repeatSlug || "";
  const stage_id = document.getElementById("rrStage").value;
  const extra = document.getElementById("rrExtra").value.trim();
  if (!slug) return;
  closeModals();
  showToast(`正在为 ${slug} (${stage_id}) 追加新一轮...`);
  const r = await fetch("/api/projects/repeat-round", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ slug, stage_id, extra }),
  });
  const d = await r.json();
  if (r.ok && d.ok) { showToast(d.message || `已创建 ${stage_id} 新一轮归档`); refreshAll(false); }
  else { showToast("加跑失败：" + (d.error || "")); }
}
async function triggerHandoff(slug, stageKey) {
  showToast("正在执行实时交接...");
  const r = await fetch("/api/handoff/trigger", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ slug, stage_key: stageKey }),
  });
  const d = await r.json();
  if (!d.ok) { showToast("交接失败：" + (d.error || "")); return; }
  if (d.target_engine === "gemini" && d.copy_instruction) {
    try { await navigator.clipboard.writeText(d.copy_instruction); showToast("已生成交接包并复制到剪贴板"); }
    catch { showToast(d.message); }
  } else { showToast(d.message || "已交接给 ChatGPT/Codex 执行"); }
  refreshAll(false);
}
async function toggleMode(slug, mode) {
  await fetch("/api/projects/set-mode", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ slug, mode }),
  });
  showToast(mode === "auto" ? "已切换为自动闭环" : "已切换为人工把关");
  refreshAll(false);
}
async function setProjectLifecycle(slug, lifecycle_phase) {
  const r = await fetch("/api/projects/set-lifecycle", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ slug, lifecycle_phase }),
  });
  if (r.ok) {
    showToast(lifecycle_phase === "maintenance" ? "项目已进入后续维护阶段" : "项目已恢复进行中");
    refreshAll(false);
  }
}
async function toggleCollab(key, pinned) {
  await fetch("/api/collab/pin", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_key: key, pinned }),
  });
  showToast(pinned ? "已置顶为协作项目" : "已取消置顶");
  refreshAll(false);
}
async function saveAgyQuota() {
  const rem = parseFloat(document.getElementById("calRem").value);
  if (isNaN(rem) || rem < 0 || rem > 100) { showToast("请输入 0-100 的百分比"); return; }
  const r = await fetch("/api/calibrate-antigravity", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      remaining_percent: rem,
      plan: document.getElementById("calPlan").value.trim(),
      resets_at_local: document.getElementById("calReset").value.trim(),
    }),
  });
  if (r.ok) { closeModals(); showToast("Antigravity 额度快照已更新"); refreshAll(false); }
}
async function launchHarness(target) {
  showToast("正在检查并启动双端程序...");
  const r = await fetch("/api/harnesses/launch", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ target }),
  });
  const d = await r.json();
  const msg = Object.entries(d.results || {}).map(([k, v]) => `${k}: ${v.action === "already_running" ? "运行中" : (v.ok ? "已启动" : "失败")}`).join(" · ");
  showToast(msg || "完成");
  setTimeout(() => refreshAll(false), 1200);
}
async function testToast() {
  const r = await fetch("/api/notify/test", { method: "POST" });
  const d = await r.json();
  showToast(d.suppressed ? "当前游戏中，已自动静默" : "测试弹窗已发送");
  refreshAll(false);
}
async function toggleNotify(enabled) {
  await fetch("/api/notify/toggle", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ enabled }),
  });
  showToast(enabled ? "已开启非游戏时段桌面提醒" : "已暂停桌面提醒");
  refreshAll(false);
}
async function shutdownServer() {
  if (!confirm("确定停止后台监看与提醒服务？")) return;
  await fetch("/api/shutdown", { method: "POST" }).catch(() => {});
  showToast("后台服务已停止");
}
async function refreshAll(forceQuota) {
  try {
    const url = forceQuota ? "/api/overview?refresh_quota=1" : "/api/overview";
    const resp = await fetch(url);
    const data = await resp.json();
    renderAll(data);
    if (forceQuota) showToast("双程序剩余额度已刷新");
  } catch {
    document.getElementById("syncClock").textContent = "已断开";
  }
}

function showCollaborationLink() {
  if (location.hash === "#collab") switchView("collab");
}
window.addEventListener("hashchange", showCollaborationLink);
showCollaborationLink();
refreshAll(false);
setInterval(() => refreshAll(false), 2000);
</script>
</body>
</html>
"""
