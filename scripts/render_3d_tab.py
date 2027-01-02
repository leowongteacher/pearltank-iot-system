#!/usr/bin/env python3
"""
Hybrid Three.js 3D enclosure view for Pearl Tank (Box B):
  - Dual-row physical layout inside 300x300x170mm enclosure (upper 35mm DIN rail + middle WAGO zone + lower backplate)
  - Real-mm-proportion 3D BoxGeometry shells + matched solid PCB/plastic side colors
  - 28 offline studio Base64 RGBA WebP front textures (38/38 component coverage)
  - Programmatically generated clickable/hoverable 3D Pin Anchors at every terminal
  - Per-slot WAGO 221-415 wire fanout + orthogonal vertical-to-duct CatmullRomCurve3 wiring
  - Front-end JS deterministic wiring-rule validator (ported from verify_wiring.py)
    with interactive pin-to-pin wiring mode and 3D fault animations (smoke/blackout/overflow)
  - Layered SVG leader-line arrows (#overlayArrows) under badges (#overlayBadges) to prevent overlap

Assets:
  - docs/vendor/three.min.js        (offline UMD Three.js)
  - docs/vendor/part_textures.js    (28 offline Base64 RGBA WebP hardware textures)
"""

from __future__ import annotations

THREE_TAB_CSS = """
  .view-tabs {
    display: inline-flex;
    gap: 4px;
    align-items: center;
    flex-wrap: wrap;
    background: #e2e8f0;
    padding: 4px;
    border-radius: 10px;
  }
  .view-tab {
    padding: 5px 12px;
    border-radius: 7px;
    border: 1px solid transparent;
    background: transparent;
    color: #334155;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.15s ease;
  }
  .view-tab:hover {
    background: rgba(255, 255, 255, 0.72);
    border-color: transparent;
    color: #0f172a;
  }
  .view-tab.active {
    background: #0f172a;
    color: #ffffff;
    border-color: #0f172a;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.18);
  }
  .stage-3d {
    display: none;
    position: relative;
    flex: 1;
    min-height: 640px;
    background: radial-gradient(circle at 50% 35%, #f8fafc 0%, #dbe4ef 100%);
    overflow: hidden;
    touch-action: none;
    -webkit-user-select: none;
    user-select: none;
  }
  .stage-3d.active {
    display: block;
  }
  .stage-3d canvas {
    display: block;
    width: 100% !important;
    height: 100% !important;
    outline: none;
    touch-action: none;
    -webkit-user-select: none;
    user-select: none;
  }
  .overlay-3d {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    z-index: 5;
  }
  .hud-3d {
    position: absolute;
    top: 10px;
    left: 10px;
    right: 10px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 6px;
    pointer-events: none;
    z-index: 7;
  }
  .hud-3d-group {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    pointer-events: auto;
    background: rgba(255, 255, 255, 0.93);
    backdrop-filter: blur(6px);
    border: 1px solid rgba(148, 163, 184, 0.55);
    border-radius: 9px;
    padding: 5px 7px;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.08);
  }
  .hud-3d-group button {
    font-size: 11px;
    padding: 4px 8px;
  }
  .hud-3d-group button.fault-btn {
    border-color: rgba(220, 38, 38, 0.35);
    color: #991b1b;
    background: #fef2f2;
  }
  .hud-3d-group button.fault-btn:hover {
    background: #fee2e2;
    border-color: #dc2626;
  }
  .hud-3d-group button.fault-btn.active {
    background: #dc2626;
    color: #fff;
    border-color: #991b1b;
  }
  .hud-3d-group button.mode-btn.active {
    background: #0284c7;
    color: #fff;
    border-color: #0369a1;
  }
  .hud-3d-group button.reset-btn {
    border-color: rgba(15, 118, 110, 0.4);
    color: #0f766e;
    background: #f0fdfa;
  }
  .hud-3d-group button.reset-btn:hover {
    background: #ccfbf1;
  }
  .hud-3d-tip {
    position: absolute;
    bottom: 10px;
    left: 12px;
    font-size: 11px;
    color: #334155;
    background: rgba(255, 255, 255, 0.92);
    border: 1px solid rgba(148, 163, 184, 0.45);
    border-radius: 6px;
    padding: 4px 9px;
    pointer-events: none;
    z-index: 7;
    max-width: calc(50% - 20px);
  }
  .hud-3d-lab {
    position: absolute;
    bottom: 10px;
    right: 12px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 5px;
    pointer-events: auto;
    background: rgba(255, 255, 255, 0.94);
    backdrop-filter: blur(6px);
    border: 1px solid rgba(148, 163, 184, 0.6);
    border-radius: 9px;
    padding: 5px 8px;
    box-shadow: 0 6px 16px rgba(15, 23, 42, 0.12);
    z-index: 7;
  }
  .hud-3d-lab .lab-title {
    font-size: 10.5px;
    font-weight: 700;
    color: #0f172a;
    padding-right: 4px;
    border-right: 1px solid #cbd5e1;
    margin-right: 2px;
  }
  .hud-3d-lab button {
    font-size: 11px;
    padding: 4px 8px;
  }
  .fault-banner-3d {
    display: none;
    position: absolute;
    top: 56px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 9;
    width: min(560px, calc(100% - 32px));
    border-radius: 10px;
    padding: 10px 14px;
    box-shadow: 0 14px 32px rgba(15, 23, 42, 0.32);
    font-size: 12px;
    line-height: 1.45;
    pointer-events: auto;
    border: 2px solid #dc2626;
    background: rgba(15, 23, 42, 0.95);
    color: #f8fafc;
  }
  .fault-banner-3d.ok {
    border-color: #10b981;
    background: rgba(6, 78, 59, 0.95);
  }
  .fault-banner-3d.warn {
    border-color: #f59e0b;
    background: rgba(120, 53, 15, 0.95);
  }
  .fault-banner-3d.fault {
    border-color: #ef4444;
    background: rgba(69, 10, 10, 0.96);
  }
  .fault-banner-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 4px;
  }
  .fault-banner-head strong {
    font-size: 13px;
    color: #fff;
  }
  .fault-code-pill {
    font-family: var(--font-mono);
    font-size: 10px;
    padding: 2px 6px;
    border-radius: 4px;
    background: rgba(255, 255, 255, 0.16);
    color: #fde68a;
  }
  .fault-banner-3d .fb-fix {
    margin-top: 4px;
    color: #bbf7d0;
    font-size: 11.2px;
  }
  .fault-banner-3d .fb-actions {
    margin-top: 6px;
    display: flex;
    justify-content: flex-end;
    gap: 6px;
  }
  .fault-banner-3d .fb-actions button {
    font-size: 11px;
    padding: 3px 9px;
    background: #fff;
    color: #0f172a;
    border: none;
    font-weight: 700;
  }
  .pin-hover-tip {
    display: none;
    position: absolute;
    z-index: 10;
    pointer-events: none;
    padding: 4px 8px;
    border-radius: 6px;
    background: rgba(15, 23, 42, 0.94);
    color: #f8fafc;
    border: 1px solid #38bdf8;
    font-family: var(--font-mono);
    font-size: 10.5px;
    white-space: nowrap;
    box-shadow: 0 6px 16px rgba(15, 23, 42, 0.25);
  }
  .callout-3d {
    display: none;
    position: absolute;
    z-index: 12;
    max-width: 240px;
    padding: 0;
    border-radius: 9px;
    background: rgba(15, 23, 42, 0.94);
    color: #f8fafc;
    border: 1.5px solid #38bdf8;
    box-shadow: 0 10px 26px rgba(15, 23, 42, 0.34);
    font-size: 11px;
    line-height: 1.38;
    pointer-events: auto;
    transform: translate(-50%, -50%);
    overflow: hidden;
  }
  .callout-3d .c3d-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 5px 8px 5px 10px;
    background: rgba(30, 41, 59, 0.98);
    border-bottom: 1px solid rgba(56, 189, 248, 0.25);
    cursor: grab;
    user-select: none;
    touch-action: none;
  }
  .callout-3d .c3d-head:active { cursor: grabbing; }
  .callout-3d .c3d-head strong {
    display: block;
    font-size: 11.8px;
    color: #ffffff;
    margin: 0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .callout-3d .c3d-close {
    flex: 0 0 auto;
    width: 20px;
    height: 20px;
    border-radius: 5px;
    border: 1px solid rgba(148, 163, 184, 0.45);
    background: rgba(15, 23, 42, 0.65);
    color: #cbd5e1;
    font-size: 11px;
    line-height: 1;
    cursor: pointer;
    padding: 0;
  }
  .callout-3d .c3d-close:hover { background: #ef4444; border-color: #ef4444; color: #fff; }
  .callout-3d .c3d-body { padding: 6px 10px 8px; }
  .callout-3d .c3d-sub {
    display: block;
    color: #bae6fd;
    font-family: var(--font-mono);
    font-size: 9.8px;
  }
  .callout-3d .c3d-note {
    display: block;
    color: #fde68a;
    font-size: 10.2px;
    margin-top: 3px;
  }
  .callout-3d .c3d-hint {
    display: block;
    color: #94a3b8;
    font-size: 9.5px;
    margin-top: 4px;
  }
  .fallback-3d {
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 24px;
    text-align: center;
    color: #334155;
    font-size: 13px;
  }
  @media (max-width: 1280px) {
    .hud-3d-tip { display: none; }
    .hud-3d-lab { left: 10px; right: 10px; justify-content: center; }
  }
  @media (max-width: 1120px) {
    .stage-3d { min-height: 460px; height: 62vh; max-height: 680px; }
    .hud-3d { top: 8px; left: 8px; right: 8px; gap: 5px; }
    .hud-3d-group button, .hud-3d-lab button { min-height: 30px; }
  }
  @media (max-width: 640px) {
    .view-tabs {
      display: flex;
      flex-wrap: nowrap;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
      width: 100%;
    }
    .view-tabs::-webkit-scrollbar { display: none; }
    .view-tab {
      flex: 0 0 auto;
      white-space: nowrap;
      padding: 6px 10px;
      font-size: 11.5px;
    }
    .stage-3d { min-height: 360px; height: 56vh; max-height: 520px; }
    .hud-3d {
      top: 6px;
      left: 6px;
      right: 6px;
      flex-direction: column;
      align-items: stretch;
      gap: 4px;
    }
    .hud-3d-group {
      flex-wrap: nowrap;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
      padding: 4px 6px;
      gap: 4px;
    }
    .hud-3d-group::-webkit-scrollbar { display: none; }
    .hud-3d-group button {
      flex: 0 0 auto;
      white-space: nowrap;
      font-size: 10.5px;
      padding: 4px 7px;
      min-height: 28px;
    }
    .hud-3d-lab {
      left: 6px;
      right: 6px;
      bottom: 6px;
      flex-wrap: nowrap;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
      justify-content: flex-start;
      padding: 4px 6px;
      gap: 4px;
    }
    .hud-3d-lab::-webkit-scrollbar { display: none; }
    .hud-3d-lab .lab-title { flex: 0 0 auto; white-space: nowrap; }
    .hud-3d-lab button {
      flex: 0 0 auto;
      white-space: nowrap;
      font-size: 10.5px;
      padding: 4px 7px;
      min-height: 28px;
    }
    .callout-3d { max-width: min(230px, calc(100vw - 28px)); }
    .fault-banner-3d { top: 82px; padding: 8px 10px; font-size: 11px; width: calc(100% - 16px); }
  }
  /* ── Clean 3D View: tour/modal moved to Tab 5 ── */
"""

THREE_TAB_HTML = """
    <div class="stage-3d" id="stage3d">
      <div class="hud-3d">
        <div class="hud-3d-group">
          <button type="button" data-cam="overview">正面總覽</button>
          <button type="button" data-cam="lighting">燈帶區</button>
          <button type="button" data-cam="din">電源與導軌</button>
          <button type="button" data-cam="esp">邏輯區</button>
          <button type="button" data-cam="pump">水泵與繼電器</button>
          <button type="button" data-cam="sensor">Sensor 區</button>
          <button type="button" data-cam="angle">斜角透視</button>
        </div>
        <div class="hud-3d-group">
          <button type="button" id="btnToggleOverviewArrows">引線總覽：關</button>
          <button type="button" id="btnToggleLid" class="active">分區底板：開</button>
          <button type="button" id="btnToggleExternal" class="active">外部元件：顯示</button>
        </div>
      </div>
      <div class="fault-banner-3d" id="faultBanner3d" role="alert"></div>
      <svg class="overlay-3d" id="overlay3d" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <marker id="arrowHead3d" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#0284c7" />
          </marker>
          <marker id="arrowHeadPin" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#0f172a" />
          </marker>
        </defs>
        <g id="overlayArrows"></g>
        <g id="overlayBadges"></g>
      </svg>
      <div class="callout-3d" id="callout3d"></div>
      <div class="pin-hover-tip" id="pinHoverTip"></div>
      <div class="hud-3d-tip">操作：<strong>左鍵／點一下選取零件</strong> · <strong>右鍵／單指拖曳旋轉</strong> · <strong>中鍵平移</strong> · <strong>雙指捏合縮放與平移</strong> · 滾輪縮放</div>
      <div class="hud-3d-lab" id="hud3dLab">
        <span class="lab-title">🧪 防呆驗錯模擬</span>
        <button type="button" class="mode-btn" id="btnWiringTestMode">🔌 試接模式：關</button>
        <button type="button" class="fault-btn" data-fault="overvolt">🔥 5V 灌 3.3V</button>
        <button type="button" class="fault-btn" data-fault="series">💡 指示燈串聯</button>
        <button type="button" class="fault-btn" data-fault="overflow">🌊 補水泵接 NC</button>
        <button type="button" class="reset-btn" id="btnResetFault">✅ 恢復正常</button>
      </div>
    </div>
"""

THREE_TAB_JS = r"""
let activeViewTab = "2d";
let viewer3D = null;

function switchViewTab(tab) {
  activeViewTab = tab;
  document.querySelectorAll(".view-tab").forEach(b => b.classList.toggle("active", b.dataset.tab === tab));
  const stage2d = document.getElementById("svgStage");
  const stage3d = document.getElementById("stage3d");
  if (tab === "2d") {
    stage2d.style.display = "flex";
    stage3d.classList.remove("active");
  } else {
    stage2d.style.display = "none";
    stage3d.classList.add("active");
    if (!viewer3D) init3DViewer();
    else {
      viewer3D.resize();
      viewer3D.syncSelection();
    }
  }
}

// Plan 1 Unified Top-Down Zone Layout (1 unit = 10mm):
//   TOP (y ∈ [+20.4, +28.1]): 上方魚缸水質 Sensor 區 (4 probes: pH/TDS inside B42 mini-box + DS18B20 + ORP)
//   UPPER-LEFT (x ∈ [-43.7, -25.9], y ∈ [+2.7, +24.9]): 外部水泵與超聲波區（對照學校實景：水泵與超聲波位於 Box B 左側）
//   LOWER-LEFT (x ∈ [-43.7, -26.3], y ∈ [-21.3, +0.7]): 燈帶與 24V/12V 主電源區
//   CENTER BOX B (x ∈ [-14.9, +14.9], y ∈ [-14.1, +13.5]): Upper=核心邏輯與繼電器 / Middle=6 WAGO / Lower=DIN 導軌
const LAYOUT_3D = {
  // === TOP ZONE: 上方魚缸水質 Sensor 區 (4 探頭＋B42, y ∈ [+20.4, +28.1], directly above Box B!) ===
  // B42 IP65 Mini Splashproof Box encloses ph_4502c & tds_sen0244 on top-left
  ph_4502c:       { x: -7.6,  y: 26.6,  z: 0.39, w: 5.4,  h: 2.3,  d: 0.78, color: 0x1d4ed8, accent: 0xca8a04 },
  tds_sen0244:    { x: -7.6,  y: 22.2,  z: 0.29, w: 4.4,  h: 2.1,  d: 0.58, color: 0x111827, accent: 0xf59e0b },
  ds18b20:        { x: 11.4,  y: 26.6,  z: 0.28, w: 11.4, h: 2.9,  d: 0.55, color: 0x1e293b, accent: 0x15803d },
  orp_sensor:     { x: 12.4,  y: 22.0,  z: 0.35, w: 13.2, h: 3.2,  d: 0.70, color: 0x1e293b, accent: 0xbe123c },

  // === UPPER-LEFT ZONE: 外部水泵與超聲波區（對照實景照片：水泵與 A02YYUW 位於 Box B 左側）===
  psu_pump1:      { x: -39.6, y: 22.2,  z: 1.20, w: 5.6,  h: 2.8,  d: 2.4,  color: 0x1e293b, accent: 0xea580c },
  pump1_topup:    { x: -30.0, y: 22.2,  z: 1.40, w: 5.4,  h: 3.7,  d: 2.8,  color: 0xea580c, accent: 0xf97316 },
  diode_d1:       { x: -30.0, y: 18.0,  z: 0.45, w: 4.6,  h: 1.4,  d: 0.9,  color: 0x111827, accent: 0xe5e7eb },
  psu_pump2:      { x: -39.6, y: 13.4,  z: 1.20, w: 5.6,  h: 2.8,  d: 2.4,  color: 0x1e293b, accent: 0x1d4ed8 },
  pump2_circ:     { x: -30.0, y: 13.4,  z: 1.40, w: 5.4,  h: 3.7,  d: 2.8,  color: 0x1d4ed8, accent: 0x0284c7 },
  diode_d2:       { x: -30.0, y: 9.2,   z: 0.45, w: 4.6,  h: 1.4,  d: 0.9,  color: 0x111827, accent: 0xe5e7eb },
  a02yyuw:        { x: -30.0, y: 5.2,   z: 0.45, w: 5.4,  h: 3.32, d: 0.45, color: 0x18181b, accent: 0x0284c7 },

  // === LOWER-LEFT ZONE: 燈帶與 24V/12V 主電源區 (x ∈ [-43.7, -26.3], y ∈ [-21.3, +0.7]) ===
  psu_24v_light:  { x: -35.0, y: -1.8,  z: 1.60, w: 8.4,  h: 4.2,  d: 3.2,  color: 0x1e293b, accent: 0x7c3aed },
  sw_light_1:     { x: -40.2, y: -6.8,  z: 0.72, w: 2.35, h: 3.65, d: 1.4,  color: 0x1d4ed8, accent: 0xdc2626 },
  sw_light_2:     { x: -36.4, y: -6.8,  z: 0.72, w: 2.35, h: 3.65, d: 1.4,  color: 0x1d4ed8, accent: 0xdc2626 },
  soft_start_1:   { x: -32.2, y: -6.8,  z: 0.60, w: 2.00, h: 3.90, d: 1.2,  color: 0xe2e8f0, accent: 0xa855f7 },
  soft_start_2:   { x: -28.6, y: -6.8,  z: 0.60, w: 2.00, h: 3.90, d: 1.2,  color: 0xe2e8f0, accent: 0xa855f7 },
  led_bar_1:      { x: -35.0, y: -12.8, z: 0.40, w: 9.8,  h: 1.35, d: 0.8,  color: 0xcbd5e1, accent: 0xfef08a },
  led_bar_2:      { x: -35.0, y: -15.0, z: 0.40, w: 9.8,  h: 1.35, d: 0.8,  color: 0xcbd5e1, accent: 0xfef08a },
  psu_12v_main:   { x: -35.0, y: -18.8, z: 1.60, w: 8.4,  h: 4.2,  d: 3.2,  color: 0x1e293b, accent: 0xb45309 },

  // === CENTER BOX B — UPPER ROW: 核心邏輯與繼電器區 (7 parts, y ∈ [+3.2, +12.8]) ===
  estop_la38:     { x: -12.2, y: 11.3,  z: 1.12, w: 3.0,  h: 3.0,  d: 2.25, color: 0xeab308, accent: 0xdc2626 },
  relay_2ch:      { x: -10.8, y: 6.0,   z: 0.88, w: 5.8,  h: 4.1,  d: 1.75, color: 0x1e40af, accent: 0xbe123c },
  ph_divider:     { x: -3.4,  y: 11.5,  z: 0.24, w: 3.8,  h: 2.6,  d: 0.48, color: 0xd6b47c, accent: 0x92400e },
  ads1115:        { x: -3.4,  y: 7.6,   z: 0.21, w: 3.4,  h: 2.4,  d: 0.42, color: 0x1e40af, accent: 0x3b82f6 },
  ds3231:         { x: -3.4,  y: 4.2,   z: 0.29, w: 3.9,  h: 2.0,  d: 0.58, color: 0x1e3a8a, accent: 0x94a3b8 },
  esp32_s3:       { x: 3.2,   y: 8.2,   z: 0.58, w: 5.9,  h: 7.4,  d: 1.15, color: 0x15803d, accent: 0x0f172a },
  rs485_mod:      { x: 11.4,  y: 8.2,   z: 0.29, w: 5.5,  h: 2.0,  d: 0.58, color: 0x18181b, accent: 0xeab308 },

  // === CENTER BOX B — MIDDLE ROW: 6 顆 221-415 匯流排 (y = -1.6) ===
  wago_24v_pos:   { x: -12.0, y: -1.6,  z: 0.70, w: 2.85, h: 1.75, d: 1.4,  color: 0xcbd5e1, accent: 0x7c3aed },
  wago_24v_neg:   { x: -8.2,  y: -1.6,  z: 0.70, w: 2.85, h: 1.75, d: 1.4,  color: 0xcbd5e1, accent: 0xf97316 },
  wago_12v_pos:   { x: -4.4,  y: -1.6,  z: 0.70, w: 2.85, h: 1.75, d: 1.4,  color: 0xcbd5e1, accent: 0xb45309 },
  wago_12v_neg:   { x: -0.6,  y: -1.6,  z: 0.70, w: 2.85, h: 1.75, d: 1.4,  color: 0xcbd5e1, accent: 0xf97316 },
  wago_5v:        { x: 3.2,   y: -1.6,  z: 0.70, w: 2.85, h: 1.75, d: 1.4,  color: 0xcbd5e1, accent: 0xdc2626 },
  wago_3v3:       { x: 9.8,   y: -1.6,  z: 0.70, w: 5.70, h: 1.95, d: 1.4,  color: 0xcbd5e1, accent: 0xea580c },

  // === CENTER BOX B — LOWER ROW: 單條 35mm C45 開槽 DIN 導軌 (6 parts, y = -9.6) ===
  fuse_24v:       { x: -11.4, y: -9.6,  z: 2.25, w: 1.85, h: 6.0,  d: 4.0,  color: 0xe2e8f0, accent: 0x7c3aed },
  led_ind_24v:    { x: -8.6,  y: -9.6,  z: 1.85, w: 1.75, h: 4.8,  d: 3.2,  color: 0xf1f5f9, accent: 0xdc2626 },
  fuse_12v:       { x: -5.8,  y: -9.6,  z: 2.25, w: 1.85, h: 6.0,  d: 4.0,  color: 0xe2e8f0, accent: 0xb45309 },
  led_ind_12v:    { x: -3.0,  y: -9.6,  z: 1.85, w: 1.75, h: 4.8,  d: 3.2,  color: 0xf1f5f9, accent: 0x16a34a },
  ddr_15g_5:      { x: 1.0,   y: -9.6,  z: 2.75, w: 2.00, h: 7.4,  d: 5.0,  color: 0xe5e7eb, accent: 0x0f766e },
  wago_gnd_logic: { x: 8.6,   y: -9.6,  z: 1.10, w: 8.80, h: 3.45, d: 1.8,  color: 0x94a3b8, accent: 0x2563eb },
};

// Tab 2 visual grouping: treat all 5 tank sensors (incl. pH-4502C & TDS SEN0244) as external sensor group
const TAB2_EXTERNAL_SENSOR_IDS = new Set(["ph_4502c", "tds_sen0244", "orp_sensor", "ds18b20", "a02yyuw"]);
function isTab2External(cid, comps) {
  return comps?.[cid]?.mounting === "external" || TAB2_EXTERNAL_SENSOR_IDS.has(cid);
}

// Map all 38 components to their real studio texture key in window.PEARL_PART_TEXTURES
const TEX_KEY_MAP = {
  esp32_s3: "esp32_s3",
  relay_2ch: "relay_2ch",
  ddr_15g_5: "ddr_15g_5",
  wago_24v_pos: "wago_221",
  wago_24v_neg: "wago_221",
  wago_12v_pos: "wago_221",
  wago_12v_neg: "wago_221",
  wago_5v: "wago_221",
  wago_gnd_logic: "din_gnd_busbar",
  wago_3v3: "wago_221_x2",
  fuse_24v: "fuse_rt18",
  fuse_12v: "fuse_rt18",
  ph_4502c: "ph_4502c",
  ph_divider: "ph_divider",
  ads1115: "ads1115",
  ds3231: "ds3231",
  tds_sen0244: "tds_sen0244",
  rs485_mod: "rs485_mod",
  estop_la38: "estop_la38",
  psu_24v_light: "psu_gst36b24",
  psu_12v_main: "psu_gst25b12",
  psu_pump1: "psu_pump_12v",
  psu_pump2: "psu_pump_24v",
  pump1_topup: "pump_dc",
  pump2_circ: "pump_dc",
  diode_d1: "diode_1n5408",
  diode_d2: "diode_1n5408",
  a02yyuw: "a02yyuw",
  ds18b20: "ds18b20",
  orp_sensor: "orp_sensor",
  led_ind_24v: "din_ind_24v",
  led_ind_12v: "din_ind_12v",
  sw_light_1: "lxw20_sw",
  sw_light_2: "lxw20_sw",
  soft_start_1: "soft_start_24v",
  soft_start_2: "soft_start_24v",
  led_bar_1: "led_bar_24v",
  led_bar_2: "led_bar_24v",
};

// Exact pixel-measured (u, v) pin coordinates on each real studio hardware photograph (0..1 left->right, top->bottom)
// Verified visually via backups/raw_part_textures/_uv_grid.jpg & _pin_alignment_check.jpg!
const PIN_UV_MAP = {
  esp32_s3: {
    PIN_3V3_OUT: [0.113, 0.096], // L01 3V3
    GPIO5:       [0.113, 0.249], // L05 IO5 (A02YYUW TX -> RX)
    GPIO6:       [0.112, 0.289], // L06 IO6 (TX -> A02YYUW RX)
    GPIO15:      [0.113, 0.365], // L08 IO15 (RS485 RXD)
    GPIO8:       [0.113, 0.519], // L12 IO8 (I2C SDA)
    GPIO9:       [0.112, 0.634], // L15 IO9 (I2C SCL)
    GPIO13:      [0.113, 0.789], // L19 IO13 (DS18B20 DQ)
    GPIO14:      [0.112, 0.829], // L20 IO14 (RS485 TXD)
    VIN_5V:      [0.112, 0.866], // L21 5V
    GND:         [0.113, 0.906], // L22 GND
    GPIO38:      [0.885, 0.441], // R10 IO38 (Relay IN2 -> NC2)
    GPIO21:      [0.883, 0.749], // R18 IO21 (Relay IN1 -> NO1)
  },
  ph_4502c: {
    // Real 6-pin PH-4502C: V+ / G / G / Po / Do / To (two G pins tied; Po is pin 4!)
    VCC: [0.88, 0.263],
    GND: [0.88, 0.347],
    PO:  [0.88, 0.515],
  },
  tds_sen0244: {
    GND:  [0.84, 0.37], // TOP "-" silkscreen!
    VCC:  [0.84, 0.49], // MID "+" silkscreen!
    AOUT: [0.84, 0.61], // BOT "A" silkscreen!
  },
  ads1115: {
    // Authentic Taobao single-row bottom 10-pin header: VDD GND SCL SDA ADDR ALRT A0 A1 A2 A3
    VDD:  [0.117, 0.89],
    GND:  [0.197, 0.89],
    SCL:  [0.281, 0.89],
    SDA:  [0.367, 0.89],
    AIN0: [0.639, 0.89],
    AIN1: [0.722, 0.89],
  },
  ds18b20: {
    VCC: [0.04, 0.283],
    DQ:  [0.04, 0.500],
    GND: [0.04, 0.717],
  },
  led_ind_24v: { POS: [0.288, 0.853], NEG: [0.720, 0.852] },
  led_ind_12v: { POS: [0.288, 0.853], NEG: [0.720, 0.852] },
  sw_light_1: { NC21_NEG: [0.344, 0.900], NC22_POS: [0.652, 0.900] },
  sw_light_2: { NC21_NEG: [0.344, 0.900], NC22_POS: [0.652, 0.900] },
  soft_start_1: { VIN_NEG: [0.171, 0.940], VIN_POS: [0.318, 0.940], VOUT_POS: [0.655, 0.940], VOUT_NEG: [0.796, 0.940] },
  soft_start_2: { VIN_NEG: [0.171, 0.940], VIN_POS: [0.318, 0.940], VOUT_POS: [0.655, 0.940], VOUT_NEG: [0.796, 0.940] },
  led_bar_1: { POS: [0.95, 0.323], NEG: [0.95, 0.677] },
  led_bar_2: { POS: [0.95, 0.323], NEG: [0.95, 0.677] },
  ds3231: {
    SCL: [0.16, 0.44],
    SDA: [0.16, 0.56],
    VCC: [0.16, 0.67],
    GND: [0.16, 0.78],
  },
  a02yyuw: {
    // Exact silver-ferrule tip centers on 520x320 a02yyuw.webp (Red VCC / Yellow TX / White RX / Black GND)
    VCC: [0.055, 0.54],
    TX:  [0.055, 0.65],
    RX:  [0.055, 0.76],
    GND: [0.055, 0.87],
  },
  rs485_mod: {
    // Official Waveshare TTL TO RS485 (C) silkscreen side: Left TTL (GND/RXD/TXD/VCC top->bottom), Right RS485 (PE/B-/A+ top->bottom)
    GND:     [0.035, 0.245],
    RXD:     [0.035, 0.407],
    TXD:     [0.035, 0.571],
    VCC:     [0.035, 0.738],
    RS485_B: [0.965, 0.495],
    RS485_A: [0.965, 0.824],
  },
  relay_2ch: {
    VCC_5V: [0.09, 0.22],
    IN1:    [0.09, 0.29],
    IN2:    [0.09, 0.36],
    GND:    [0.09, 0.43],
    NC1:    [0.82, 0.18],
    COM1:   [0.82, 0.30],
    NO1:    [0.82, 0.42],
    NC2:    [0.82, 0.57],
    COM2:   [0.82, 0.69],
    NO2:    [0.82, 0.81],
  },
  // Mean Well DDR-15G-5 official datasheet: TOP=Output (Pin1 +Vo left, Pin2 -Vo right); BOTTOM=Input (Pin3 -Vin left, Pin4 +Vin right)
  ddr_15g_5: {
    VOUT_POS: [0.39, 0.07],
    VOUT_NEG: [0.62, 0.07],
    VIN_NEG:  [0.39, 0.93],
    VIN_POS:  [0.62, 0.93],
  },
  fuse_24v: { IN: [0.500, 0.025], OUT: [0.495, 0.975] },
  fuse_12v: { IN: [0.500, 0.025], OUT: [0.495, 0.975] },
  ph_divider: { IN: [0.39, 0.87], GND: [0.50, 0.87], OUT: [0.61, 0.87] },
};

// Local pin offsets for non-photographed / external parts (relative to component center)
const PIN_3D_OFFSETS = {
  "psu_24v_light.V_POS": [4.0,  0.8, 0.25], "psu_24v_light.V_NEG": [4.0, -0.8, 0.25],
  "led_ind_24v.POS": [-0.37, -1.69, 0.5], "led_ind_24v.NEG": [0.38, -1.69, 0.5],
  "wago_24v_pos.BUS": [0.0, -0.62, 0.72],
  "wago_24v_neg.BUS": [0.0, -0.62, 0.72],
  "sw_light_1.NC21_NEG": [-0.38, -1.52, 0.75], "sw_light_1.NC22_POS": [0.38, -1.52, 0.75],
  "sw_light_2.NC21_NEG": [-0.38, -1.52, 0.75], "sw_light_2.NC22_POS": [0.38, -1.52, 0.75],
  "soft_start_1.VIN_NEG":  [-0.68, -1.80, 0.65], "soft_start_1.VIN_POS":  [-0.38, -1.80, 0.65],
  "soft_start_1.VOUT_POS": [ 0.32, -1.80, 0.65], "soft_start_1.VOUT_NEG": [ 0.62, -1.80, 0.65],
  "soft_start_2.VIN_NEG":  [-0.68, -1.80, 0.65], "soft_start_2.VIN_POS":  [-0.38, -1.80, 0.65],
  "soft_start_2.VOUT_POS": [ 0.32, -1.80, 0.65], "soft_start_2.VOUT_NEG": [ 0.62, -1.80, 0.65],
  "led_bar_1.POS": [4.6,  0.28, 0.2], "led_bar_1.NEG": [4.6, -0.28, 0.2],
  "led_bar_2.POS": [4.6,  0.28, 0.2], "led_bar_2.NEG": [4.6, -0.28, 0.2],
  "psu_12v_main.V_POS": [4.0,  0.8, 0.25], "psu_12v_main.V_NEG": [4.0, -0.8, 0.25],
  "led_ind_12v.POS": [-0.37, -1.69, 0.5], "led_ind_12v.NEG": [0.38, -1.69, 0.5],
  "wago_12v_pos.BUS": [0.0, -0.62, 0.72], "wago_12v_neg.BUS": [0.0, -0.62, 0.72],
  "wago_5v.BUS": [0.0, -0.62, 0.72], "wago_gnd_logic.BUS": [0.0, -0.62, 0.72], "wago_3v3.BUS": [0.0, -0.62, 0.72],
  "estop_la38.IN": [-1.45, 0.72, 0.50], "estop_la38.OUT": [-1.45, -0.72, 0.50],
  "psu_pump1.V_POS": [2.8,  0.65, 0.30], "psu_pump1.V_NEG": [2.8, -0.65, 0.30],
  "pump1_topup.POS": [-2.4,  0.88, 0.30], "pump1_topup.NEG": [-2.4, -0.88, 0.30],
  "diode_d1.CATHODE": [-2.2, 0.0, 0.25], "diode_d1.ANODE": [2.2, 0.0, 0.25],
  "psu_pump2.V_POS": [2.8,  0.65, 0.30], "psu_pump2.V_NEG": [2.8, -0.65, 0.30],
  "pump2_circ.POS":  [-2.4,  0.88, 0.30], "pump2_circ.NEG":  [-2.4, -0.88, 0.30],
  "diode_d2.CATHODE": [-2.2, 0.0, 0.25], "diode_d2.ANODE": [2.2, 0.0, 0.25],
  "a02yyuw.VCC": [-1.7,  0.65, 0.25], "a02yyuw.TX": [-1.7,  0.22, 0.25], "a02yyuw.RX": [-1.7, -0.22, 0.25], "a02yyuw.GND": [-1.7, -0.65, 0.25],
  "ds18b20.VCC": [-5.25,  0.52, 0.32], "ds18b20.DQ": [-5.25, 0.0, 0.32], "ds18b20.GND": [-5.25, -0.52, 0.32],
  "orp_sensor.VCC_12V": [-6.05,  0.80, 0.36], "orp_sensor.GND_12V": [-6.05,  0.26, 0.36],
  "orp_sensor.RS485_A": [-6.05, -0.26, 0.36], "orp_sensor.RS485_B": [-6.05, -0.80, 0.36],
};

// Auto-populate exact 3D offsets from PIN_UV_MAP onto front texture plane (spec.w*1.04 x spec.h*1.04)
// DIN fuse holders & pilot lamps recess wire cages vertically behind the front face (depth z ≈ 0.15)
for (const [cid, pins] of Object.entries(PIN_UV_MAP)) {
  const sp = LAYOUT_3D[cid];
  if (!sp) continue;
  const isDinCage = cid === "fuse_24v" || cid === "fuse_12v" || cid === "led_ind_24v" || cid === "led_ind_12v";
  const fw = sp.w * 1.04, fh = sp.h * 1.04, fz = isDinCage ? 0.15 : (sp.d * 0.46 + 0.06);
  for (const [pid, uv] of Object.entries(pins)) {
    PIN_3D_OFFSETS[`${cid}.${pid}`] = [(uv[0] - 0.5) * fw, (0.5 - uv[1]) * fh, fz];
  }
}

// Physical port UV layouts (strict 1-wire-per-hole matching real textures!)
const WAGO_SLOT_U = [0.13, 0.315, 0.50, 0.685, 0.87];
const WAGO_SLOT_V = 0.90;
// Real CMK420 dual-row DIN GND busbar (din_gnd_busbar.webp 560x220): 10 TOP + 10 BOTTOM holes = 20 distinct ports!
const CMK420_COL_U = [0.100, 0.189, 0.277, 0.366, 0.454, 0.543, 0.632, 0.720, 0.809, 0.896];
const CMK420_TOP_V = 0.085;
const CMK420_BOT_V = 0.915;
const CMK420_TOP_WIRES = new Set(["W25", "W27", "W31", "W35", "W37", "W39", "W45"]);
// Bridged 2x 221-415 (wago_221_x2.webp): 8 usable ports (skipping bridged inner ports 5 & 6)
const WAGO_X2_USABLE_U = [0.063, 0.153, 0.244, 0.334, 0.666, 0.756, 0.847, 0.937];
const WAGO_X2_SLOT_V = 0.76;

function getWagoSlotOffsets(cid, spec) {
  const s = spec || LAYOUT_3D[cid];
  if (!s) return [];
  const fw = s.w * 1.04, fh = s.h * 1.04, fz = s.d * 0.46 + 0.06;
  if (cid === "wago_gnd_logic") {
    const topY = (0.5 - CMK420_TOP_V) * fh;
    const botY = (0.5 - CMK420_BOT_V) * fh;
    const topSlots = CMK420_COL_U.map(u => [(u - 0.5) * fw, topY, fz]);
    const botSlots = CMK420_COL_U.map(u => [(u - 0.5) * fw, botY, fz]);
    return topSlots.concat(botSlots); // 0..9 = top row, 10..19 = bottom row
  }
  if (cid === "wago_3v3") {
    const y = (0.5 - WAGO_X2_SLOT_V) * fh;
    return WAGO_X2_USABLE_U.map(u => [(u - 0.5) * fw, y, fz]);
  }
  const y = (0.5 - WAGO_SLOT_V) * fh;
  return WAGO_SLOT_U.map(u => [(u - 0.5) * fw, y, fz]);
}

function get3DPinPos(pinRef) {
  const [cid] = pinRef.split(".");
  const spec = LAYOUT_3D[cid];
  if (!spec) return null;
  const off = PIN_3D_OFFSETS[pinRef] || [0, 0, spec.d * 0.5];
  return [spec.x + off[0], spec.y + off[1], spec.z + off[2]];
}

// Cache per-wire WAGO lever port assignment so wires fan out cleanly left->right with zero cone tangle!
let _wagoPortCacheRef = null;
let _wagoPortCacheMap = null;

function buildWagoWirePortMap(wires) {
  const byWago = {};
  (wires || []).forEach(w => {
    ["from", "to"].forEach(side => {
      const ref = w[side];
      const [cid, pid] = ref.split(".");
      if (cid.startsWith("wago_") && pid === "BUS") {
        if (!byWago[cid]) byWago[cid] = [];
        const otherRef = side === "from" ? w.to : w.from;
        const otherPos = get3DPinPos(otherRef) || [0, 0, 0];
        byWago[cid].push({ key: `${w.id}.${side}`, wid: w.id, otherX: otherPos[0], otherY: otherPos[1] });
      }
    });
  });

  const out = {};
  for (const [cid, list] of Object.entries(byWago)) {
    const spec = LAYOUT_3D[cid];
    if (!spec) continue;
    const slots = getWagoSlotOffsets(cid, spec);
    if (cid === "wago_gnd_logic") {
      // Split CMK420 cleanly: top 10 ports (0..9) for interior logic/upward wires; bottom 10 (10..19) for bottom U-drip wires
      const topList = list.filter(it => CMK420_TOP_WIRES.has(it.wid));
      const botList = list.filter(it => !CMK420_TOP_WIRES.has(it.wid));
      const sortFn = (a, b) => (a.otherX - b.otherX) || (a.otherY - b.otherY) || a.wid.localeCompare(b.wid);
      topList.sort(sortFn);
      botList.sort(sortFn);
      const topPicks = [0, 1, 3, 4, 6, 7, 9];
      const botPicks = [1, 3, 6, 8];
      topList.forEach((item, i) => {
        const si = topList.length <= topPicks.length ? topPicks[i] : Math.min(9, i);
        const s = slots[si];
        out[item.key] = { pos: [spec.x + s[0], spec.y + s[1], spec.z + s[2]], slotIdx: si, tier: 0, isTop: true };
      });
      botList.forEach((item, i) => {
        const colIdx = botList.length <= botPicks.length ? botPicks[i] : Math.min(9, i);
        const si = 10 + colIdx;
        const s = slots[si];
        out[item.key] = { pos: [spec.x + s[0], spec.y + s[1], spec.z + s[2]], slotIdx: si, tier: 0, isTop: false };
      });
      continue;
    }
    // Sort by target X coordinate so left-bound wires take left ports and right-bound wires take right ports
    list.sort((a, b) => (a.otherX - b.otherX) || (a.otherY - b.otherY) || a.wid.localeCompare(b.wid));
    const n = list.length;
    if (n <= slots.length) {
      // Strict 1-wire-per-hole: assign every wire its own dedicated physical terminal hole!
      const picks = (slots.length === 5 && n < 5)
        ? (n === 1 ? [2] : n === 2 ? [1, 3] : n === 3 ? [0, 2, 4] : [0, 1, 3, 4])
        : Array.from({ length: n }, (_, i) => i);
      list.forEach((item, i) => {
        const s = slots[picks[i]];
        out[item.key] = {
          pos: [spec.x + s[0], spec.y + s[1], spec.z + s[2]],
          slotIdx: picks[i],
          tier: 0,
          isTop: false,
        };
      });
    } else {
      // Fallback only if a future YAML violates max_ports (caught by verify_wiring.py)
      list.forEach((item, i) => {
        const si = i % slots.length;
        const s = slots[si];
        const tier = Math.floor(i / slots.length);
        out[item.key] = {
          pos: [spec.x + s[0] + tier * 0.12, spec.y + s[1], spec.z + s[2] + tier * 0.18],
          slotIdx: si,
          tier,
        };
      });
    }
  }
  return out;
}

function getWireEndpoint3D(w, side, allWires) {
  const ref = w[side];
  const [cid, pid] = ref.split(".");
  if (cid.startsWith("wago_") && pid === "BUS" && allWires && allWires.length > 0) {
    if (_wagoPortCacheRef !== allWires) {
      _wagoPortCacheRef = allWires;
      _wagoPortCacheMap = buildWagoWirePortMap(allWires);
    }
    const entry = _wagoPortCacheMap[`${w.id}.${side}`];
    if (entry) return entry.pos.slice();
  }
  return get3DPinPos(ref);
}

function isDinBottomPin(pinRef) {
  const [cid, pid] = pinRef.split(".");
  if (cid.startsWith("wago_") && pid === "BUS") return true;
  if ((cid === "fuse_24v" || cid === "fuse_12v") && pid === "OUT") return true;
  if ((cid === "led_ind_24v" || cid === "led_ind_12v") && (pid === "POS" || pid === "NEG")) return true;
  // Mean Well DDR-15G-5 official datasheet: BOTTOM terminals are DC INPUT (-Vin / +Vin)!
  if (cid === "ddr_15g_5" && (pid === "VIN_POS" || pid === "VIN_NEG")) return true;
  return false;
}

function isDinTopPin(pinRef) {
  const [cid, pid] = pinRef.split(".");
  if ((cid === "fuse_24v" || cid === "fuse_12v") && pid === "IN") return true;
  // Mean Well DDR-15G-5 official datasheet: TOP terminals are DC OUTPUT (+Vo / -Vo)!
  if (cid === "ddr_15g_5" && (pid === "VOUT_POS" || pid === "VOUT_NEG")) return true;
  return false;
}

function isDinTopPort(w, side) {
  const ref = w[side];
  const [cid, pid] = ref.split(".");
  return cid === "wago_gnd_logic" && pid === "BUS" && CMK420_TOP_WIRES.has(w.id);
}

// Compute ruler-straight 90° orthogonal 3D cable paths for Plan 1 Unified Layout!
// Guarantees:
//   1. Strict vertical stubs on EVERY busbar port (downward for bottom holes; UPWARD for CMK420 top holes!)
//   2. Strictly horizontal/vertical axis-aligned segments in Z plane (zero diagonal/wavy spaghetti)
//   3. Zero unrelated pump/GND wires cutting across fuse_24v / led_ind_24v / fuse_12v / led_ind_12v!
function computeWire3DPoints(w, idx, comps, allWires) {
  const wireList = allWires || (typeof DATA !== "undefined" ? DATA.wires : []);
  const fc = w.from.split(".")[0];
  const tc = w.to.split(".")[0];
  const p0 = getWireEndpoint3D(w, "from", wireList);
  const p1 = getWireEndpoint3D(w, "to", wireList);
  if (!p0 || !p1) return null;

  // Deterministic Z-plane spacing so crossing wires clear cleanly in depth without clipping
  const zLane = 1.95 + (idx % 7) * 0.08;
  const s0 = isDinTopPort(w, "from")
    ? [p0[0], p0[1] + 0.55, p0[2]]
    : isDinBottomPin(w.from) ? [p0[0], p0[1] - 0.55, p0[2]] : null;
  const s1 = isDinTopPort(w, "to")
    ? [p1[0], p1[1] + 0.55, p1[2]]
    : isDinBottomPin(w.to) ? [p1[0], p1[1] - 0.55, p1[2]] : null;

  // Helper to build a strictly axis-aligned (X or Y one-at-a-time) polyline from pA -> pB through XY waypoints
  // Preserves exact downward WAGO stub at start/end if present.
  const route = (pts, zPlane) => {
    const z = zPlane ?? zLane;
    const out = [pts[0]];
    for (let i = 1; i < pts.length; i++) {
      const prev = out[out.length - 1];
      const cur = pts[i];
      if (i === 1 && s0 && pts[1] === s0) {
        out.push([cur[0], cur[1], cur[2]]);
        continue;
      }
      if (i === pts.length - 1 && s1 && pts[i - 1] === s1) {
        out.push([cur[0], cur[1], cur[2]]);
        continue;
      }
      if (Math.abs(cur[0] - prev[0]) < 1e-4 && Math.abs(cur[1] - prev[1]) < 1e-4 && Math.abs(cur[2] - prev[2]) < 1e-4) {
        continue;
      }
      out.push([cur[0], cur[1], i === pts.length - 1 ? cur[2] : z]);
    }
    return out;
  };

  // Explicit helper for WAGO->target paths with strict downward stub first
  const wagoTo = (wP, wS, midPts, tP, zPlane) => {
    const z = zPlane ?? zLane;
    const arr = [wP, wS, [wS[0], wS[1], z]];
    for (const m of midPts) arr.push([m[0], m[1], z]);
    arr.push([tP[0], midPts[midPts.length - 1][1], z]);
    arr.push([tP[0], tP[1], z]);
    arr.push(tP);
    return arr;
  };

  // Explicit helper for WAGO->target ending horizontally into target Y
  const wagoToH = (wP, wS, midPts, tP, zPlane) => {
    const z = zPlane ?? zLane;
    const arr = [wP, wS, [wS[0], wS[1], z]];
    for (const m of midPts) arr.push([m[0], m[1], z]);
    arr.push([midPts[midPts.length - 1][0], tP[1], z]);
    arr.push([tP[0], tP[1], z]);
    arr.push(tP);
    return arr;
  };

  // Clean up duplicate consecutive points while keeping exact WAGO stub intact
  const clean = (arr) => {
    const out = [arr[0]];
    for (let i = 1; i < arr.length; i++) {
      const a = out[out.length - 1], b = arr[i];
      if (Math.abs(a[0] - b[0]) > 1e-4 || Math.abs(a[1] - b[1]) > 1e-4 || Math.abs(a[2] - b[2]) > 1e-4) {
        out.push(b);
      }
    }
    return out;
  };

  // === 1. LOWER-LEFT 24V LIGHTING CIRCUIT (W01–W14, W73) ===
  // All cross-box external wires descend outside Box B to nested U-drip loops (y ∈ [-22.0, -16.0])
  // and enter ONLY through the Box B bottom wall (y = -14.8). ZERO top/side wall crossings!
  switch (w.id) {
    case "W01": // psu_24v_light.V_POS -> fuse_24v.IN (far-left U-drip xIn=-14.55, straight down into top cage!)
      return clean([p0, [-16.70, p0[1], 2.15], [-16.70, -16.40, 2.15], [-14.55, -16.40, 2.15], [-14.55, -5.50, 2.15], [p1[0], -5.50, 2.15], [p1[0], p1[1], 2.02], p1]);
    case "W02": // fuse_24v.OUT -> wago_24v_pos.BUS (clean vertical gap between fuse_24v and led_ind_24v)
      return clean([p0, [p0[0], -13.25, p0[2]], [-10.00, -13.25, 2.02], [-10.00, -3.50, 2.02], [s1[0], -3.50, 2.02], s1, p1]);
    case "W73": // wago_24v_pos.BUS -> led_ind_24v.POS (JD9 bottom-left 1/+ terminal, routed via left vertical gap x=-9.72)
      return clean([p0, s0, [s0[0], -5.10, 2.04], [-9.72, -5.10, 2.04], [-9.72, -12.35, 2.04], [p1[0], -12.35, 2.04], [p1[0], p1[1], 2.02], p1]);
    case "W03": // led_ind_24v.NEG (JD9 bottom-right 2/- terminal) -> wago_24v_neg.BUS (clean vertical gap between led_ind_24v and fuse_12v)
      return clean([p0, [p0[0], -12.75, p0[2]], [-7.20, -12.75, 2.06], [-7.20, -3.90, 2.06], [s1[0], -3.90, 2.06], s1, p1]);
    case "W04": // psu_24v_light.V_NEG -> wago_24v_neg.BUS (left U-drip xOut=-18.20, yDrip=-17.60, xIn=-12.95)
      return clean([p0, [-18.20, p0[1], 2.18], [-18.20, -17.60, 2.18], [-12.95, -17.60, 2.18], [-12.95, -4.30, 2.18], [s1[0], -4.30, 2.18], s1, p1]);
    case "W05": // wago_24v_pos.BUS -> sw_light_1.NC22_POS (bottom 22+ spade tab!)
      return clean([p0, s0, [s0[0], -4.60, 2.24], [-14.85, -4.60, 2.24], [-14.85, -16.80, 2.24], [-17.20, -16.80, 2.24], [-17.20, -10.10, 2.24], [p1[0], -10.10, 2.24], [p1[0], p1[1] - 0.55, 2.24], p1]);
    case "W06": // wago_24v_pos.BUS -> sw_light_2.NC22_POS (bottom 22+ spade tab!)
      return clean([p0, s0, [s0[0], -4.95, 2.30], [-15.05, -4.95, 2.30], [-15.05, -17.20, 2.30], [-17.70, -17.20, 2.30], [-17.70, -10.50, 2.30], [p1[0], -10.50, 2.30], [p1[0], p1[1] - 0.55, 2.30], p1]);
    case "W07": // sw_light_1.NC21_NEG -> soft_start_1.VIN_POS (bottom 21- spade -> bottom red IN V+)
      return clean([p0, [p0[0], -9.45, 2.10], [p1[0], -9.45, 2.10], p1]);
    case "W08": // sw_light_2.NC21_NEG -> soft_start_2.VIN_POS (bottom 21- spade -> bottom red IN V+)
      return clean([p0, [p0[0], -9.80, 2.16], [p1[0], -9.80, 2.16], p1]);
    case "W09": // soft_start_1.VIN_NEG -> wago_24v_neg.BUS (left U-drip xIn=-13.25)
      return clean([p0, [p0[0], -10.90, 2.12], [-18.70, -10.90, 2.12], [-18.70, -18.00, 2.12], [-13.25, -18.00, 2.12], [-13.25, -3.75, 2.12], [s1[0], -3.75, 2.12], s1, p1]);
    case "W10": // soft_start_2.VIN_NEG -> wago_24v_neg.BUS (left U-drip xIn=-13.50)
      return clean([p0, [p0[0], -11.30, 2.18], [-19.20, -11.30, 2.18], [-19.20, -18.40, 2.18], [-13.50, -18.40, 2.18], [-13.50, -3.35, 2.18], [s1[0], -3.35, 2.18], s1, p1]);
    case "W11": // soft_start_1.VOUT_POS -> led_bar_1.POS
      return clean([p0, [p0[0], -10.25, 2.02], [-27.60, -10.25, 2.02], [-27.60, p1[1], 2.02], p1]);
    case "W12": // soft_start_1.VOUT_NEG -> led_bar_1.NEG
      return clean([p0, [p0[0], -10.60, 2.08], [-27.20, -10.60, 2.08], [-27.20, p1[1], 2.08], p1]);
    case "W13": // soft_start_2.VOUT_POS -> led_bar_2.POS
      return clean([p0, [p0[0], -10.25, 2.14], [-26.80, -10.25, 2.14], [-26.80, p1[1], 2.14], p1]);
    case "W14": // soft_start_2.VOUT_NEG -> led_bar_2.NEG
      return clean([p0, [p0[0], -10.60, 2.20], [-26.40, -10.60, 2.20], [-26.40, p1[1], 2.20], p1]);

    // === 2. LOWER-LEFT 12V MAIN POWER & DIN DDR-15G-5 (W15–W21, W24–W27) ===
    case "W15": // psu_12v_main.V_POS -> fuse_12v.IN (routed UP left duct xIn=-12.65 -> middle bus -> straight down into top cage!)
      return clean([p0, [-21.20, p0[1], 2.10], [-21.20, -20.00, 2.10], [-12.65, -20.00, 2.10], [-12.65, -5.85, 2.10], [p1[0], -5.85, 2.10], [p1[0], p1[1], 2.02], p1]);
    case "W16": // fuse_12v.OUT -> wago_12v_pos.BUS (clean vertical gap between fuse_12v and led_ind_12v)
      return clean([p0, [p0[0], -13.25, p0[2]], [-4.40, -13.25, 2.04], [-4.40, -3.50, 2.04], [s1[0], -3.50, 2.04], s1, p1]);
    case "W17": // psu_12v_main.V_NEG -> wago_12v_neg.BUS (left U-drip xOut=-21.70, yDrip=-20.40, xIn=-1.25 clear of led_ind_12v!)
      return clean([p0, [-21.70, p0[1], 2.16], [-21.70, -20.40, 2.16], [-1.25, -20.40, 2.16], [-1.25, -3.60, 2.16], [s1[0], -3.60, 2.16], s1, p1]);
    case "W18": // wago_12v_pos.BUS -> led_ind_12v.POS (JD9 bottom-left 1/+ terminal, routed via left vertical gap x=-4.12)
      return clean([p0, s0, [s0[0], -5.10, 2.04], [-4.12, -5.10, 2.04], [-4.12, -12.35, 2.04], [p1[0], -12.35, 2.04], [p1[0], p1[1], 2.02], p1]);
    case "W19": // led_ind_12v.NEG (JD9 bottom-right 2/- terminal) -> wago_12v_neg.BUS (clean gap right of led_ind_12v)
      return clean([p0, [p0[0], -12.75, p0[2]], [-1.60, -12.75, 2.08], [-1.60, -3.90, 2.08], [s1[0], -3.90, 2.08], s1, p1]);
    case "W20": // wago_12v_pos.BUS -> ddr_15g_5.VIN_POS (bottom input)
      return clean([p0, s0, [s0[0], -4.70, 2.22], [-0.55, -4.70, 2.22], [-0.55, -13.80, 2.22], [p1[0], -13.80, 2.22], [p1[0], p1[1], 2.22], p1]);
    case "W21": // ddr_15g_5.VIN_NEG (bottom input) -> wago_12v_neg.BUS
      return clean([p0, [p0[0], -13.40, p0[2]], [-0.15, -13.40, 2.14], [-0.15, -4.30, 2.14], [s1[0], -4.30, 2.14], s1, p1]);
    case "W24": // ddr_15g_5.VOUT_POS (top output) -> wago_5v.BUS (straight UP!)
      return clean([p0, [p0[0], -3.40, p0[2]], [s1[0], -3.40, 2.18], s1, p1]);
    case "W25": // ddr_15g_5.VOUT_NEG (top output) -> CMK420 TOP port 8 (step Z at stub, straight horizontal!)
      return clean([p0, [p0[0], p0[1], 2.12], [p0[0], -5.75, 2.12], [s1[0], -5.75, 2.12], [s1[0], s1[1], 2.12], s1, p1]);
    case "W26": // wago_5v.BUS -> esp32_s3.VIN_5V
      return clean(wagoToH(p0, s0, [[s0[0], -3.00], [-0.35, -3.00]], p1, 2.24));
    case "W27": // CMK420 TOP port 7 -> esp32_s3.GND (step Z at stub, monotonic staircase y=-6.05!)
      return clean([p0, s0, [s0[0], s0[1], 2.28], [s0[0], -6.05, 2.28], [2.42, -6.05, 2.28], [2.42, -0.20, 2.28], [-0.75, -0.20, 2.28], [-0.75, p1[1], 2.28], p1]);

    // === 3. BOX B INTERIOR LOGIC, 3.3V & GND (CMK420 TOP ports exit straight UP!) ===
    case "W28": // esp32_s3.PIN_3V3_OUT -> wago_3v3.BUS
      return clean([p0, [-0.10, p0[1], 2.18], [-0.10, 12.60, 2.18], [7.30, 12.60, 2.18], [7.30, -3.20, 2.18], [s1[0], -3.20, 2.18], s1, p1]);
    case "W34": // wago_5v.BUS -> relay_2ch.VCC_5V
      return clean(wagoToH(p0, s0, [[s0[0], -3.80], [-14.30, -3.80]], p1, 2.34));
    case "W35": // CMK420 TOP port 1 -> relay_2ch.GND (lowest staircase y=-7.25, runs ABOVE DIN row — ZERO line under fuses/LEDs!)
      return clean([p0, s0, [s0[0], s0[1], 2.36], [s0[0], -7.25, 2.36], [-14.05, -7.25, 2.36], [-14.05, p1[1], 2.36], p1]);
    case "W36": // wago_3v3.BUS -> ads1115.VDD
      return clean(wagoTo(p0, s0, [[s0[0], -3.60], [5.75, -3.60], [5.75, 0.60], [p1[0], 0.60]], p1, 2.04));
    case "W37": // CMK420 TOP port 4 -> ads1115.GND (monotonic staircase y=-6.65!)
      return clean([p0, s0, [s0[0], s0[1], 2.10], [s0[0], -6.65, 2.10], [2.68, -6.65, 2.10], [2.68, 1.00, 2.10], [p1[0], 1.00, 2.10], [p1[0], p1[1], 2.10], p1]);
    case "W38": // wago_3v3.BUS -> ds3231.VCC
      return clean(wagoToH(p0, s0, [[s0[0], -4.00], [6.15, -4.00], [6.15, 0.20], [-5.85, 0.20]], p1, 2.16));
    case "W39": // CMK420 TOP port 2 -> ds3231.GND (monotonic staircase y=-6.95!)
      return clean([p0, s0, [s0[0], s0[1], 2.22], [s0[0], -6.95, 2.22], [3.12, -6.95, 2.22], [3.12, -0.20, 2.22], [-6.25, -0.20, 2.22], [-6.25, p1[1], 2.22], p1]);
    case "W31": // CMK420 TOP port 5 -> ph_divider.GND (monotonic staircase y=-6.35!)
      return clean([p0, s0, [s0[0], s0[1], 2.28], [s0[0], -6.35, 2.28], [3.32, -6.35, 2.28], [3.32, 1.40, 2.28], [-5.45, 1.40, 2.28], [-5.45, 9.45, 2.28], [p1[0], 9.45, 2.28], [p1[0], p1[1], 2.28], p1]);
    case "W44": // wago_3v3.BUS -> rs485_mod.VCC
      return clean(wagoToH(p0, s0, [[s0[0], -4.40], [7.75, -4.40]], p1, 2.06));
    case "W45": // CMK420 TOP port 10 -> rs485_mod.GND (goes RIGHT at y=-7.25!)
      return clean([p0, s0, [s0[0], s0[1], 2.12], [s0[0], -7.25, 2.12], [13.02, -7.25, 2.12], [13.02, -4.55, 2.12], [8.20, -4.55, 2.12], [8.20, p1[1], 2.12], p1]);
    case "W46": // esp32_s3.GPIO8 -> ads1115.SDA
      return clean(route([p0, [-1.15, p0[1]], [-1.15, 5.80], [p1[0], 5.80], [p1[0], p1[1]], p1], 2.02));
    case "W47": // esp32_s3.GPIO9 -> ads1115.SCL
      return clean(route([p0, [-1.55, p0[1]], [-1.55, 5.40], [p1[0], 5.40], [p1[0], p1[1]], p1], 2.08));
    case "W48": // esp32_s3.GPIO8 -> ds3231.SDA
      return clean(route([p0, [-1.15, p0[1]], [-1.15, 2.65], [-5.65, 2.65], [-5.65, p1[1]], p1], 2.14));
    case "W49": // esp32_s3.GPIO9 -> ds3231.SCL
      return clean(route([p0, [-1.55, p0[1]], [-1.55, 2.25], [-6.05, 2.25], [-6.05, p1[1]], p1], 2.20));
    case "W53": // esp32_s3.GPIO14 -> rs485_mod.TXD
      return clean(route([p0, [-0.40, p0[1]], [-0.40, 3.70], [6.95, 3.70], [6.95, p1[1]], p1], 2.10));
    case "W54": // rs485_mod.RXD -> esp32_s3.GPIO15
      return clean(route([p0, [7.35, p0[1]], [7.35, 3.30], [-0.80, 3.30], [-0.80, p1[1]], p1], 2.16));
    case "W58": // ph_divider.OUT -> ads1115.AIN0
      return clean(route([p0, [p0[0], 9.65], [-1.35, 9.65], [-1.35, 6.05], [p1[0], 6.05], [p1[0], p1[1]], p1], 2.04));

    // === 4. UPPER-LEFT EXTERNAL PUMPS & A02YYUW ULTRASONIC ↔ BOX B (ALL via bottom U-drip!) ===
    case "W60": // esp32_s3.GPIO21 -> relay_2ch.IN1 (interior)
      return clean(route([p0, [6.50, p0[1]], [6.50, 1.80], [-13.95, 1.80], [-13.95, p1[1]], p1], 2.36));
    case "W61": // esp32_s3.GPIO38 -> relay_2ch.IN2 (interior)
      return clean(route([p0, [6.90, p0[1]], [6.90, 2.20], [-14.35, 2.20], [-14.35, p1[1]], p1], 2.42));
    case "W62": // psu_pump1.V_POS -> estop_la38.IN (left U-drip xOut=-16.20, yDrip=-16.00, xIn=-14.80)
      return clean([p0, [-35.2, p0[1], 2.24], [-35.2, 24.6, 2.24], [-16.20, 24.6, 2.24], [-16.20, -16.00, 2.24], [-14.80, -16.00, 2.24], [-14.80, p1[1], 2.24], [p1[0], p1[1], 2.24], p1]);
    case "W63": // estop_la38.OUT -> relay_2ch.COM1 (interior)
      return clean(route([p0, [-14.65, p0[1]], [-14.65, 9.05], [-7.25, 9.05], [-7.25, p1[1]], p1], 2.20));
    case "W64": // relay_2ch.NO1 -> pump1_topup.POS (far-left vertical duct xIn=-13.70, clear of DIN fuses/LEDs!)
      return clean([p0, [-6.55, p0[1], 2.32], [-6.55, -4.55, 2.32], [-13.70, -4.55, 2.32], [-13.70, -18.80, 2.32], [-19.70, -18.80, 2.32], [-19.70, 25.10, 2.32], [-34.4, 25.10, 2.32], [-34.4, p1[1], 2.32], [p1[0], p1[1], 2.32], p1]);
    case "W65": // pump1_topup.NEG -> psu_pump1.V_NEG
      return clean(route([p0, [-34.8, p0[1]], [-34.8, p1[1]], p1], 2.04));
    case "W66": // diode_d1.CATHODE -> pump1_topup.POS
      return clean(route([p0, [-33.7, p0[1]], [-33.7, p1[1]], p1], 2.10));
    case "W67": // diode_d1.ANODE -> pump1_topup.NEG
      return clean(route([p0, [-26.6, p0[1]], [-26.6, 19.6], [-33.1, 19.6], [-33.1, p1[1]], p1], 2.16));
    case "W68": // psu_pump2.V_POS -> relay_2ch.COM2 (far-left vertical duct xIn=-14.00, clear of DIN fuses/LEDs!)
      return clean([p0, [-35.4, p0[1], 2.26], [-35.4, 7.70, 2.26], [-20.20, 7.70, 2.26], [-20.20, -19.20, 2.26], [-14.00, -19.20, 2.26], [-14.00, -4.85, 2.26], [-6.30, -4.85, 2.26], [-6.30, p1[1], 2.26], [p1[0], p1[1], 2.26], p1]);
    case "W69": // relay_2ch.NC2 -> pump2_circ.POS (far-left vertical duct xIn=-14.30, clear of DIN fuses/LEDs!)
      return clean([p0, [-6.05, p0[1], 2.38], [-6.05, -5.20, 2.38], [-14.30, -5.20, 2.38], [-14.30, -19.60, 2.38], [-20.70, -19.60, 2.38], [-20.70, 7.30, 2.38], [-34.5, 7.30, 2.38], [-34.5, p1[1], 2.38], [p1[0], p1[1], 2.38], p1]);
    case "W70": // pump2_circ.NEG -> psu_pump2.V_NEG
      return clean(route([p0, [-34.9, p0[1]], [-34.9, p1[1]], p1], 2.04));
    case "W71": // diode_d2.CATHODE -> pump2_circ.POS
      return clean(route([p0, [-33.7, p0[1]], [-33.7, p1[1]], p1], 2.10));
    case "W72": // diode_d2.ANODE -> pump2_circ.NEG
      return clean(route([p0, [-26.6, p0[1]], [-26.6, 10.7], [-33.1, 10.7], [-33.1, p1[1]], p1], 2.16));

    // === 4b. A02YYUW ULTRASONIC (PUMP ZONE, zero-crossing nested L-bundle into left U-drip!) ===
    case "W51": // a02yyuw.TX -> esp32_s3.GPIO5
      return clean([p0, [-34.0, p0[1], 2.14], [-34.0, 1.80, 2.14], [-23.20, 1.80, 2.14], [-23.20, -21.60, 2.14], [-1.20, -21.60, 2.14], [-1.20, -4.60, 2.14], [-2.50, -4.60, 2.14], [-2.50, 1.60, 2.14], [-0.35, 1.60, 2.14], [-0.35, p1[1], 2.14], [p1[0], p1[1], 2.14], p1]);
    case "W52": // esp32_s3.GPIO6 -> a02yyuw.RX
      return clean([p0, [-0.05, p0[1], 2.20], [-0.05, 2.00, 2.20], [-2.25, 2.00, 2.20], [-2.25, -5.00, 2.20], [-0.90, -5.00, 2.20], [-0.90, -21.20, 2.20], [-22.70, -21.20, 2.20], [-22.70, 2.20, 2.20], [-33.6, 2.20, 2.20], [-33.6, p1[1], 2.20], [p1[0], p1[1], 2.20], p1]);
    case "W42": // wago_3v3.BUS -> a02yyuw.VCC (strict downward WAGO stub first, outermost zero-crossing L!)
      return clean([p0, s0, [s0[0], -4.20, 2.26], [2.15, -4.20, 2.26], [2.15, -22.00, 2.26], [-23.70, -22.00, 2.26], [-23.70, 1.40, 2.26], [-34.4, 1.40, 2.26], [-34.4, p1[1], 2.26], [p1[0], p1[1], 2.26], p1]);
    case "W43": // wago_gnd_logic.BUS -> a02yyuw.GND (step Z at stub, innermost zero-crossing L!)
      return clean([p0, s0, [s0[0], s0[1], 2.32], [s0[0], -12.00, 2.32], [-0.60, -12.00, 2.32], [-0.60, -20.80, 2.32], [-22.20, -20.80, 2.32], [-22.20, 2.60, 2.32], [-33.2, 2.60, 2.32], [-33.2, p1[1], 2.32], [p1[0], p1[1], 2.32], p1]);

    // === 5. TOP 4 WATER-QUALITY PROBES — 2 SEPARATED BUNDLES VIA RIGHT CORRIDOR + BOTTOM U-DRIP ===
    // Bundle 2 (INNER, DS18B20+ORP, 7 wires) -> Box B bottom Hole 2 (x = 14.08, xIn ∈ [13.30, 14.86])
    // Bundle 1 (OUTER, B42 pH+TDS, 6 wires)  -> Box B bottom Hole 1 (x = 3.50,  xIn ∈ [2.85,  4.15])
    case "W55": // rs485_mod.RS485_A -> orp_sensor.RS485_A (Hole 2)
      return clean([p0, [14.86, p0[1], 2.06], [14.86, -16.00, 2.06], [16.20, -16.00, 2.06], [16.20, 15.60, 2.06], [4.60, 15.60, 2.06], [4.60, p1[1], 2.06], [p1[0], p1[1], 2.06], p1]);
    case "W56": // rs485_mod.RS485_B -> orp_sensor.RS485_B (Hole 2)
      return clean([p0, [14.60, p0[1], 2.12], [14.60, -16.45, 2.12], [16.65, -16.45, 2.12], [16.65, 15.95, 2.12], [5.10, 15.95, 2.12], [5.10, p1[1], 2.12], [p1[0], p1[1], 2.12], p1]);
    case "W50": // esp32_s3.GPIO13 -> ds18b20.DQ (Hole 2)
      return clean([p0, [-0.35, p0[1], 2.22], [-0.35, 2.80, 2.22], [14.08, 2.80, 2.22], [14.08, -17.35, 2.22], [17.55, -17.35, 2.22], [17.55, 16.65, 2.22], [2.50, 16.65, 2.22], [2.50, p1[1], 2.22], [p1[0], p1[1], 2.22], p1]);
    case "W59": // tds_sen0244.AOUT -> ads1115.AIN1 (Hole 1: B42)
      return clean([p0, [-2.60, p0[1], 2.18], [-2.60, 19.45, 2.18], [21.15, 19.45, 2.18], [21.15, -20.95, 2.18], [3.89, -20.95, 2.18], [3.89, -3.70, 2.18], [5.05, -3.70, 2.18], [5.05, 2.40, 2.18], [-1.15, 2.40, 2.18], [-1.15, 5.65, 2.18], [p1[0], 5.65, 2.18], [p1[0], p1[1], 2.18], p1]);
    case "W57": // ph_4502c.PO -> ph_divider.IN (Hole 1: B42)
      return clean([p0, [-4.20, p0[1], 2.24], [-4.20, 19.80, 2.24], [21.60, 19.80, 2.24], [21.60, -21.40, 2.24], [4.15, -21.40, 2.24], [4.15, -4.00, 2.24], [5.45, -4.00, 2.24], [5.45, 2.00, 2.24], [-5.75, 2.00, 2.24], [-5.75, 9.55, 2.24], [p1[0], 9.55, 2.24], [p1[0], p1[1], 2.24], p1]);
  }

  // === 6. TOP 4 WATER-QUALITY PROBES — 8 POWER/GND FEEDERS (STRICTLY SEPARATED INTO 2 BUNDLES) ===
  const SENSOR_POWER_LANES = {
    // Bundle 2 (INNER, DS18B20+ORP) -> Hole 2 centered at x = 14.08
    W40: { yLow: -3.50, xIn: 14.34, xOut: 17.10, yDrip: -16.90, yTop: 16.30, xEntry: 2.00 },  // wago_3v3 -> ds18b20.VCC
    W22: { yLow: -5.45, xIn: 13.82, xOut: 18.00, yDrip: -17.80, yTop: 17.00, xEntry: 3.60 },  // wago_12v_pos -> orp_sensor.VCC_12V
    W23: { yLow: -5.15, xIn: 13.56, xOut: 18.45, yDrip: -18.25, yTop: 17.35, xEntry: 4.10 },  // orp_sensor.GND_12V -> wago_12v_neg
    W41: { yLow: -12.00, xIn: 13.30, xOut: 18.90, yDrip: -18.70, yTop: 17.70, xEntry: 3.00 }, // wago_gnd_logic -> ds18b20.GND
    // Bundle 1 (OUTER, B42 pH+TDS) -> Hole 1 centered at x = 3.50
    W29: { yLow: -4.85, xIn: 3.63, xOut: 19.35, yDrip: -19.15, yTop: 18.05, xEntry: -3.70 },  // wago_5v -> ph_4502c.VCC
    W30: { yLow: -12.80, xIn: 3.37, xOut: 19.80, yDrip: -19.60, yTop: 18.40, xEntry: -3.20 }, // wago_gnd_logic -> ph_4502c.GND
    W33: { yLow: -12.40, xIn: 3.11, xOut: 20.25, yDrip: -20.05, yTop: 18.75, xEntry: -1.60 }, // wago_gnd_logic -> tds_sen0244.GND
    W32: { yLow: -3.40, xIn: 2.85, xOut: 20.70, yDrip: -20.50, yTop: 19.10, xEntry: -2.10 },  // wago_5v -> tds_sen0244.VCC
  };
  if (SENSOR_POWER_LANES[w.id]) {
    const lane = SENSOR_POWER_LANES[w.id];
    const fromIsWago = fc.startsWith("wago_");
    const wP = fromIsWago ? p0 : p1;
    const wS = fromIsWago ? s0 : s1;
    const tP = fromIsWago ? p1 : p0;
    const zP = 2.02 + (lane.xOut - 16.2) * 0.08;
    const arr = lane.direct
      ? clean([
          wP,
          wS,
          [wS[0], wS[1], zP],
          [wS[0], lane.yDrip, zP],
          [lane.xOut, lane.yDrip, zP],
          [lane.xOut, lane.yTop, zP],
          [lane.xEntry, lane.yTop, zP],
          [lane.xEntry, tP[1], zP],
          tP,
        ])
      : clean([
          wP,
          wS,
          [wS[0], wS[1], zP],
          [wS[0], lane.yLow, zP],
          [lane.xIn, lane.yLow, zP],
          [lane.xIn, lane.yDrip, zP],
          [lane.xOut, lane.yDrip, zP],
          [lane.xOut, lane.yTop, zP],
          [lane.xEntry, lane.yTop, zP],
          [lane.xEntry, tP[1], zP],
          tP,
        ]);
    return fromIsWago ? arr : arr.reverse();
  }

  // Fallback strictly orthogonal lane (unused for W01–W73)
  const midY = (p0[1] + p1[1]) * 0.5;
  const arr = [p0];
  if (s0) arr.push(s0);
  const startPt = s0 || p0;
  const endPt = s1 || p1;
  arr.push([startPt[0], midY, zLane], [endPt[0], midY, zLane]);
  if (s1) arr.push(s1);
  arr.push(p1);
  return clean(arr);
}

// =============================================================================
// Front-end JS Deterministic Wiring Validator (mirrored from verify_wiring.py)
// Zero THREE dependency so Node unit tests can execute directly!
// =============================================================================
function validateTestConnectionJS(pinRefA, pinRefB, data) {
  const mk = (ok, severity, faultType, code, title, detail, fix, targetComp) => ({
    ok, severity, faultType, code, title, detail, fix, targetComp: targetComp || "",
  });
  if (!pinRefA || !pinRefB || pinRefA === pinRefB) {
    return mk(false, "warn", "none", "SAME_PIN", "請選擇兩個不同的端子", "起點與終點相同，無法建立測試導線。", "請再點選另一個元件的 3D 端子錨點。", "");
  }
  const [cA, pA] = pinRefA.split(".");
  const [cB, pB] = pinRefB.split(".");
  const compA = data.components[cA], compB = data.components[cB];
  const dA = compA?.pins?.[pA], dB = compB?.pins?.[pB];
  if (!dA || !dB) {
    return mk(false, "warn", "none", "SCHEMA", "無效端子", `找不到端子定義：${pinRefA} 或 ${pinRefB}`, "請確認 hardware/wiring.yaml 腳位表。", cA);
  }

  const pair = new Set([pinRefA, pinRefB]);
  const has = (a, b) => pair.has(a) && pair.has(b);

  // Rule 1: Series pilot lamp (causes downstream voltage drop / blackout!)
  const series24 = ["sw_light_1.NC22_POS", "sw_light_2.NC22_POS", "soft_start_1.VIN_POS", "soft_start_2.VIN_POS"];
  const series12 = ["ddr_15g_5.VIN_POS", "wago_12v_pos.BUS", "orp_sensor.VCC_12V"];
  if (
    (pair.has("led_ind_24v.NEG") && series24.some(x => pair.has(x))) ||
    (pair.has("led_ind_12v.NEG") && series12.some(x => pair.has(x)))
  ) {
    const tgt = pair.has("led_ind_12v.NEG") ? "ddr_15g_5" : "led_ind_24v";
    return mk(
      false, "fault", "blackout", "SERIES_INDICATOR",
      "💡 致命錯誤：指示燈誤接「串聯」→ 全機無電！",
      `${pinRefA} ↔ ${pinRefB} 把導軌 LED 指示燈（內阻約 1.2k–2.4kΩ）串聯在主供電迴路中，電流被限制在 <10mA，導致下游 DDR-15G-5 與 ESP32-S3 電壓暴跌無法啟動！`,
      "正確接法：指示燈正極「並聯」接於 Fuse 輸出端（24V/12V+），負極直回對應負極分線排（正常亮、斷 Fuse 熄）。",
      tgt
    );
  }

  // Rule 2: Pump fail-safe contacts (top-up NO / circ NC / e-stop isolation)
  if (has("relay_2ch.NC1", "pump1_topup.POS")) {
    return mk(
      false, "fault", "overflow", "PUMP_FAILSAFE",
      "🌊 致命安全違規：補水泵誤接 NC1 → 斷電水缸溢流！",
      "將 12V 自動補水泵接至繼電器 NC1（常閉）：當 ESP32 當機、斷電或拔線時，繼電器彈回 NC1 閉合，補水泵會失控長開，導致珍珠缸溢流浸濕走廊！",
      "正確接法：補水泵正極必須接 relay_2ch.NO1（常開），NC1 必須空置，確保斷電立即停泵。",
      "pump1_topup"
    );
  }
  if (has("relay_2ch.NO2", "pump2_circ.POS")) {
    return mk(
      false, "fault", "blackout", "PUMP_FAILSAFE",
      "🚨 致命安全違規：主循環泵誤接 NO2 → 斷電缺氧風險！",
      "將 24V 主循環泵接至繼電器 NO2（常開）：ESP32 離線或當機時水泵立即停止，三角帆蚌可能因停水缺氧受損。",
      "正確接法：主循環泵正極必須接 relay_2ch.NC2（常閉），NO2 必須空置，確保斷電仍持續循環保氧。",
      "pump2_circ"
    );
  }
  if ((cA === "estop_la38" || cB === "estop_la38") &&
      ["pump2_circ", "psu_pump2"].includes(cA === "estop_la38" ? cB : cA) ||
      has("estop_la38.IN", "relay_2ch.COM2") || has("estop_la38.OUT", "relay_2ch.COM2") ||
      has("estop_la38.IN", "relay_2ch.NC2") || has("estop_la38.OUT", "relay_2ch.NC2")) {
    return mk(
      false, "fault", "blackout", "PUMP_FAILSAFE",
      "🚨 安全違規：LA38 急停按鈕誤切主循環泵！",
      "急停按鈕只可切斷第 1 路補水泵防淹水，嚴禁串接主循環泵迴路，否則誤觸急停會令全缸停水缺氧。",
      "正確接法：急停按鈕僅串接 psu_pump1.V_POS → estop_la38 → relay_2ch.COM1。",
      "pump2_circ"
    );
  }

  // Rule 3: Flyback diode reversed polarity -> dead short
  if (has("diode_d1.ANODE", "pump1_topup.POS") || has("diode_d1.CATHODE", "pump1_topup.NEG") ||
      has("diode_d2.ANODE", "pump2_circ.POS") || has("diode_d2.CATHODE", "pump2_circ.NEG")) {
    const tgt = (cA === "diode_d2" || cB === "diode_d2") ? "diode_d2" : "diode_d1";
    return mk(
      false, "fault", "smoke", "FLYBACK_REVERSE",
      "🔥 致命反接：1N5408 續流二極管正負極裝反 → 燒毀短路！",
      `${pinRefA} ↔ ${pinRefB} 導致電源經二極管正向導通形成近乎 0Ω 短路，火牛保護跳掣或二極管發燙冒煙！`,
      "正確接法：白色銀環端（CATHODE 陰極）必須接水泵正極（+），無環端（ANODE 陽極）接水泵負極（−）。",
      tgt
    );
  }

  // Rule 4: pH-4502C PO bypassing 2:1 voltage divider directly into ADS1115 AIN0
  if (has("ph_4502c.PO", "ads1115.AIN0")) {
    return mk(
      false, "fault", "smoke", "PH_DIVIDER_BYPASS",
      "🔥 過壓燒板：pH-4502C PO 直連 ADS1115 AIN0（未經分壓）！",
      "pH-4502C 由 5V 供電，PO 最高輸出 5.0V，直接進入 3.3V 供電的 ADS1115 AIN0（耐壓上限 VDD+0.3V ≈ 3.6V，安全值 ≤ 3.3V）會擊穿 ADC 輸入保護二極管！",
      "正確接法：ph_4502c.PO → ph_divider.IN（10kΩ + 10kΩ 2:1 分壓）→ ph_divider.OUT（≤2.50V）→ ads1115.AIN0，韌體讀數 × 2。",
      "ads1115"
    );
  }

  // Rule 5: Galvanic isolation violation across gnd_domains
  if (dA.gnd_domain !== dB.gnd_domain) {
    const tgt = (cA === "esp32_s3" || cB === "esp32_s3") ? "esp32_s3" : cB;
    return mk(
      false, "fault", "smoke", "ISOLATION",
      "🔥 電氣隔離擊穿：違規跨接不同接地域！",
      `${pinRefA}（${dA.gnd_domain}）↔ ${pinRefB}（${dB.gnd_domain}）破壞了隔離型 DDR-15G-5／光耦繼電器／隔離 RS485 的電氣屏障，可能將水泵感性突波或 24V 電位導入 3.3V 主控！`,
      "正確接法：請嚴格維持 5 個獨立接地域分離（24V 燈光、12V 輸入/ORP、統一邏輯星形地、12V 補水泵、24V 循環泵）。",
      tgt
    );
  }

  // Rule 6: Power-to-GND dead short
  const aIsGnd = dA.direction === "gnd", bIsGnd = dB.direction === "gnd";
  if (aIsGnd !== bIsGnd) {
    const otherD = aIsGnd ? dB : dA;
    const isValidFlybackGnd = otherD.direction === "passive" && ((cA.startsWith("diode_") && pA === "ANODE") || (cB.startsWith("diode_") && pB === "ANODE"));
    if (!isValidFlybackGnd && Number(otherD.voltage || 0) > 0.1) {
      const tgt = aIsGnd ? cB : cA;
      return mk(
        false, "fault", "smoke", "SHORT",
        "🔥 電源短路：帶電端子直接短接至 GND！",
        `${pinRefA}（${dA.voltage}V/${dA.direction}）↔ ${pinRefB}（${dB.voltage}V/${dB.direction}）形成低阻短路，會燒斷 2A 保險絲或損毀模組穩壓晶片！`,
        "請立即斷開此連線；GND 僅可連至同一接地域的其他 GND 端子。",
        tgt
      );
    }
  }

  // Rule 7: Voltage tolerance & 3.3V anti-backfeed check
  const vA = Number(dA.voltage || 0), mA = Number(dA.max_voltage || 0);
  const vB = Number(dB.voltage || 0), mB = Number(dB.max_voltage || 0);
  const aToB = (dA.direction === "source" || dA.direction === "bidir" || dA.direction === "passive") &&
               (dB.direction === "sink" || dB.direction === "bidir" || dB.direction === "passive");
  const bToA = (dB.direction === "source" || dB.direction === "bidir" || dB.direction === "passive") &&
               (dA.direction === "sink" || dA.direction === "bidir" || dA.direction === "passive");
  if ((dA.direction === "source" && dB.direction === "source" && Math.abs(vA - vB) > 0.1) ||
      (aToB && vA > mB + 1e-6) || (bToA && vB > mA + 1e-6)) {
    const srcRef = (aToB && vA > mB) ? `${pinRefA} (${vA.toFixed(1)}V)` : `${pinRefB} (${vB.toFixed(1)}V)`;
    const dstRef = (aToB && vA > mB) ? `${pinRefB} (耐壓上限 ${mB.toFixed(1)}V)` : `${pinRefA} (耐壓上限 ${mA.toFixed(1)}V)`;
    const tgt = (aToB && vA > mB) ? cB : cA;
    return mk(
      false, "fault", "smoke", "VOLTAGE",
      "🔥 過壓燒毀：高壓誤灌 3.3V 邏輯腳位（冒煙警告）！",
      `${srcRef} → ${dstRef} 超過元件絕對耐壓！ESP32-S3 GPIO、ADS1115、DS3231、DS18B20、A02YYUW 與 TTL TO RS485 (C) 均不耐受 5V 灌入，會即時過熱擊穿 IO 保護環！`,
      "正確接法：上述 3.3V 模組一律只能接由 ESP32-S3 板載 3V3 腳供電的 wago_3v3.BUS；pH 類比訊號必須先經 2:1 分壓器。",
      tgt
    );
  }

  // Rule 8: I2C SDA/SCL swap
  if (has("esp32_s3.GPIO8", "ads1115.SCL") || has("esp32_s3.GPIO9", "ads1115.SDA") ||
      has("esp32_s3.GPIO8", "ds3231.SCL") || has("esp32_s3.GPIO9", "ds3231.SDA")) {
    return mk(
      false, "warn", "none", "I2C_SWAP",
      "⚠️ 通訊錯接：I²C SDA 與 SCL 反接",
      `${pinRefA} ↔ ${pinRefB} 把資料線與時脈線對調了，雖不會燒板，但 I²C 掃描會找不到 0x48 / 0x68 裝置。`,
      "正確接法：嚴格對應 GPIO8 = SDA ↔ SDA、GPIO9 = SCL ↔ SCL。",
      "esp32_s3"
    );
  }

  return mk(
    true, "ok", "none", "PASS",
    "✅ 安全規則通過：此測試接線合法",
    `${pinRefA}（${vA.toFixed(1)}V, ${dA.gnd_domain}）↔ ${pinRefB}（${vB.toFixed(1)}V, ${dB.gnd_domain}）符合耐壓、共地與隔離規則。`,
    "提示：可繼續點選「防呆驗錯模擬」測試 5V 誤灌、指示燈串聯或補水泵接 NC 的 3D 故障動畫。",
    cB
  );
}

// Helper: load offline Base64 WebP texture into Three.js safely (shared decoded Image cache, zero CORS!)
const _PART_IMG_CACHE = {};
let _prewarmScheduled = false;

function getOrDecodePartImage(texKey, onReady) {
  const dict = window.PEARL_PART_TEXTURES || {};
  const uri = dict[texKey];
  if (!uri) return null;
  let img = _PART_IMG_CACHE[texKey];
  if (!img) {
    img = new Image();
    img.__readyCbs = [];
    img.onload = () => {
      const cbs = img.__readyCbs || [];
      img.__readyCbs = [];
      cbs.forEach(fn => { try { fn(); } catch (_) {} });
    };
    img.src = uri;
    _PART_IMG_CACHE[texKey] = img;
  }
  if (img.complete && img.naturalWidth > 0) {
    if (onReady) onReady();
  } else if (onReady) {
    img.__readyCbs.push(onReady);
  }
  return img;
}

function loadOfflineTexture(texKey, maxAniso) {
  const dict = window.PEARL_PART_TEXTURES || {};
  if (!dict[texKey]) return null;
  const img = getOrDecodePartImage(texKey);
  if (!img) return null;
  const tex = new THREE.Texture(img);
  if (img.complete && img.naturalWidth > 0) {
    tex.needsUpdate = true;
  } else {
    img.__readyCbs = img.__readyCbs || [];
    img.__readyCbs.push(() => { tex.needsUpdate = true; });
  }
  if (THREE.sRGBEncoding) tex.encoding = THREE.sRGBEncoding;
  tex.anisotropy = Math.min(8, maxAniso || 4);
  return tex;
}

function prewarmPartImages() {
  const dict = window.PEARL_PART_TEXTURES || {};
  Object.keys(dict).forEach(k => getOrDecodePartImage(k));
}

// Export shared real textures, pin offsets & builders at TOP LEVEL so Tab 5 works instantaneously even before Tab 2 is opened!
window.__PEARL_3D_SHARED__ = {
  TEX_KEY_MAP,
  PIN_UV_MAP,
  PIN_3D_OFFSETS,
  WAGO_SLOT_U,
  LAYOUT_3D,
  TAB2_EXTERNAL_SENSOR_IDS,
  isTab2External,
  loadOfflineTexture,
  prewarmPartImages,
  getPinOffset(pinRef) { return PIN_3D_OFFSETS[pinRef] || [0, 0, 0.3]; },
};
if (!_prewarmScheduled && typeof window !== "undefined") {
  _prewarmScheduled = true;
  const sched = window.requestIdleCallback || (fn => setTimeout(fn, 120));
  sched(prewarmPartImages);
}

// Hybrid 3D component builder: real-proportion 3D BoxGeometry + matched side colors + studio texture front face
function buildComponent3D(cid, c, spec, pickables, maxAniso) {
  const g = new THREE.Group();
  g.position.set(spec.x, spec.y, spec.z);
  const ud = { kind: "comp", id: cid };
  const trackMats = [];

  const texKey = TEX_KEY_MAP[cid];
  const tex = texKey ? loadOfflineTexture(texKey, maxAniso) : null;

  if (tex) {
    const slabOverrides = {
      ph_4502c:    { w: spec.w * 0.62, h: spec.h * 0.88, ox: spec.w * 0.08, oy: 0 },
      tds_sen0244: { w: spec.w * 0.72, h: spec.h * 0.88, ox: -spec.w * 0.04, oy: 0 },
      ds3231:      { w: spec.w * 0.78, h: spec.h * 0.88, ox: spec.w * 0.08, oy: 0 },
      rs485_mod:   { w: spec.w * 0.80, h: spec.h * 0.88, ox: spec.w * 0.07, oy: 0 },
      diode_d1:    { w: spec.w * 0.46, h: spec.h * 0.52, ox: 0, oy: 0 },
      diode_d2:    { w: spec.w * 0.46, h: spec.h * 0.52, ox: 0, oy: 0 },
      ds18b20:     { w: spec.w * 0.18, h: spec.h * 0.48, ox: -spec.w * 0.30, oy: 0 },
      orp_sensor:  { w: spec.w * 0.16, h: spec.h * 0.32, ox: 0, oy: 0 },
      a02yyuw:     { w: 2.82, h: 1.08, ox: 0.88, oy: 0.94 },
      wago_gnd_logic: { w: spec.w * 0.88, h: spec.h * 0.84, ox: 0, oy: 0 },
      pump1_topup: { w: spec.w * 0.68, h: spec.h * 0.55, ox: 0.1, oy: -0.1 },
      pump2_circ:  { w: spec.w * 0.68, h: spec.h * 0.55, ox: 0.1, oy: -0.1 },
      led_bar_1:   { w: spec.w * 0.92, h: spec.h * 0.76, ox: -spec.w * 0.03, oy: 0 },
      led_bar_2:   { w: spec.w * 0.92, h: spec.h * 0.76, ox: -spec.w * 0.03, oy: 0 },
      sw_light_1:   { w: spec.w * 0.88, h: spec.h * 0.72, ox: 0, oy: spec.h * 0.06 },
      sw_light_2:   { w: spec.w * 0.88, h: spec.h * 0.72, ox: 0, oy: spec.h * 0.06 },
      soft_start_1: { w: spec.w * 0.84, h: spec.h * 0.74, ox: 0, oy: spec.h * 0.08 },
      soft_start_2: { w: spec.w * 0.84, h: spec.h * 0.74, ox: 0, oy: spec.h * 0.08 },
    };
    const sl = slabOverrides[cid] || { w: spec.w * 0.94, h: spec.h * 0.92, ox: 0, oy: 0 };
    const sideTone = new THREE.Color(spec.color);
    const backTone = sideTone.clone().multiplyScalar(0.78);
    const sideMat = new THREE.MeshStandardMaterial({
      color: sideTone,
      roughness: cid.startsWith("wago_") ? 0.25 : 0.46,
      metalness: 0.14,
      transparent: cid.startsWith("wago_"),
      opacity: cid.startsWith("wago_") ? 0.44 : 1.0,
    });
    const backMat = new THREE.MeshStandardMaterial({
      color: backTone,
      roughness: 0.55,
      metalness: 0.10,
      transparent: cid.startsWith("wago_"),
      opacity: cid.startsWith("wago_") ? 0.44 : 1.0,
    });
    // 6-face BoxGeometry matching solid PCB/plastic side colors around the extruded depth
    const body = new THREE.Mesh(
      new THREE.BoxGeometry(sl.w, sl.h, spec.d * 0.88),
      [sideMat, sideMat, sideMat, sideMat, backMat, backMat]
    );
    body.position.set(sl.ox, sl.oy, 0);
    body.castShadow = true;
    body.receiveShadow = true;
    body.userData = ud;
    g.add(body);
    pickables.push(body);
    trackMats.push(sideMat, backMat);

    // Front photorealistic RGBA studio product texture preserving exact silkscreen
    const faceMat = new THREE.MeshStandardMaterial({
      map: tex,
      transparent: true,
      alphaTest: 0.08,
      roughness: 0.34,
      metalness: 0.08,
    });
    const face = new THREE.Mesh(new THREE.PlaneGeometry(spec.w * 1.04, spec.h * 1.04), faceMat);
    face.position.set(0, 0, spec.d * 0.46 + 0.04);
    face.userData = ud;
    g.add(face);
    pickables.push(face);
    trackMats.push(faceMat);

    // Subtle colored top badge bar only on GST36/GST25/pump power bricks so 24V vs 12V are distinguishable
    if (cid === "psu_24v_light" || cid === "psu_12v_main" || cid === "psu_pump1" || cid === "psu_pump2") {
      const stripMat = new THREE.MeshStandardMaterial({ color: spec.accent, roughness: 0.35 });
      const strip = new THREE.Mesh(new THREE.BoxGeometry(spec.w * 0.98, 0.24, spec.d * 0.92), stripMat);
      strip.position.set(0, spec.h * 0.44, 0.02);
      g.add(strip);
      trackMats.push(stripMat);
    }
    // Raised translucent dome lens on E-stop red mushroom cap
    if (cid === "estop_la38") {
      const capMat = new THREE.MeshStandardMaterial({ color: 0xdc2626, roughness: 0.26, metalness: 0.1, transparent: true, opacity: 0.25 });
      const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 0.72, 0.6, 20), capMat);
      cap.rotation.x = Math.PI / 2;
      cap.position.set(0, 0, spec.d * 0.62);
      cap.userData = ud;
      g.add(cap);
      pickables.push(cap);
    }
    // Subtle flush lens overlay centered on the REAL red/green pilot dome (zero stray floating sphere!)
    if (cid === "led_ind_24v" || cid === "led_ind_12v") {
      const glow = cid === "led_ind_24v" ? 0xef4444 : 0x22c55e;
      const lensMat = new THREE.MeshBasicMaterial({ color: glow, transparent: true, opacity: 0.14, depthWrite: false });
      const lens = new THREE.Mesh(new THREE.CircleGeometry(0.46, 20), lensMat);
      lens.position.set(0, 0.08, spec.d * 0.46 + 0.07);
      lens.userData = ud;
      g.add(lens);
      trackMats.push(lensMat);
    }
  } else {
    const bodyMat = new THREE.MeshStandardMaterial({ color: spec.color, roughness: 0.42, metalness: 0.2 });
    const body = new THREE.Mesh(new THREE.BoxGeometry(spec.w, spec.h, spec.d), bodyMat);
    body.castShadow = true;
    body.userData = ud;
    g.add(body);
    pickables.push(body);
    trackMats.push(bodyMat);
  }

  return { group: g, mats: trackMats, hasRealTex: !!tex };
}

// Ruler-straight 90° orthogonal curve builder (LineCurve3 + tiny corner fillet, zero wavy S-curves!)
function buildStraightOrthoCurve(ptsRaw, cornerR = 0.20) {
  const raw = ptsRaw.map(p => new THREE.Vector3(p[0], p[1], p[2]));
  const dedup = [];
  for (const v of raw) {
    if (!dedup.length || v.distanceTo(dedup[dedup.length - 1]) > 0.01) dedup.push(v);
  }
  const vecs = [];
  for (let i = 0; i < dedup.length; i++) {
    if (i > 0 && i < dedup.length - 1) {
      const a = dedup[i - 1], b = dedup[i], c = dedup[i + 1];
      const d1 = b.clone().sub(a).normalize();
      const d2 = c.clone().sub(b).normalize();
      if (d1.dot(d2) > 0.9999) continue;
    }
    vecs.push(dedup[i]);
  }
  const path = new THREE.CurvePath();
  if (vecs.length < 2) return path;
  let cursor = vecs[0].clone();
  for (let i = 1; i < vecs.length - 1; i++) {
    const prev = vecs[i - 1];
    const curr = vecs[i];
    const next = vecs[i + 1];
    const vIn = curr.clone().sub(prev);
    const vOut = next.clone().sub(curr);
    const dPrev = vIn.length();
    const dNext = vOut.length();
    const r = Math.min(cornerR, dPrev * 0.35, dNext * 0.35);
    if (r >= 0.03) {
      const pIn = curr.clone().sub(vIn.normalize().multiplyScalar(r));
      const pOut = curr.clone().add(vOut.normalize().multiplyScalar(r));
      if (pIn.distanceTo(cursor) > 1e-4) path.add(new THREE.LineCurve3(cursor, pIn));
      path.add(new THREE.QuadraticBezierCurve3(pIn, curr.clone(), pOut));
      cursor = pOut;
    } else {
      if (curr.distanceTo(cursor) > 1e-4) path.add(new THREE.LineCurve3(cursor, curr.clone()));
      cursor = curr.clone();
    }
  }
  const last = vecs[vecs.length - 1];
  if (last.distanceTo(cursor) > 1e-4) path.add(new THREE.LineCurve3(cursor, last));
  return path;
}

// Real 35mm slotted yellow-zinc C45 steel DIN rail + black end caps (B20)
function buildDinRail3D(railLen, maxAniso) {
  const g = new THREE.Group();
  const railTex = loadOfflineTexture("din_rail_c45", maxAniso);
  const zincMat = new THREE.MeshStandardMaterial({ color: 0xcab058, roughness: 0.32, metalness: 0.72 });
  const faceMat = railTex
    ? new THREE.MeshStandardMaterial({ map: railTex, roughness: 0.30, metalness: 0.65 })
    : zincMat;
  // Recessed slotted web
  const web = new THREE.Mesh(new THREE.BoxGeometry(railLen, 2.25, 0.14), [zincMat, zincMat, zincMat, zincMat, faceMat, zincMat]);
  web.receiveShadow = true;
  g.add(web);
  // Top & bottom folded C-channel lip flanges
  const lipGeo = new THREE.BoxGeometry(railLen, 0.24, 0.34);
  const topLip = new THREE.Mesh(lipGeo, zincMat);
  topLip.position.set(0, 1.05, 0.14);
  const botLip = new THREE.Mesh(lipGeo, zincMat);
  botLip.position.set(0, -1.05, 0.14);
  g.add(topLip, botLip);
  // Black protective end caps (B20)
  const capMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.65 });
  const capGeo = new THREE.BoxGeometry(0.32, 2.45, 0.42);
  const lCap = new THREE.Mesh(capGeo, capMat); lCap.position.set(-railLen / 2 - 0.10, 0, 0.10);
  const rCap = new THREE.Mesh(capGeo, capMat); rCap.position.set( railLen / 2 + 0.10, 0, 0.10);
  g.add(lCap, rCap);
  return g;
}

// Exact parallel-transport (Bishop frame) tube builder so EVERY 90° elbow stays razor-sharp (zero diagonal chord cuts!)
function buildSharpOrthoTubeGeometry(curvePath, rad, radialSegs = 6) {
  const pts = [];
  const pushPt = (v) => {
    if (!pts.length || v.distanceTo(pts[pts.length - 1]) > 1e-4) pts.push(v.clone());
  };
  const curves = (curvePath && curvePath.curves) ? curvePath.curves : [];
  if (curves.length === 0) {
    return new THREE.BufferGeometry();
  }
  for (const c of curves) {
    if (c.isLineCurve3) {
      pushPt(c.v1);
      if (c.v1.distanceTo(c.v2) > 2.5) {
        pushPt(c.v1.clone().lerp(c.v2, 0.5));
      }
      pushPt(c.v2);
    } else if (typeof c.getPoints === "function") {
      const sub = c.getPoints(5);
      for (const sp of sub) pushPt(sp);
    }
  }
  if (pts.length < 2) {
    return new THREE.BufferGeometry();
  }
  const n = pts.length;
  const tangents = [];
  for (let i = 0; i < n; i++) {
    const t = new THREE.Vector3();
    if (i === 0) t.subVectors(pts[1], pts[0]);
    else if (i === n - 1) t.subVectors(pts[n - 1], pts[n - 2]);
    else {
      const d0 = pts[i].clone().sub(pts[i - 1]).normalize();
      const d1 = pts[i + 1].clone().sub(pts[i]).normalize();
      t.addVectors(d0, d1);
      if (t.lengthSq() < 1e-6) t.copy(d0);
    }
    if (t.lengthSq() < 1e-8) t.set(1, 0, 0);
    tangents.push(t.normalize());
  }
  // Initial Bishop frame perpendicular to tangents[0]
  const upRef = Math.abs(tangents[0].z) < 0.9 ? new THREE.Vector3(0, 0, 1) : new THREE.Vector3(0, 1, 0);
  let N = new THREE.Vector3().crossVectors(tangents[0], upRef).normalize();
  let B = new THREE.Vector3().crossVectors(tangents[0], N).normalize();

  const positions = [];
  const normals = [];
  const uvs = [];
  const indices = [];
  const ringCount = radialSegs + 1;

  for (let i = 0; i < n; i++) {
    if (i > 0) {
      const axis = new THREE.Vector3().crossVectors(tangents[i - 1], tangents[i]);
      const axisLen = axis.length();
      if (axisLen > 1e-5) {
        const dot = Math.max(-1, Math.min(1, tangents[i - 1].dot(tangents[i])));
        const angle = Math.acos(dot);
        axis.divideScalar(axisLen);
        N.applyAxisAngle(axis, angle).normalize();
        B.crossVectors(tangents[i], N).normalize();
      }
    }
    const p = pts[i];
    const uCoord = i / (n - 1);
    for (let j = 0; j <= radialSegs; j++) {
      const theta = (j / radialSegs) * Math.PI * 2;
      const cos = Math.cos(theta), sin = Math.sin(theta);
      const nx = cos * N.x + sin * B.x;
      const ny = cos * N.y + sin * B.y;
      const nz = cos * N.z + sin * B.z;
      positions.push(p.x + rad * nx, p.y + rad * ny, p.z + rad * nz);
      normals.push(nx, ny, nz);
      uvs.push(uCoord, j / radialSegs);
    }
  }
  for (let i = 0; i < n - 1; i++) {
    const baseA = i * ringCount;
    const baseB = (i + 1) * ringCount;
    for (let j = 0; j < radialSegs; j++) {
      const a = baseA + j;
      const b = baseB + j;
      const c = baseB + j + 1;
      const d = baseA + j + 1;
      indices.push(a, b, d, b, c, d);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("normal", new THREE.Float32BufferAttribute(normals, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  return geo;
}

// Attach unified component builder, straight curve builder, sharp tube builder, DIN rail & wire router to shared API so Tab 5 renders 1:1!
if (window.__PEARL_3D_SHARED__) {
  window.__PEARL_3D_SHARED__.buildComponent3D = buildComponent3D;
  window.__PEARL_3D_SHARED__.buildDinRail3D = buildDinRail3D;
  window.__PEARL_3D_SHARED__.computeWire3DPoints = computeWire3DPoints;
  window.__PEARL_3D_SHARED__.getWireEndpoint3D = getWireEndpoint3D;
  window.__PEARL_3D_SHARED__.buildStraightOrthoCurve = buildStraightOrthoCurve;
  window.__PEARL_3D_SHARED__.buildSharpOrthoTubeGeometry = buildSharpOrthoTubeGeometry;
}

function init3DViewer() {
  const container = document.getElementById("stage3d");
  const overlaySvg = document.getElementById("overlay3d");
  const callout = document.getElementById("callout3d");
  const pinHoverTip = document.getElementById("pinHoverTip");
  const faultBanner = document.getElementById("faultBanner3d");
  if (typeof THREE === "undefined") {
    const fb = document.createElement("div");
    fb.className = "fallback-3d";
    fb.textContent = "未能載入本地 Three.js（請確認 docs/vendor/three.min.js 存在）。";
    container.appendChild(fb);
    return;
  }

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  } catch (err) {
    const fb = document.createElement("div");
    fb.className = "fallback-3d";
    fb.textContent = "此瀏覽器環境不支援 WebGL 3D 繪圖：" + err.message;
    container.appendChild(fb);
    return;
  }

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(container.clientWidth || 800, container.clientHeight || 640);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  if (THREE.ACESFilmicToneMapping) {
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;
  }
  if (THREE.sRGBEncoding) renderer.outputEncoding = THREE.sRGBEncoding;
  container.appendChild(renderer.domElement);

  const maxAniso = renderer.capabilities?.getMaxAnisotropy?.() || 4;
  const scene = new THREE.Scene();
  const BG_NORMAL = 0xeef2f6;
  const BG_BLACKOUT = 0x1e293b;
  scene.background = new THREE.Color(BG_NORMAL);

  const camera = new THREE.PerspectiveCamera(38, (container.clientWidth || 800) / (container.clientHeight || 640), 0.1, 400);
  const orbit = { theta: 0.01, phi: 1.54, radius: 124, target: new THREE.Vector3(-10.5, 2.2, 1.2) };

  function updateCam() {
    const sp = Math.sin(orbit.phi);
    camera.position.set(
      orbit.target.x + orbit.radius * sp * Math.sin(orbit.theta),
      orbit.target.y + orbit.radius * Math.cos(orbit.phi),
      orbit.target.z + orbit.radius * sp * Math.cos(orbit.theta)
    );
    camera.lookAt(orbit.target);
  }
  updateCam();

  // Studio 3-point lighting with real soft shadows
  const hemiLight = new THREE.HemisphereLight(0xffffff, 0xcbd5e1, 0.72);
  scene.add(hemiLight);
  const keyLight = new THREE.DirectionalLight(0xffffff, 0.92);
  keyLight.position.set(18, 28, 42);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  keyLight.shadow.camera.near = 5;
  keyLight.shadow.camera.far = 110;
  keyLight.shadow.camera.left = -36;
  keyLight.shadow.camera.right = 36;
  keyLight.shadow.camera.top = 26;
  keyLight.shadow.camera.bottom = -26;
  keyLight.shadow.bias = -0.0008;
  scene.add(keyLight);
  const rimLight = new THREE.DirectionalLight(0xe0f2fe, 0.35);
  rimLight.position.set(-28, -8, 26);
  scene.add(rimLight);

  // Clean NO-BOX Zone Layout (zero enclosure walls, zero lid, zero cable glands blocking wire paths!)
  const boxGroup = new THREE.Group();
  scene.add(boxGroup);
  const zonePlateGroup = new THREE.Group();
  scene.add(zonePlateGroup);
  const externalGroup = new THREE.Group();
  scene.add(externalGroup);

  // 5 widely separated color-coded zone plates — crisp corner-aligned titles, ZERO overlap with wires or each other!
  function makeZoneBannerTex(title, bgHex, fgHex) {
    const lines = String(title).split("\n");
    const cv = document.createElement("canvas");
    cv.width = lines.length > 1 ? 340 : (String(title).length > 13 ? 640 : 512);
    cv.height = lines.length > 1 ? 96 : 68;
    const ctx = cv.getContext("2d");
    ctx.fillStyle = bgHex;
    ctx.beginPath();
    const r = 12;
    ctx.roundRect ? ctx.roundRect(4, 4, cv.width - 8, cv.height - 8, r) : ctx.rect(4, 4, cv.width - 8, cv.height - 8);
    ctx.fill();
    ctx.fillStyle = fgHex;
    ctx.font = `700 ${lines.length > 1 ? 26 : 28}px 'Microsoft JhengHei', 'PingFang TC', sans-serif`;
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    if (lines.length === 1) {
      ctx.fillText(lines[0], cv.width / 2, cv.height / 2);
    } else {
      ctx.fillText(lines[0], cv.width / 2, cv.height * 0.33);
      ctx.fillText(lines[1], cv.width / 2, cv.height * 0.69);
    }
    const tx = new THREE.CanvasTexture(cv);
    if (THREE.sRGBEncoding) tx.encoding = THREE.sRGBEncoding;
    return tx;
  }

  function addZonePlate(x, y, w, h, colorHex, title, badgeBg, badgeFg, bannerPos) {
    const plate = new THREE.Mesh(
      new THREE.BoxGeometry(w, h, 0.16),
      new THREE.MeshStandardMaterial({ color: colorHex, transparent: true, opacity: 0.62, roughness: 0.94 })
    );
    plate.position.set(x, y, -0.26);
    plate.receiveShadow = true;
    zonePlateGroup.add(plate);

    // Distinct colored border rim
    const rim = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(w + 0.08, h + 0.08, 0.18)),
      new THREE.LineBasicMaterial({ color: new THREE.Color(badgeBg), transparent: true, opacity: 0.45 })
    );
    rim.position.set(x, y, -0.26);
    zonePlateGroup.add(rim);

    const isTwoLine = String(title).includes("\n");
    const isLong = !isTwoLine && String(title).length > 13;
    const bw = isTwoLine ? (bannerPos === "blank-slate" ? 6.4 : 5.6) : (isLong ? 16.5 : 13.5);
    const bh = isTwoLine ? bw * (96 / 340) : (isLong ? bw * (68 / 640) : bw * (68 / 512));
    const banner = new THREE.Mesh(
      new THREE.PlaneGeometry(bw, bh),
      new THREE.MeshBasicMaterial({ map: makeZoneBannerTex(title, badgeBg, badgeFg), transparent: true })
    );
    let bx = bannerPos === "bottom-right"
      ? (x + w / 2 - bw / 2 - 0.4)
      : (x - w / 2 + bw / 2 + 0.4);
    let by = (bannerPos === "bottom" || bannerPos === "bottom-right")
      ? (y - h / 2 - bh / 2 - 0.65)
      : (y + h / 2 + bh / 2 + 1.85);
    if (bannerPos === "blank-rs485") {
      // Dedicated open golden corner strictly below rs485_mod (x ∈ [8.9..14.6], y ∈ [3.6..6.2])
      bx = 11.75;
      by = 4.95;
    } else if (bannerPos === "blank-slate") {
      // Open unobstructed island inside Box B upper-left of WAGO row (ZERO wire/CMK420 overlap!)
      bx = -10.3;
      by = 0.55;
    } else if (bannerPos === "top-center") {
      bx = x;
      by = y + h / 2 + bh / 2 + 1.85;
    }
    banner.position.set(bx, by, -0.05);
    zonePlateGroup.add(banner);
  }

  // 5 non-overlapping Plan 1 color-coded zone plates
  addZonePlate(3.8,   24.3, 32.2,  9.2, 0xe0f2fe, "上方魚缸水質 Sensor 區（統一防濺小盒 · 分2束進箱）", "#0369a1", "#f0f9ff", "top-center");
  addZonePlate(-34.8, 13.8, 17.8, 22.2, 0xffe4e6, "外部水泵與超聲波區（左側實景）", "#be123c", "#fff1f2", "top");
  addZonePlate(-35.0,-10.3, 17.4, 22.0, 0xf3e8ff, "燈帶與主電源區", "#6d28d9", "#f5f3ff", "bottom");
  addZonePlate(0.0,    8.0, 29.8, 11.0, 0xfef3c7, "箱內上排\n核心邏輯與繼電器", "#b45309", "#fffbeb", "blank-rs485");
  addZonePlate(0.0,   -7.2, 29.8, 13.8, 0xe2e8f0, "箱內中下排\n221-415 與 DIN 電源", "#334155", "#f8fafc", "blank-slate");

  // Single unified IP65 Splashproof Mini-Box (B42) enclosing all 4 Top Sensors (splits into 2 EMI-separated bundles -> Hole 1 & Hole 2)
  const b42Outline = new THREE.LineSegments(
    new THREE.EdgesGeometry(new THREE.BoxGeometry(30.4, 8.6, 1.9)),
    new THREE.LineBasicMaterial({ color: 0x0284c7, transparent: true, opacity: 0.78 })
  );
  b42Outline.position.set(4.35, 24.3, 0.45);
  zonePlateGroup.add(b42Outline);
  const b42Tag = new THREE.Mesh(
    new THREE.PlaneGeometry(17.8, 1.12),
    new THREE.MeshBasicMaterial({ map: makeZoneBannerTex("B42 防濺小盒（4 探頭統一收納 · 出線分孔1/孔2 抗干擾）", "#0284c7", "#ffffff"), transparent: true })
  );
  b42Tag.position.set(4.35, 29.3, 0.9);
  zonePlateGroup.add(b42Tag);

  // Bottom U-drip loop notice label below nested external cable loops (y ∈ [-22.0, -16.0])
  const dripNotice = new THREE.Mesh(
    new THREE.PlaneGeometry(18.0, 2.1),
    new THREE.MeshBasicMaterial({ map: makeZoneBannerTex("▼ 全部外線經箱底 U 型滴水彎進箱 ▼", "#0e7490", "#ecfeff"), transparent: true })
  );
  dripNotice.position.set(-1.5, -23.6, 0.2);
  zonePlateGroup.add(dripNotice);

  // Real 35mm slotted yellow-zinc C45 DIN rail aligned with Lower Row (y=-9.6)
  const dinRail = buildDinRail3D(26.8, maxAniso);
  dinRail.position.set(0.0, -9.6, -0.02);
  zonePlateGroup.add(dinRail);

  // Dummy invisible lid reference for backward-compatible debug flag
  const lid = { visible: false };

  // Fault animation layer (smoke particles / overflow droplets / test jumper wire)
  const faultGroup = new THREE.Group();
  scene.add(faultGroup);

  // Clean 3D enclosure view: standoffs / EMI zone overlay / tour guides moved to Tab 5 (由零開始施工導覽)

  // Build all 37 components
  const compMeshes = {};
  const pickables = [];
  let texturesLoaded = 0;
  for (const [cid, c] of Object.entries(DATA.components)) {
    const spec = LAYOUT_3D[cid];
    if (!spec) continue;
    const isExt = isTab2External(cid, DATA.components);
    const built = buildComponent3D(cid, c, spec, pickables, maxAniso);
    if (built.hasRealTex) texturesLoaded++;
    (isExt ? externalGroup : boxGroup).add(built.group);
    compMeshes[cid] = { group: built.group, mats: built.mats, spec, comp: c, isExt };
  }

  // Programmatically generate clickable/hoverable 3D Pin Anchors at every terminal
  const pinAnchorMeshes = [];
  const pinAnchorMap = {};
  const studGeo = new THREE.CylinderGeometry(0.145, 0.145, 0.24, 14);
  studGeo.rotateX(Math.PI / 2);
  const ringGeo = new THREE.TorusGeometry(0.20, 0.032, 8, 18);

  function addPinAnchor(parent, cid, pid, pdata, pos, slotIdx) {
    const pinRef = `${cid}.${pid}`;
    const baseColor = pdata.direction === "gnd" ? 0x475569
      : (Number(pdata.voltage || 0) >= 5.0 || pid === "PIN_3V3_OUT") ? 0xd97706
      : 0x94a3b8;
    const mat = new THREE.MeshStandardMaterial({
      color: baseColor,
      metalness: 0.72,
      roughness: 0.24,
      emissive: 0x000000,
      emissiveIntensity: 0,
    });
    const stud = new THREE.Mesh(studGeo, mat);
    stud.position.set(pos[0], pos[1], pos[2]);
    stud.userData = { kind: "pin", pinRef, cid, pid, slotIdx: slotIdx ?? -1, baseColor };
    const ringMat = new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.0 });
    const ring = new THREE.Mesh(ringGeo, ringMat);
    ring.position.set(0, 0, 0.09);
    stud.add(ring);
    parent.add(stud);
    pinAnchorMeshes.push(stud);
    pickables.push(stud);
    if (!pinAnchorMap[pinRef]) pinAnchorMap[pinRef] = [];
    pinAnchorMap[pinRef].push({ mesh: stud, mat, ringMat, baseColor });
  }

  for (const [cid, c] of Object.entries(DATA.components)) {
    const spec = LAYOUT_3D[cid];
    if (!spec) continue;
    const parent = isTab2External(cid, DATA.components) ? externalGroup : boxGroup;
    for (const [pid, pdata] of Object.entries(c.pins || {})) {
      if (cid.startsWith("wago_") && pid === "BUS") {
        const slots = getWagoSlotOffsets(cid, spec);
        slots.forEach((s, si) => {
          addPinAnchor(parent, cid, pid, pdata, [spec.x + s[0], spec.y + s[1], spec.z + s[2]], si);
        });
      } else {
        const pos = get3DPinPos(`${cid}.${pid}`);
        if (pos) addPinAnchor(parent, cid, pid, pdata, pos, -1);
      }
    }
  }

  // Build all 72 pin-to-pin 3D wires with clean WAGO port fanout & metallic crimp ferrules
  const wireMeshes = {};
  const ferruleMat = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, metalness: 0.9, roughness: 0.2 });
  const ferruleGeo = new THREE.CylinderGeometry(0.11, 0.11, 0.28, 8);
  ferruleGeo.rotateX(Math.PI / 2);

  let resolvedWireCount = 0;
  DATA.wires.forEach((w, idx) => {
    const ptsRaw = computeWire3DPoints(w, idx, DATA.components, DATA.wires);
    if (!ptsRaw) return;
    resolvedWireCount++;
    const fc = w.from.split(".")[0];
    const tc = w.to.split(".")[0];
    const isExt = isTab2External(fc, DATA.components) || isTab2External(tc, DATA.components);
    const parent = isExt ? externalGroup : boxGroup;

    const vecs = ptsRaw.map(p => new THREE.Vector3(p[0], p[1], p[2]));
    const curve = buildStraightOrthoCurve(ptsRaw, 0.18);
    const rad = w.layer === "power_12v" || w.layer === "light_24v" ? 0.095 : 0.064;
    const geo = buildSharpOrthoTubeGeometry(curve, rad, 6);
    const wCol = new THREE.Color(w.color_hex);
    if (wCol.convertSRGBToLinear) wCol.convertSRGBToLinear();
    const mat = new THREE.MeshStandardMaterial({
      color: wCol,
      roughness: 0.28,
      transparent: true,
      opacity: 0.94,
      emissive: 0x000000,
      emissiveIntensity: 0
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.userData = { kind: "wire", id: w.id, layer: w.layer, from: fc, to: tc };
    parent.add(mesh);
    pickables.push(mesh);

    const f0 = new THREE.Mesh(ferruleGeo, ferruleMat);
    f0.position.copy(vecs[0]);
    parent.add(f0);
    const f1 = new THREE.Mesh(ferruleGeo, ferruleMat);
    f1.position.copy(vecs[vecs.length - 1]);
    parent.add(f1);

    wireMeshes[w.id] = {
      mesh, mat, wire: w, curve, rad,
      p0: vecs[0].clone(),
      p1: vecs[vecs.length - 1].clone(),
      midPt: curve.getPoint(0.5),
      midTan: curve.getTangent(0.5),
    };
  });

  // High-contrast outer glow halo tube + 3D directional arrow shown when a single wire is clicked
  let activeWireHalo = null;
  const flowArrow = new THREE.Mesh(
    new THREE.ConeGeometry(0.40, 1.05, 14),
    new THREE.MeshStandardMaterial({ color: 0x0ea5e9, emissive: 0x38bdf8, emissiveIntensity: 1.05 })
  );
  flowArrow.visible = false;
  scene.add(flowArrow);

  let showOverviewArrows = false;
  let calloutAnchor = null;
  let selectedPin = null;
  let hoveredPin = null;
  let wiringTestMode = false;
  let wiringPinA = null;

  const faultState = {
    active: false,
    type: "none",
    targetComp: null,
    testWireMesh: null,
    particles: [],
    ripples: [],
    t: 0,
  };

  function showPinInspector(pinRef) {
    const [cid, pid] = pinRef.split(".");
    const c = DATA.components[cid];
    const p = c?.pins?.[pid];
    if (!c || !p) return;
    const rel = DATA.wires.filter(w => w.from === pinRef || w.to === pinRef);
    const chips = rel.map(w => `<span class="rel-wire" data-wid="${w.id}">${w.id} (${esc(w.color_zh)})</span>`).join("");
    document.getElementById("inspectorTag").textContent = pinRef;
    document.getElementById("inspector").innerHTML = `
      <div style="font-weight:700;font-size:14px">🔩 端子錨點：<code>${esc(pinRef)}</code></div>
      <dl class="kv">
        <dt>所屬零件</dt><dd>${esc(c.name)}</dd>
        <dt>工作電壓</dt><dd>${p.voltage}V（耐壓上限 ${p.max_voltage}V）</dd>
        <dt>腳位方向</dt><dd>${esc(p.direction)}</dd>
        <dt>接地域</dt><dd><code>${esc(p.gnd_domain)}</code></dd>
      </dl>
      <div class="note-box">${esc(c.notes)}</div>
      <div style="margin-top:7px;font-size:11.5px;font-weight:700">連結此端子的電線（${rel.length} 條）：</div>
      <div>${chips || "<span style='color:#64748b;font-size:11px'>（空置／預留端子）</span>"}</div>
    `;
    document.querySelectorAll("#inspector .rel-wire").forEach(ch => {
      ch.addEventListener("click", () => {
        const w = DATA.wires.find(x => x.id === ch.dataset.wid);
        if (w) { selectedPin = null; selectedComp = null; selectedWire = w.id; applyFilters(); showWireInspector(w); }
      });
    });
  }

  function clearFaultSimulation() {
    while (faultGroup.children.length > 0) {
      const ch = faultGroup.children[0];
      faultGroup.remove(ch);
      if (ch.geometry) ch.geometry.dispose();
      if (ch.material) {
        if (Array.isArray(ch.material)) ch.material.forEach(m => m.dispose());
        else ch.material.dispose();
      }
    }
    faultState.active = false;
    faultState.type = "none";
    faultState.targetComp = null;
    faultState.testWireMesh = null;
    faultState.particles = [];
    faultState.ripples = [];
    faultState.t = 0;
    wiringPinA = null;
    keyLight.intensity = 0.92;
    hemiLight.intensity = 0.72;
    scene.background = new THREE.Color(BG_NORMAL);
    faultBanner.style.display = "none";
    container.querySelectorAll(".fault-btn").forEach(b => b.classList.remove("active"));
    if (window.__PEARL_3D_DEBUG__) window.__PEARL_3D_DEBUG__.activeFaultType = "none";
    syncSelection();
  }

  function renderFaultBanner(res, pinA, pinB) {
    faultBanner.className = "fault-banner-3d " + (res.severity || "fault");
    faultBanner.innerHTML = `
      <div class="fault-banner-head">
        <strong>${esc(res.title)}</strong>
        <span class="fault-code-pill">${esc(res.code)} ｜ ${esc(pinA)} ↔ ${esc(pinB)}</span>
      </div>
      <div>${esc(res.detail)}</div>
      <div class="fb-fix">✅ ${esc(res.fix)}</div>
      <div class="fb-actions"><button type="button" id="btnBannerReset">恢復正常狀態</button></div>
    `;
    faultBanner.style.display = "block";
    document.getElementById("btnBannerReset")?.addEventListener("click", clearFaultSimulation);
  }

  function spawnTestJumper(pinA, pinB, hexColor) {
    const p0 = get3DPinPos(pinA);
    const p1 = get3DPinPos(pinB);
    if (!p0 || !p1) return;
    const midX = (p0[0] + p1[0]) * 0.5;
    const midY = (p0[1] + p1[1]) * 0.5 + 1.8;
    const topZ = Math.max(p0[2], p1[2]) + 4.2;
    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(p0[0], p0[1], p0[2]),
      new THREE.Vector3(p0[0], p0[1], topZ * 0.72),
      new THREE.Vector3(midX, midY, topZ),
      new THREE.Vector3(p1[0], p1[1], topZ * 0.72),
      new THREE.Vector3(p1[0], p1[1], p1[2]),
    ]);
    const mat = new THREE.MeshStandardMaterial({
      color: hexColor,
      emissive: hexColor,
      emissiveIntensity: 0.75,
      roughness: 0.25,
    });
    const mesh = new THREE.Mesh(new THREE.TubeGeometry(curve, 32, 0.14, 8, false), mat);
    faultGroup.add(mesh);
    faultState.testWireMesh = mesh;
  }

  function runTestWirePair(pinA, pinB) {
    clearFaultSimulation();
    const res = validateTestConnectionJS(pinA, pinB, DATA);
    renderFaultBanner(res, pinA, pinB);
    const wireColor = res.ok ? 0x10b981 : (res.severity === "warn" ? 0xf59e0b : 0xef4444);
    spawnTestJumper(pinA, pinB, wireColor);

    faultState.active = res.faultType !== "none";
    faultState.type = res.faultType;
    faultState.targetComp = res.targetComp;

    if (res.faultType === "smoke") {
      const target = compMeshes[res.targetComp] || compMeshes.esp32_s3;
      const origin = new THREE.Vector3(target.spec.x, target.spec.y + target.spec.h * 0.15, target.spec.z + target.spec.d * 0.65);
      const smokeGeo = new THREE.SphereGeometry(0.42, 10, 8);
      for (let i = 0; i < 32; i++) {
        const sm = new THREE.MeshStandardMaterial({ color: 0x334155, transparent: true, opacity: 0.0, roughness: 1.0 });
        const sp = new THREE.Mesh(smokeGeo, sm);
        sp.position.copy(origin);
        faultGroup.add(sp);
        faultState.particles.push({
          mesh: sp, mat: sm, origin,
          phase: Math.random(),
          vx: (Math.random() - 0.5) * 1.4,
          vy: 2.2 + Math.random() * 2.4,
          vz: 0.5 + Math.random() * 1.1,
          wobble: Math.random() * Math.PI * 2,
        });
      }
      const sparkGeo = new THREE.SphereGeometry(0.14, 6, 6);
      for (let i = 0; i < 6; i++) {
        const spm = new THREE.MeshBasicMaterial({ color: 0xffa500 });
        const sk = new THREE.Mesh(sparkGeo, spm);
        sk.position.copy(origin);
        faultGroup.add(sk);
        faultState.particles.push({
          mesh: sk, mat: spm, origin, isSpark: true,
          phase: Math.random(),
          vx: (Math.random() - 0.5) * 3.8,
          vy: 1.2 + Math.random() * 3.0,
          vz: 1.0 + Math.random() * 1.5,
          wobble: Math.random() * Math.PI * 2,
        });
      }
    } else if (res.faultType === "blackout") {
      keyLight.intensity = 0.24;
      hemiLight.intensity = 0.26;
      scene.background = new THREE.Color(BG_BLACKOUT);
    } else if (res.faultType === "overflow") {
      const target = compMeshes[res.targetComp] || compMeshes.pump1_topup;
      const origin = new THREE.Vector3(target.spec.x, target.spec.y + target.spec.h * 0.45, target.spec.z + target.spec.d * 0.55);
      const dropGeo = new THREE.SphereGeometry(0.24, 10, 8);
      for (let i = 0; i < 42; i++) {
        const dm = new THREE.MeshStandardMaterial({ color: i % 2 ? 0x0ea5e9 : 0x38bdf8, emissive: 0x0284c7, emissiveIntensity: 0.45, transparent: true, opacity: 0.85, roughness: 0.15 });
        const dp = new THREE.Mesh(dropGeo, dm);
        dp.position.copy(origin);
        faultGroup.add(dp);
        faultState.particles.push({
          mesh: dp, mat: dm, origin, isWater: true,
          phase: Math.random(),
          vx: (Math.random() - 0.5) * 4.5,
          vy: 2.0 + Math.random() * 3.8,
          vz: 1.0 + Math.random() * 2.2,
          wobble: 0,
        });
      }
      const ripGeo = new THREE.RingGeometry(0.4, 0.72, 24);
      for (let i = 0; i < 3; i++) {
        const rm = new THREE.MeshBasicMaterial({ color: 0x38bdf8, side: THREE.DoubleSide, transparent: true, opacity: 0.55 });
        const rp = new THREE.Mesh(ripGeo, rm);
        rp.position.set(origin.x, origin.y - 4.2, origin.z + 0.4);
        faultGroup.add(rp);
        faultState.ripples.push({ mesh: rp, mat: rm, phase: i / 3 });
      }
    }

    if (window.__PEARL_3D_DEBUG__) window.__PEARL_3D_DEBUG__.activeFaultType = res.faultType;
    syncSelection();
    return res;
  }

  function triggerFaultPreset(name) {
    const map = {
      overvolt: ["wago_5v.BUS", "esp32_s3.GPIO8"],
      series:   ["led_ind_12v.NEG", "ddr_15g_5.VIN_POS"],
      overflow: ["relay_2ch.NC1", "pump1_topup.POS"],
    };
    const pair = map[name];
    if (!pair) return null;
    selectedPin = null;
    selectedComp = null;
    selectedWire = null;
    const res = runTestWirePair(pair[0], pair[1]);
    container.querySelectorAll(".fault-btn").forEach(b => b.classList.toggle("active", b.dataset.fault === name));
    if (name === "overflow") {
      orbit.theta = -0.10; orbit.phi = 1.48; orbit.radius = 44;
      orbit.target.set(-22.0, 14.0, 1.8);
    } else if (name === "series") {
      orbit.theta = 0.04; orbit.phi = 1.48; orbit.radius = 44;
      orbit.target.set(-3.0, -7.2, 1.8);
    } else {
      orbit.theta = 0.04; orbit.phi = 1.48; orbit.radius = 34;
      orbit.target.set(3.2, 4.0, 1.8);
    }
    updateCam();
    return res;
  }

  function projectTo2D(vec3) {
    const v = vec3.clone().project(camera);
    if (v.z > 1) return null;
    const cw = container.clientWidth || 800;
    const ch = container.clientHeight || 640;
    return { x: (v.x * 0.5 + 0.5) * cw, y: (-v.y * 0.5 + 0.5) * ch, cw, ch };
  }

  function svgEl(tag, attrs, parent) {
    const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, val] of Object.entries(attrs)) n.setAttribute(k, String(val));
    parent.appendChild(n);
    return n;
  }

  const overlayArrows = document.getElementById("overlayArrows");
  const overlayBadges = document.getElementById("overlayBadges");

  function clearOverlay() {
    if (overlayArrows) overlayArrows.innerHTML = "";
    if (overlayBadges) overlayBadges.innerHTML = "";
  }

  function drawLeaderArrow(x1, y1, x2, y2, color, dashed = false) {
    const elbowX = x1 + (x2 - x1) * 0.42;
    const d = `M ${x1.toFixed(1)} ${y1.toFixed(1)} L ${elbowX.toFixed(1)} ${y1.toFixed(1)} L ${x2.toFixed(1)} ${y2.toFixed(1)}`;
    const target = overlayArrows || overlaySvg;
    svgEl("path", {
      d, fill: "none", stroke: "#ffffff", "stroke-width": 3.6, "stroke-linejoin": "round", opacity: 0.85
    }, target);
    svgEl("path", {
      d, fill: "none", stroke: color, "stroke-width": 1.9, "stroke-linejoin": "round",
      "stroke-dasharray": dashed ? "5 3" : "none",
      "marker-end": color === "#0f172a" ? "url(#arrowHeadPin)" : "url(#arrowHead3d)"
    }, target);
  }

  function drawPinBadge(tx, ty, bx, by, label, color) {
    const tw = Math.max(58, label.length * 6.3 + 12);
    const rx = bx < tx ? bx - tw : bx;
    drawLeaderArrow(bx, by, tx, ty, color || "#0f172a", false);
    const topTarget = overlayBadges || overlaySvg;
    svgEl("circle", { cx: tx, cy: ty, r: 3.4, fill: color || "#0284c7", stroke: "#fff", "stroke-width": 1.4 }, overlayArrows || overlaySvg);
    svgEl("rect", { x: rx, y: by - 9, width: tw, height: 18, rx: 4, fill: "rgba(15,23,42,0.94)", stroke: color || "#38bdf8", "stroke-width": 1.1 }, topTarget);
    const txt = svgEl("text", { x: rx + tw / 2, y: by + 3.5, "text-anchor": "middle", fill: "#f8fafc", "font-size": 9.8, "font-family": "var(--font-mono)", "font-weight": 700 }, topTarget);
    txt.textContent = label;
  }

  function rectsOverlap(a, b) {
    return !(a.x + a.w < b.x || b.x + b.w < a.x || a.y + a.h < b.y || b.y + b.h < a.y);
  }

  function avoidCalloutCollision(bx, by, tx, label, calloutRect, ch) {
    const tw = Math.max(58, label.length * 6.3 + 12);
    let ny = by;
    for (let step = 0; step < 8; step++) {
      const rx = bx < tx ? bx - tw : bx;
      const r = { x: rx - 4, y: ny - 11, w: tw + 8, h: 22 };
      if (!rectsOverlap(r, calloutRect)) break;
      // Push downward if near upper DIN rail, else push upward
      ny = calloutRect.y < ch * 0.45 ? calloutRect.y + calloutRect.h + 18 + step * 20 : calloutRect.y - 18 - step * 20;
      ny = Math.max(76, Math.min(ch - 56, ny));
    }
    return ny;
  }

  // Draggable & dismissible #callout3d state
  let calloutDismissed = false;
  let calloutDragged = false;
  let calloutDragPos = { x: 0, y: 0 };
  let calloutDragging = false;
  let calloutDragOffset = { dx: 0, dy: 0 };

  function renderCalloutBox(title, sub, noteHtml) {
    callout.innerHTML = `<div class="c3d-head" title="拖曳移動提示框"><strong>${esc(title)}</strong><button type="button" class="c3d-close" aria-label="隱藏提示" title="隱藏提示">✕</button></div><div class="c3d-body"><span class="c3d-sub">${esc(sub)}</span>${noteHtml || ""}<span class="c3d-hint">可拖曳標題移動 · 詳情見右側面板</span></div>`;
    const head = callout.querySelector(".c3d-head");
    const closeBtn = callout.querySelector(".c3d-close");
    if (closeBtn) {
      closeBtn.addEventListener("pointerdown", e => e.stopPropagation());
      closeBtn.addEventListener("click", e => {
        e.stopPropagation();
        calloutDismissed = true;
        callout.style.display = "none";
        clearOverlay();
        if (window.__PEARL_3D_DEBUG__) window.__PEARL_3D_DEBUG__.calloutVisible = false;
      });
    }
    if (head) {
      head.addEventListener("pointerdown", e => {
        e.stopPropagation();
        calloutDragging = true;
        const rect = callout.getBoundingClientRect();
        const contRect = container.getBoundingClientRect();
        const curX = rect.left - contRect.left + rect.width / 2;
        const curY = rect.top - contRect.top + rect.height / 2;
        calloutDragOffset = { dx: curX - (e.clientX - contRect.left), dy: curY - (e.clientY - contRect.top) };
        head.setPointerCapture?.(e.pointerId);
      });
    }
  }
  window.addEventListener("pointermove", e => {
    if (!calloutDragging) return;
    const contRect = container.getBoundingClientRect();
    const nx = Math.max(125, Math.min(contRect.width - 125, e.clientX - contRect.left + calloutDragOffset.dx));
    const ny = Math.max(70, Math.min(contRect.height - 60, e.clientY - contRect.top + calloutDragOffset.dy));
    calloutDragged = true;
    calloutDragPos = { x: nx, y: ny };
    callout.style.left = `${nx}px`;
    callout.style.top = `${ny}px`;
  });
  window.addEventListener("pointerup", () => { calloutDragging = false; });

  function updateCalloutAndArrows() {
    clearOverlay();
    if (activeViewTab !== "3d" || calloutDismissed) {
      callout.style.display = "none";
      return;
    }

    if (showOverviewArrows && !selectedComp && !selectedWire && !selectedPin) {
      const ovTargets = [
        ["esp32_s3", "ESP32-S3 N16R8", -130, -145],
        ["relay_2ch", "5V 2路繼電器 (NO/NC)", 140, -110],
        ["ddr_15g_5", "DDR-15G-5 (下入12V / 上出5V)", 40, -120],
        ["wago_gnd_logic", "DIN 導軌 GND 匯流排 (CMK420 20孔)", 130, -100],
        ["ph_4502c", "pH-4502C (BNC)", -155, 70],
        ["ph_divider", "2:1 分壓 10k+10k", -155, -25],
        ["rs485_mod", "TTL TO RS485 (C)", 135, 85],
        ["estop_la38", "LA38 急停按鈕", 150, 125],
      ];
      ovTargets.forEach(([cid, lbl, ox, oy]) => {
        const o = compMeshes[cid];
        if (!o) return;
        const p = projectTo2D(new THREE.Vector3(o.spec.x, o.spec.y, o.spec.z + o.spec.d * 0.5));
        if (!p) return;
        const bx = Math.max(96, Math.min(p.cw - 96, p.x + ox));
        const by = Math.max(82, Math.min(p.ch - 60, p.y + oy));
        drawPinBadge(p.x, p.y, bx, by, lbl, DATA.layers[o.comp.layer]?.color || "#0284c7");
      });
      callout.style.display = "none";
      return;
    }

    if (!calloutAnchor) {
      callout.style.display = "none";
      return;
    }

    const pt = projectTo2D(calloutAnchor);
    if (!pt) {
      callout.style.display = "none";
      return;
    }

    // Offset callout well away from DIN/backplate pin badges AND selected highlighted wire!
    const isDinBus = selectedComp && selectedComp.startsWith("wago_");
    let cx, cy;
    if (selectedWire && wireMeshes[selectedWire]) {
      const wo = wireMeshes[selectedWire];
      const samples = [];
      for (let i = 0; i <= 14; i++) {
        const sp = projectTo2D(wo.curve.getPoint(i / 14));
        if (sp) samples.push(sp);
      }
      const cands = [
        [pt.x + 210, pt.y - 125], [pt.x - 210, pt.y - 125],
        [pt.x + 210, pt.y + 125], [pt.x - 210, pt.y + 125],
        [pt.x, pt.y - 155],       [pt.x, pt.y + 155],
        [175, 118],               [pt.cw - 175, 118],
        [175, pt.ch - 92],        [pt.cw - 175, pt.ch - 92],
      ];
      let bestScore = -1;
      cx = Math.max(156, Math.min(pt.cw - 156, pt.x + 210));
      cy = Math.max(100, Math.min(pt.ch - 82, pt.y - 125));
      for (const [rx, ry] of cands) {
        const tx = Math.max(156, Math.min(pt.cw - 156, rx));
        const ty = Math.max(100, Math.min(pt.ch - 82, ry));
        const rect = { x: tx - 152, y: ty - 62, w: 304, h: 124 };
        let minD = 99999;
        for (const s of samples) {
          const dx = Math.max(rect.x - s.x, 0, s.x - (rect.x + rect.w));
          const dy = Math.max(rect.y - s.y, 0, s.y - (rect.y + rect.h));
          const d = Math.hypot(dx, dy);
          if (d < minD) minD = d;
        }
        if (minD > bestScore) { bestScore = minD; cx = tx; cy = ty; }
      }
    } else {
      const isUpper = pt.y < pt.ch * 0.42;
      const offsetX = isDinBus ? (pt.x < pt.cw * 0.5 ? 180 : -180) : (pt.x < pt.cw * 0.5 ? 210 : -210);
      const offsetY = isDinBus ? -128 : (isUpper ? 115 : (pt.y > pt.ch * 0.58 ? -120 : 115));
      cx = Math.max(150, Math.min(pt.cw - 150, pt.x + offsetX));
      cy = Math.max(96, Math.min(pt.ch - 78, pt.y + offsetY));
    }

    if (calloutDragged) {
      cx = calloutDragPos.x;
      cy = calloutDragPos.y;
    }
    callout.style.left = `${cx}px`;
    callout.style.top = `${cy}px`;
    callout.style.display = "block";
    const calloutRect = { x: cx - 148, y: cy - 60, w: 296, h: 120 };

    svgEl("circle", { cx: pt.x, cy: pt.y, r: 9, fill: "none", stroke: "#0284c7", "stroke-width": 2.4 }, overlayArrows || overlaySvg);
    svgEl("circle", { cx: pt.x, cy: pt.y, r: 4, fill: "#38bdf8", stroke: "#fff", "stroke-width": 1.2 }, overlayArrows || overlaySvg);
    const startX = cx + (pt.x > cx ? 124 : -124);
    drawLeaderArrow(startX, cy, pt.x, pt.y, "#0284c7", false);

    const PIN_DISPLAY_LABEL = {
      "ph_divider.IN": "pH PO",
      "ph_divider.OUT": "分壓 OUT→AIN0",
      "ph_divider.GND": "GND",
      "ds18b20.VCC": "VCC (3.3V)",
      "ds18b20.DQ": "DQ (IO13)",
      "ds18b20.GND": "GND",
    };

    if (selectedComp) {
      const rel = DATA.wires.filter(w => w.from.startsWith(selectedComp + ".") || w.to.startsWith(selectedComp + "."));
      let pinEntries = [];
      if (selectedComp.startsWith("wago_")) {
        // Show distinct fanned-out WAGO lever port badges instead of stacking 1 point!
        const seenSlots = new Set();
        rel.forEach(w => {
          const side = w.from.startsWith(selectedComp + ".") ? "from" : "to";
          if (_wagoPortCacheRef !== DATA.wires) {
            _wagoPortCacheRef = DATA.wires;
            _wagoPortCacheMap = buildWagoWirePortMap(DATA.wires);
          }
          const info = _wagoPortCacheMap[`${w.id}.${side}`];
          if (!info || seenSlots.has(info.slotIdx)) return;
          seenSlots.add(info.slotIdx);
          const p2 = projectTo2D(new THREE.Vector3(info.pos[0], info.pos[1], info.pos[2]));
          // Show physical top/bottom row for CMK420 (20-port) and bridged left/right side for 2x 221-415
          let slotLbl = `孔${info.slotIdx + 1}`;
          if (selectedComp === "wago_3v3") {
            slotLbl = info.slotIdx < 4 ? `左${info.slotIdx + 1}` : `右${info.slotIdx - 2}`;
          } else if (selectedComp === "wago_gnd_logic") {
            slotLbl = info.slotIdx < 10 ? `上${info.slotIdx + 1}` : `下${info.slotIdx - 9}`;
          }
          if (p2) pinEntries.push({ ref: `${selectedComp}.BUS`, label: `${slotLbl}·${w.id}`, w, p2 });
        });
        pinEntries.sort((a, b) => a.p2.x - b.p2.x);
        const half = Math.ceil(pinEntries.length / 2);
        const wLeft = pinEntries.slice(0, half);
        const wRight = pinEntries.slice(half);
        wLeft.forEach((it, i) => {
          const bx = Math.max(96, it.p2.x - 56 - (half > 3 ? (half - 1 - i) * 6 : 0));
          const rawBy = Math.max(82, Math.min(pt.ch - 60, it.p2.y + 42 + i * 24));
          const by = avoidCalloutCollision(bx, rawBy, it.p2.x, it.label, calloutRect, pt.ch);
          drawPinBadge(it.p2.x, it.p2.y, bx, by, it.label, it.w.color_hex);
        });
        wRight.forEach((it, i) => {
          const bx = Math.min(pt.cw - 96, it.p2.x + 56 + (half > 3 ? i * 6 : 0));
          const rawBy = Math.max(82, Math.min(pt.ch - 60, it.p2.y + 42 + i * 24));
          const by = avoidCalloutCollision(bx, rawBy, it.p2.x, it.label, calloutRect, pt.ch);
          drawPinBadge(it.p2.x, it.p2.y, bx, by, it.label, it.w.color_hex);
        });
      } else {
        const seenPins = new Map();
        rel.forEach(w => {
          const ref = w.from.startsWith(selectedComp + ".") ? w.from : w.to;
          if (!seenPins.has(ref)) seenPins.set(ref, w);
        });
        const leftPins = [], rightPins = [];
        Array.from(seenPins.entries()).slice(0, 8).forEach(([ref, w]) => {
          const arr3 = get3DPinPos(ref);
          if (!arr3) return;
          const p2 = projectTo2D(new THREE.Vector3(arr3[0], arr3[1], arr3[2]));
          if (!p2) return;
          (p2.x <= pt.x ? leftPins : rightPins).push({ ref, w, p2 });
        });
        leftPins.sort((a, b) => a.p2.y - b.p2.y);
        rightPins.sort((a, b) => a.p2.y - b.p2.y);
        leftPins.forEach((it, i) => {
          const pinShort = PIN_DISPLAY_LABEL[it.ref] || it.ref.split(".")[1];
          const lbl = `${pinShort}·${it.w.id}`;
          const bx = Math.max(92, it.p2.x - 58);
          const rawBy = Math.max(82, Math.min(pt.ch - 60, it.p2.y + (i - (leftPins.length - 1) / 2) * 20));
          const by = avoidCalloutCollision(bx, rawBy, it.p2.x, lbl, calloutRect, pt.ch);
          drawPinBadge(it.p2.x, it.p2.y, bx, by, lbl, it.w.color_hex);
        });
        rightPins.forEach((it, i) => {
          const pinShort = PIN_DISPLAY_LABEL[it.ref] || it.ref.split(".")[1];
          const lbl = `${pinShort}·${it.w.id}`;
          const bx = Math.min(pt.cw - 92, it.p2.x + 58);
          const rawBy = Math.max(82, Math.min(pt.ch - 60, it.p2.y + (i - (rightPins.length - 1) / 2) * 20));
          const by = avoidCalloutCollision(bx, rawBy, it.p2.x, lbl, calloutRect, pt.ch);
          drawPinBadge(it.p2.x, it.p2.y, bx, by, lbl, it.w.color_hex);
        });
      }
    } else if (selectedWire && wireMeshes[selectedWire]) {
      const o = wireMeshes[selectedWire];
      const f2 = projectTo2D(o.p0);
      const t2 = projectTo2D(o.p1);
      if (f2) drawPinBadge(f2.x, f2.y, Math.max(92, Math.min(pt.cw - 92, f2.x + (f2.x < pt.cw / 2 ? -24 : 24))), Math.max(82, f2.y - 26), `起:${o.wire.from.split(".")[1]}`, o.wire.color_hex);
      if (t2) drawPinBadge(t2.x, t2.y, Math.max(92, Math.min(pt.cw - 92, t2.x + (t2.x < pt.cw / 2 ? -24 : 24))), Math.min(pt.ch - 60, t2.y + 26), `終:${o.wire.to.split(".")[1]}`, o.wire.color_hex);
    }
  }

  let activeTourStep = -1;
  let tourFocusComps = null;
  let tourFocusWires = null;

  function syncSelection() {
    calloutAnchor = null;
    flowArrow.visible = false;
    const blackoutComps = new Set(["ddr_15g_5", "esp32_s3", "ads1115", "ds3231", "relay_2ch", "rs485_mod", "ph_4502c", "tds_sen0244", "led_ind_12v"]);

    for (const [cid, o] of Object.entries(compMeshes)) {
      const layerMatch = activeLayer === "all" || o.comp.layer === activeLayer;
      let hit = layerMatch;
      let glow = false;
      let emissiveHex = 0x0ea5e9;
      let emissiveAmt = 0.25;

      if (tourFocusComps) {
        hit = tourFocusComps.has(cid);
        glow = hit;
        emissiveHex = activeTourStep === 3 ? (cid === "relay_2ch" ? 0xdc2626 : 0xeab308) : 0x0284c7;
        emissiveAmt = 0.34;
      } else if (selectedPin) {
        const pinCid = selectedPin.split(".")[0];
        hit = cid === pinCid || DATA.wires.some(w =>
          (w.from === selectedPin && w.to.startsWith(cid + ".")) ||
          (w.to === selectedPin && w.from.startsWith(cid + "."))
        );
        glow = cid === pinCid;
      } else if (selectedComp) {
        hit = cid === selectedComp || DATA.wires.some(w =>
          (w.from.startsWith(selectedComp + ".") && w.to.startsWith(cid + ".")) ||
          (w.to.startsWith(selectedComp + ".") && w.from.startsWith(cid + "."))
        );
        glow = cid === selectedComp;
      } else if (selectedWire) {
        const sw = DATA.wires.find(x => x.id === selectedWire);
        hit = sw && (sw.from.startsWith(cid + ".") || sw.to.startsWith(cid + "."));
        glow = !!hit;
      }

      if (faultState.active && faultState.type === "blackout" && blackoutComps.has(cid)) {
        hit = false;
        glow = false;
      }
      if (faultState.active && faultState.type === "overflow" && cid === "esp32_s3") {
        hit = false;
      }
      if (faultState.active && faultState.targetComp === cid && faultState.type !== "blackout") {
        glow = true;
        emissiveHex = faultState.type === "overflow" ? 0x0ea5e9 : 0xff2200;
        emissiveAmt = 0.55;
      }

      o.mats.forEach(m => {
        if (m.emissive) {
          m.emissive.setHex(glow ? emissiveHex : 0x000000);
          m.emissiveIntensity = glow ? emissiveAmt : 0;
        }
        if (!m.alphaTest) {
          if (!cid.startsWith("wago_")) {
            m.transparent = !hit;
            m.opacity = hit ? 1.0 : 0.24;
          } else {
            m.opacity = hit ? 0.44 : 0.14;
          }
        } else {
          m.opacity = hit ? 1.0 : 0.28;
        }
      });
    }

    if (activeWireHalo) {
      scene.remove(activeWireHalo);
      activeWireHalo.geometry.dispose();
      activeWireHalo.material.dispose();
      activeWireHalo = null;
    }
    for (const [wid, o] of Object.entries(wireMeshes)) {
      const layerMatch = activeLayer === "all" || o.wire.layer === activeLayer;
      let hit = layerMatch;
      let glow = false;
      if (tourFocusWires) {
        hit = tourFocusWires.has(wid);
        glow = hit;
      } else if (tourFocusComps) {
        hit = tourFocusComps.has(o.wire.from.split(".")[0]) && tourFocusComps.has(o.wire.to.split(".")[0]);
        glow = hit;
      } else if (selectedPin) {
        hit = o.wire.from === selectedPin || o.wire.to === selectedPin;
        glow = hit;
      } else if (selectedComp) {
        hit = o.wire.from.startsWith(selectedComp + ".") || o.wire.to.startsWith(selectedComp + ".");
        glow = hit;
      } else if (selectedWire) {
        hit = wid === selectedWire;
        glow = hit;
      }
      if (faultState.active && faultState.type === "blackout") hit = false;
      const singleWireFocus = !!selectedWire && !selectedComp && !selectedPin && !tourFocusWires && !tourFocusComps;
      o.mat.opacity = hit ? 1.0 : (singleWireFocus ? 0.04 : 0.10);
      o.mat.emissive.set(glow ? new THREE.Color(o.wire.color_hex) : new THREE.Color(0x000000));
      o.mat.emissiveIntensity = glow ? (singleWireFocus ? 1.25 : 0.55) : 0;
    }
    if (selectedWire && wireMeshes[selectedWire]) {
      const swo = wireMeshes[selectedWire];
      const haloGeo = buildSharpOrthoTubeGeometry(swo.curve, swo.rad * 2.55, 8);
      const haloMat = new THREE.MeshBasicMaterial({
        color: new THREE.Color(swo.wire.color_hex === "#111827" || swo.wire.color_hex === "#0f172a" ? "#38bdf8" : swo.wire.color_hex),
        transparent: true,
        opacity: 0.46,
        depthWrite: false,
      });
      activeWireHalo = new THREE.Mesh(haloGeo, haloMat);
      scene.add(activeWireHalo);
    }

    // Highlight active / wiring-test / hovered 3D Pin Anchors
    for (const [ref, arr] of Object.entries(pinAnchorMap)) {
      const isSelected = ref === selectedPin;
      const isPinA = wiringTestMode && ref === wiringPinA;
      const isHovered = ref === hoveredPin;
      arr.forEach(item => {
        if (isPinA) {
          item.mat.emissive.setHex(0x22c55e);
          item.mat.emissiveIntensity = 0.95;
          item.ringMat.color.setHex(0x22c55e);
          item.ringMat.opacity = 1.0;
          item.mesh.scale.setScalar(1.55);
        } else if (isSelected) {
          item.mat.emissive.setHex(0x0ea5e9);
          item.mat.emissiveIntensity = 0.85;
          item.ringMat.color.setHex(0x38bdf8);
          item.ringMat.opacity = 0.95;
          item.mesh.scale.setScalar(1.45);
        } else if (isHovered) {
          item.mat.emissive.setHex(0x38bdf8);
          item.mat.emissiveIntensity = 0.7;
          item.ringMat.color.setHex(0x38bdf8);
          item.ringMat.opacity = 0.85;
          item.mesh.scale.setScalar(1.38);
        } else {
          item.mat.emissive.setHex(0x000000);
          item.mat.emissiveIntensity = 0;
          item.ringMat.opacity = wiringTestMode ? 0.35 : 0.0;
          item.mesh.scale.setScalar(1.0);
        }
      });
    }

    calloutDismissed = false;
    calloutDragged = false;
    if (selectedPin && pinAnchorMap[selectedPin]) {
      const anchor = pinAnchorMap[selectedPin][0].mesh.position;
      const [cid, pid] = selectedPin.split(".");
      const p = DATA.components[cid]?.pins?.[pid];
      calloutAnchor = anchor.clone();
      const cnt = DATA.wires.filter(w => w.from === selectedPin || w.to === selectedPin).length;
      renderCalloutBox(`🔩 ${selectedPin}`, `${p?.voltage ?? 0}V / 上限 ${p?.max_voltage ?? 0}V · ${p?.gnd_domain || ""}`, `<span class="c3d-note" style="color:#e2e8f0">連結 ${cnt} 條線</span>`);
    } else if (selectedComp && compMeshes[selectedComp]) {
      const o = compMeshes[selectedComp];
      calloutAnchor = new THREE.Vector3(o.spec.x, o.spec.y, o.spec.z + o.spec.d * 0.52);
      const cnt = DATA.wires.filter(w => w.from.startsWith(selectedComp + ".") || w.to.startsWith(selectedComp + ".")).length;
      const shortWarn = selectedComp === "relay_2ch" ? "設 H 高電平＋10kΩ 下拉"
        : selectedComp === "estop_la38" ? "只切補水泵，嚴禁切循環泵"
        : selectedComp === "esp32_s3" ? "禁驅動 GPIO38 RGB"
        : selectedComp === "ph_4502c" ? "Po 必經 10k+10k 分壓"
        : selectedComp === "rs485_mod" ? "電源+數字雙隔離"
        : selectedComp === "orp_sensor" ? "核對 4 芯線色與手冊"
        : "";
      renderCalloutBox(o.comp.name, `${o.comp.part_number} · ${cnt} 條線`, shortWarn ? `<span class="c3d-note">⚠️ ${esc(shortWarn)}</span>` : "");
    } else if (selectedWire && wireMeshes[selectedWire]) {
      const o = wireMeshes[selectedWire];
      calloutAnchor = o.midPt.clone();
      renderCalloutBox(`${o.wire.id} · ${o.wire.color_zh} (${o.wire.awg})`, `${o.wire.from} → ${o.wire.to}`, `<span class="c3d-note" style="color:#e2e8f0">${esc(o.wire.notes)}</span>`);
      flowArrow.position.copy(o.midPt);
      flowArrow.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), o.midTan.clone().normalize());
      flowArrow.visible = true;
    }

    updateCalloutAndArrows();
    if (window.__PEARL_3D_DEBUG__) {
      window.__PEARL_3D_DEBUG__.calloutVisible = callout.style.display === "block";
    }
  }

  // CAD Mouse + Tablet Touch Controls:
  //   Mouse: Right-drag = Rotate, Middle-drag = Pan, Left-click = Select, Wheel = Zoom
  //   Touch: 1-finger drag = Rotate, 1-finger tap = Select, 2-finger pinch/drag = Zoom + Pan
  let dragging = false, moved = false, dragBtn = -1, lastX = 0, lastY = 0;
  const activeTouches = new Map();
  let touchMoved = false, touchMultiUsed = false, lastPinchDist = 0, lastPinchMidX = 0, lastPinchMidY = 0;
  const dom = renderer.domElement;

  function getTouchPairMetrics() {
    const pts = Array.from(activeTouches.values());
    const dx = pts[1].x - pts[0].x;
    const dy = pts[1].y - pts[0].y;
    return {
      dist: Math.hypot(dx, dy),
      midX: (pts[0].x + pts[1].x) * 0.5,
      midY: (pts[0].y + pts[1].y) * 0.5,
    };
  }

  function clearHoverPinTip() {
    if (hoveredPin) {
      hoveredPin = null;
      syncSelection();
    }
    pinHoverTip.style.display = "none";
  }

  function handleSelectAt(clientX, clientY) {
    const rect = dom.getBoundingClientRect();
    const mouse = new THREE.Vector2(
      ((clientX - rect.left) / rect.width) * 2 - 1,
      -((clientY - rect.top) / rect.height) * 2 + 1
    );
    const ray = new THREE.Raycaster();
    ray.setFromCamera(mouse, camera);

    // Priority 1: Clickable 3D Pin Anchors
    const pinHits = ray.intersectObjects(pinAnchorMeshes, false);
    if (pinHits.length > 0) {
      const info = pinHits[0].object.userData;
      if (wiringTestMode) {
        if (!wiringPinA) {
          wiringPinA = info.pinRef;
          selectedPin = info.pinRef;
          faultBanner.className = "fault-banner-3d warn";
          faultBanner.innerHTML = `<div class="fault-banner-head"><strong>🔌 試接模式：已選起點 ${esc(wiringPinA)}</strong><span class="fault-code-pill">步驟 2/2</span></div><div>請點擊第二個 3D 端子錨點，即時執行 JS 版 <code>verify_wiring</code> 安全檢查！</div>`;
          faultBanner.style.display = "block";
          syncSelection();
        } else {
          const pinA = wiringPinA;
          wiringPinA = null;
          selectedPin = null;
          runTestWirePair(pinA, info.pinRef);
        }
        return;
      }
      selectedComp = null;
      selectedWire = null;
      selectedPin = info.pinRef;
      showPinInspector(info.pinRef);
      syncSelection();
      renderChecklist();
      return;
    }

    // Priority 2: Components & Wires
    const hits = ray.intersectObjects(pickables, false);
    if (hits.length > 0) {
      const info = hits[0].object.userData;
      selectedPin = null;
      if (info.kind === "comp") {
        selectedWire = null;
        selectedComp = info.id;
        showCompInspector(info.id);
      } else if (info.kind === "wire") {
        selectedComp = null;
        selectedWire = info.id;
        const w = DATA.wires.find(x => x.id === info.id);
        if (w) showWireInspector(w);
      }
      applyFilters();
      renderChecklist();
    } else {
      selectedPin = null;
      selectedComp = null;
      selectedWire = null;
      applyFilters();
      renderChecklist();
    }
  }

  dom.addEventListener("contextmenu", e => e.preventDefault());
  dom.addEventListener("auxclick", e => { if (e.button === 1) e.preventDefault(); });
  dom.addEventListener("mousedown", e => { if (e.button === 1) e.preventDefault(); });
  dom.addEventListener("pointerdown", e => {
    if (e.pointerType === "touch") {
      e.preventDefault();
      clearHoverPinTip();
      activeTouches.set(e.pointerId, { x: e.clientX, y: e.clientY });
      try { dom.setPointerCapture?.(e.pointerId); } catch (_) {}
      if (activeTouches.size === 1) {
        touchMoved = false;
        touchMultiUsed = false;
      } else if (activeTouches.size >= 2) {
        touchMultiUsed = true;
        const m = getTouchPairMetrics();
        lastPinchDist = m.dist;
        lastPinchMidX = m.midX;
        lastPinchMidY = m.midY;
      }
      return;
    }
    if (e.button === 1) e.preventDefault();
    dragging = true;
    moved = false;
    dragBtn = e.button;
    lastX = e.clientX;
    lastY = e.clientY;
    try { dom.setPointerCapture?.(e.pointerId); } catch (_) {}
  });
  dom.addEventListener("pointermove", e => {
    if (e.pointerType === "touch") {
      if (!activeTouches.has(e.pointerId)) return;
      e.preventDefault();
      const prev = activeTouches.get(e.pointerId);
      const dx = e.clientX - prev.x;
      const dy = e.clientY - prev.y;
      activeTouches.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (activeTouches.size === 1 && !touchMultiUsed) {
        if (Math.abs(dx) + Math.abs(dy) > 4) touchMoved = true;
        orbit.theta -= dx * 0.008;
        orbit.phi = Math.max(0.25, Math.min(2.85, orbit.phi - dy * 0.008));
        updateCam();
      } else if (activeTouches.size >= 2) {
        touchMultiUsed = true;
        const m = getTouchPairMetrics();
        if (lastPinchDist > 1 && m.dist > 1) {
          orbit.radius = Math.max(12, Math.min(170, orbit.radius * (lastPinchDist / m.dist)));
        }
        const panScale = Math.max(0.025, orbit.radius * 0.0012);
        orbit.target.x -= (m.midX - lastPinchMidX) * panScale;
        orbit.target.y += (m.midY - lastPinchMidY) * panScale;
        lastPinchDist = m.dist;
        lastPinchMidX = m.midX;
        lastPinchMidY = m.midY;
        updateCam();
      }
      return;
    }
    if (dragging) {
      const dx = e.clientX - lastX;
      const dy = e.clientY - lastY;
      if (Math.abs(dx) + Math.abs(dy) > 3) moved = true;
      lastX = e.clientX;
      lastY = e.clientY;
      if (dragBtn === 1) {
        orbit.target.x -= dx * 0.055;
        orbit.target.y += dy * 0.055;
        updateCam();
      } else if (dragBtn === 2) {
        orbit.theta -= dx * 0.008;
        orbit.phi = Math.max(0.25, Math.min(2.85, orbit.phi - dy * 0.008));
        updateCam();
      }
      return;
    }
    // Live hover highlight on 3D Pin Anchors
    const rect = dom.getBoundingClientRect();
    const mouse = new THREE.Vector2(
      ((e.clientX - rect.left) / rect.width) * 2 - 1,
      -((e.clientY - rect.top) / rect.height) * 2 + 1
    );
    const ray = new THREE.Raycaster();
    ray.setFromCamera(mouse, camera);
    const pinHits = ray.intersectObjects(pinAnchorMeshes, false);
    if (pinHits.length > 0) {
      const info = pinHits[0].object.userData;
      const p = DATA.components[info.cid]?.pins?.[info.pid];
      if (hoveredPin !== info.pinRef) {
        hoveredPin = info.pinRef;
        syncSelection();
      }
      dom.style.cursor = wiringTestMode ? "crosshair" : "pointer";
      pinHoverTip.textContent = `🔩 ${info.pinRef} · ${p?.voltage ?? 0}V (max ${p?.max_voltage ?? 0}V) · ${p?.gnd_domain || ""}`;
      pinHoverTip.style.left = `${Math.min(rect.width - 240, e.clientX - rect.left + 14)}px`;
      pinHoverTip.style.top = `${Math.max(12, e.clientY - rect.top - 26)}px`;
      pinHoverTip.style.display = "block";
    } else {
      if (hoveredPin) {
        hoveredPin = null;
        syncSelection();
      }
      dom.style.cursor = wiringTestMode ? "crosshair" : "default";
      pinHoverTip.style.display = "none";
    }
  });
  dom.addEventListener("pointerleave", () => {
    clearHoverPinTip();
  });
  dom.addEventListener("pointercancel", e => {
    if (e.pointerType === "touch") {
      activeTouches.delete(e.pointerId);
      if (activeTouches.size < 2) lastPinchDist = 0;
      if (activeTouches.size === 0) {
        touchMoved = false;
        touchMultiUsed = false;
      }
      return;
    }
    dragging = false;
    dragBtn = -1;
  });
  dom.addEventListener("pointerup", e => {
    if (e.pointerType === "touch") {
      const wasTap = activeTouches.size === 1 && !touchMoved && !touchMultiUsed;
      activeTouches.delete(e.pointerId);
      if (activeTouches.size < 2) lastPinchDist = 0;
      if (activeTouches.size === 0) {
        touchMoved = false;
        touchMultiUsed = false;
      }
      if (wasTap) handleSelectAt(e.clientX, e.clientY);
      return;
    }
    const btn = e.button;
    dragging = false;
    dragBtn = -1;
    if (moved || btn !== 0) return;
    handleSelectAt(e.clientX, e.clientY);
  });
  dom.addEventListener("wheel", e => {
    e.preventDefault();
    orbit.radius = Math.max(12, Math.min(170, orbit.radius + e.deltaY * 0.035));
    updateCam();
  }, { passive: false });

  // Preset cameras (Plan 1 Unified Top-Down + Left Pumps/Ultrasonic/Lighting 5-zone layout)
  const presets = {
    overview: { theta: 0.01,  phi: 1.54, radius: 124, tx: -10.5, ty: 2.2,   tz: 1.2 },
    lighting: { theta: 0.03,  phi: 1.52, radius: 46,  tx: -35.0, ty: -10.5, tz: 1.2 },
    din:      { theta: 0.03,  phi: 1.50, radius: 34,  tx: 0.0,   ty: -6.8,  tz: 1.5 },
    esp:      { theta: 0.02,  phi: 1.50, radius: 34,  tx: 0.0,   ty: 8.2,   tz: 1.2 },
    pump:     { theta: -0.04, phi: 1.50, radius: 56,  tx: -26.5, ty: 12.5,  tz: 1.5 },
    sensor:   { theta: 0.02,  phi: 1.52, radius: 44,  tx: 3.8,   ty: 24.0,  tz: 1.2 },
    angle:    { theta: 0.42,  phi: 1.18, radius: 108, tx: -10.5, ty: 1.8,   tz: 2.2 },
  };
  container.querySelectorAll("[data-cam]").forEach(btn => {
    btn.addEventListener("click", () => {
      const p = presets[btn.dataset.cam];
      if (!p) return;
      orbit.theta = p.theta; orbit.phi = p.phi; orbit.radius = p.radius;
      orbit.target.set(p.tx, p.ty, p.tz);
      updateCam();
      updateCalloutAndArrows();
    });
  });

  document.getElementById("btnToggleOverviewArrows").addEventListener("click", ev => {
    showOverviewArrows = !showOverviewArrows;
    if (showOverviewArrows) { selectedPin = null; selectedComp = null; selectedWire = null; }
    ev.currentTarget.classList.toggle("active", showOverviewArrows);
    ev.currentTarget.textContent = showOverviewArrows ? "引線總覽：開" : "引線總覽：關";
    applyFilters();
  });
  document.getElementById("btnToggleLid").addEventListener("click", ev => {
    zonePlateGroup.visible = !zonePlateGroup.visible;
    ev.currentTarget.classList.toggle("active", zonePlateGroup.visible);
    ev.currentTarget.textContent = zonePlateGroup.visible ? "分區底板：開" : "分區底板：關";
  });
  document.getElementById("btnToggleExternal").addEventListener("click", ev => {
    externalGroup.visible = !externalGroup.visible;
    ev.currentTarget.classList.toggle("active", externalGroup.visible);
    ev.currentTarget.textContent = externalGroup.visible ? "外部元件：顯示" : "外部元件：隱藏";
  });

  // Wiring Test Mode & Fault Lab preset controls
  document.getElementById("btnWiringTestMode").addEventListener("click", ev => {
    wiringTestMode = !wiringTestMode;
    wiringPinA = null;
    ev.currentTarget.classList.toggle("active", wiringTestMode);
    ev.currentTarget.textContent = wiringTestMode ? "🔌 試接模式：開" : "🔌 試接模式：關";
    if (wiringTestMode) {
      faultBanner.className = "fault-banner-3d warn";
      faultBanner.innerHTML = `<div class="fault-banner-head"><strong>🔌 互動試接模式已開啟</strong><span class="fault-code-pill">步驟 1/2</span></div><div>請在 3D 畫面依序點擊<strong>兩個金屬端子錨點</strong>（Pin Anchor），前端 JS 會即時套用 <code>verify_wiring</code> 安全規則檢查並觸發故障動畫。</div>`;
      faultBanner.style.display = "block";
    } else if (!faultState.active) {
      faultBanner.style.display = "none";
    }
    if (window.__PEARL_3D_DEBUG__) window.__PEARL_3D_DEBUG__.wiringTestMode = wiringTestMode;
    syncSelection();
  });
  container.querySelectorAll(".fault-btn").forEach(btn => {
    btn.addEventListener("click", () => triggerFaultPreset(btn.dataset.fault));
  });
  document.getElementById("btnResetFault").addEventListener("click", clearFaultSimulation);

  // Clear selectedPin cleanly if global clear button or layer button clicked
  document.getElementById("btnClearSel")?.addEventListener("click", () => { selectedPin = null; });
  document.getElementById("layerFilters")?.addEventListener("click", () => { selectedPin = null; });

  function resize() {
    const w = container.clientWidth || 800;
    const h = container.clientHeight || 640;
    const aspect = w / h;
    camera.aspect = aspect;
    camera.fov = aspect < 1 ? Math.min(58, 38 / Math.max(0.65, aspect)) : 38;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
    updateCalloutAndArrows();
  }
  window.addEventListener("resize", resize);

  window.__PEARL_3D_DEBUG__ = {
    componentsBuilt: Object.keys(compMeshes).length,
    texturesLoaded,
    wiresBuilt: resolvedWireCount,
    pinAnchorsBuilt: pinAnchorMeshes.length,
    calloutVisible: false,
    hasPermanentStickers: false,
    hasLeaderArrows: true,
    hasFloatingTank: false,
    hasFloatingDripLoop: false,
    emiZoneVisible: false,
    standoffHighlightVisible: false,
    activeTourStep: -1,
    tourModalOpen: false,
    lidVisible: lid.visible,
    get externalGroupVisible() { return externalGroup.visible; },
    isCompInExternalGroup(cid) { return !!compMeshes[cid]?.isExt; },
    wiringTestMode: false,
    activeFaultType: "none",
    mouseControls: { select: "left", rotate: "right", pan: "middle", zoom: "wheel" },
    touchControls: { tap: "select", oneFinger: "rotate", twoFinger: "pinch-zoom+pan" },
    selectComp(cid) {
      selectedPin = null; selectedWire = null; selectedComp = cid;
      showCompInspector(cid); applyFilters(); renderChecklist();
    },
    selectPin(pinRef) {
      selectedComp = null; selectedWire = null; selectedPin = pinRef;
      showPinInspector(pinRef); syncSelection();
    },
    selectWire(wid) {
      const w = DATA.wires.find(x => x.id === wid);
      if (!w) return;
      selectedComp = null; selectedPin = null; selectedWire = wid;
      showWireInspector(w); applyFilters(); renderChecklist();
    },
    hasActiveWireHalo() {
      return !!activeWireHalo;
    },
    setCameraPreset(name) {
      const p = presets[name];
      if (!p) return;
      orbit.theta = p.theta; orbit.phi = p.phi; orbit.radius = p.radius;
      orbit.target.set(p.tx, p.ty, p.tz);
      updateCam(); updateCalloutAndArrows();
    },
    setTourStep: () => {},
    closeTour: () => {},
    triggerFaultPreset,
    testWirePair: runTestWirePair,
    resetFault: clearFaultSimulation,
  };

  let lastTs = performance.now();
  function animate(now) {
    requestAnimationFrame(animate);
    const dt = Math.min(0.05, ((now || performance.now()) - lastTs) * 0.001);
    lastTs = now || performance.now();

    if (faultState.active) {
      faultState.t += dt;
      const pulse = 0.5 + 0.5 * Math.sin(faultState.t * 9.0);
      if (faultState.testWireMesh?.material) {
        faultState.testWireMesh.material.emissiveIntensity = 0.45 + pulse * 0.9;
      }
      if (faultState.type === "smoke") {
        faultState.particles.forEach(pt => {
          pt.phase = (pt.phase + dt * (pt.isSpark ? 1.8 : 0.48)) % 1.0;
          const a = pt.phase;
          if (pt.isSpark) {
            pt.mesh.position.set(
              pt.origin.x + pt.vx * a,
              pt.origin.y + pt.vy * a - 1.8 * a * a,
              pt.origin.z + pt.vz * a
            );
            pt.mesh.scale.setScalar(1.0 - a * 0.7);
          } else {
            pt.mesh.position.set(
              pt.origin.x + pt.vx * a + Math.sin(faultState.t * 2.5 + pt.wobble) * 0.35,
              pt.origin.y + pt.vy * a * 2.1,
              pt.origin.z + pt.vz * a
            );
            pt.mesh.scale.setScalar(0.55 + a * 2.2);
            pt.mat.opacity = Math.sin(a * Math.PI) * 0.62;
          }
        });
      } else if (faultState.type === "overflow") {
        faultState.particles.forEach(pt => {
          pt.phase = (pt.phase + dt * 0.85) % 1.0;
          const a = pt.phase;
          pt.mesh.position.set(
            pt.origin.x + pt.vx * a,
            pt.origin.y + pt.vy * a - 7.8 * a * a,
            pt.origin.z + pt.vz * a
          );
          pt.mat.opacity = (1.0 - a * 0.5) * 0.88;
        });
        faultState.ripples.forEach(rp => {
          rp.phase = (rp.phase + dt * 0.7) % 1.0;
          const s = 0.8 + rp.phase * 5.2;
          rp.mesh.scale.set(s, s, 1);
          rp.mat.opacity = (1.0 - rp.phase) * 0.58;
        });
      }
      if (faultState.targetComp && compMeshes[faultState.targetComp] && faultState.type !== "blackout") {
        compMeshes[faultState.targetComp].mats.forEach(m => {
          if (m.emissive) m.emissiveIntensity = 0.25 + pulse * 0.65;
        });
      }
    }

    if (activeViewTab === "3d") {
      renderer.render(scene, camera);
      updateCalloutAndArrows();
    }
  }
  animate();

  viewer3D = { resize, syncSelection };
  syncSelection();
}
"""
