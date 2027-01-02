#!/usr/bin/env python3
"""
Interactive Wokwi Simulator visual canvas + docked structured Serial Terminal
for Tab 4 ("⚡ Wokwi 模擬與終端機") inside docs/interactive-wiring-guide.html.

Directly renders DATA.wokwi_diagram (generated from hardware/wiring.yaml) on an
authentic dark Wokwi workbench SVG canvas with clickable slide switches, glowing
LEDs, live relay states, rotating potentiometers, stopwatch, and Fail-Safe simulation.
"""

from __future__ import annotations

WOKWI_TAB_CSS = """
  .stage-wokwi {
    display: none;
    flex: 1;
    flex-direction: column;
    min-height: 620px;
    background: #1e1e1e;
    color: #e2e8f0;
    overflow: hidden;
  }
  .stage-wokwi.active {
    display: flex;
  }
  .wk-topbar {
    background: #141414;
    border-bottom: 1px solid #333;
    padding: 7px 14px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
  }
  .wk-brand {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 14px;
    font-weight: 700;
    color: #fff;
  }
  .wk-logo {
    font-family: var(--font-mono);
    letter-spacing: 0.08em;
    background: #0f172a;
    border: 1px solid #38bdf8;
    color: #38bdf8;
    padding: 2px 7px;
    border-radius: 5px;
    font-size: 12px;
  }
  .wk-sim-btns {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }
  .wk-circle-btn {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    border: none;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 14px;
    font-weight: 700;
    color: #fff;
    cursor: pointer;
    background: #525252;
    padding: 0;
  }
  .wk-circle-btn.green { background: #16a34a; }
  .wk-circle-btn.green:hover { background: #22c55e; }
  .wk-circle-btn:hover { background: #737373; }
  .wk-clock {
    background: #e5e7eb;
    color: #111827;
    font-family: var(--font-mono);
    font-size: 12.5px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 5px;
    display: inline-flex;
    align-items: center;
    gap: 8px;
  }
  .wk-canvas-wrap {
    position: relative;
    flex: 1;
    min-height: 380px;
    background: #2b2b2b;
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  #wkCanvasSvg {
    width: 100%;
    height: 100%;
    display: block;
    user-select: none;
  }
  .wk-canvas-hint {
    position: absolute;
    bottom: 8px;
    left: 10px;
    font-size: 11px;
    color: #cbd5e1;
    background: rgba(15, 23, 42, 0.80);
    border: 1px solid #475569;
    border-radius: 6px;
    padding: 3px 8px;
    pointer-events: none;
  }
  .wk-part-interactive { cursor: pointer; }
  .wk-part-interactive:hover { filter: brightness(1.15); }
  .wk-tune-bar {
    background: #1b2230;
    border-top: 1px solid #334155;
    border-bottom: 1px solid #334155;
    padding: 7px 14px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 14px;
    font-size: 11.5px;
    color: #e2e8f0;
  }
  .wk-slider-item {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .wk-slider-item input[type="range"] { width: 110px; }
  .wk-slider-item span.val {
    font-family: var(--font-mono);
    color: #7dd3fc;
    min-width: 48px;
    text-align: right;
  }
  .wk-toggle {
    font-size: 11px;
    padding: 4px 9px;
    border-radius: 6px;
    border: 1px solid #475569;
    background: #1e293b;
    color: #e2e8f0;
    cursor: pointer;
    font-weight: 600;
  }
  .wk-toggle:hover { border-color: #38bdf8; }
  .wk-toggle.on { background: #0f766e; border-color: #14b8a6; color: #fff; }
  .wk-toggle.danger.on { background: #b91c1c; border-color: #ef4444; color: #fff; }
  .wk-dock {
    background: #0b1220;
    padding: 10px 14px 12px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    max-height: 240px;
  }
  .wk-dock-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    font-size: 12px;
    font-weight: 700;
    color: #f8fafc;
  }
  .wk-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .wk-badge {
    background: #064e3b;
    border: 1px solid #10b981;
    color: #d1fae5;
    border-radius: 5px;
    padding: 2px 8px;
    font-size: 10.5px;
    font-family: var(--font-mono);
  }
  .wk-badge.warn {
    background: #7f1d1d;
    border-color: #ef4444;
    color: #fee2e2;
  }
  .wk-term {
    background: #050811;
    border: 1px solid #263554;
    border-radius: 7px;
    padding: 7px 10px;
    font-family: var(--font-mono);
    font-size: 11px;
    line-height: 1.48;
    color: #e2e8f0;
    height: 128px;
    overflow-y: auto;
    white-space: pre-wrap;
  }
  .wk-term .t-pass { color: #4ade80; }
  .wk-term .t-warn { color: #fbbf24; }
  .wk-term .t-err  { color: #f87171; }
  .wk-term .t-live { color: #38bdf8; }
  .wk-term .t-dim  { color: #64748b; }
  .wk-cli-note {
    font-size: 10.6px;
    color: #94a3b8;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
  }
  .wk-cli-note code { color: #bae6fd; font-family: var(--font-mono); }
  .wk-cli-details summary {
    cursor: pointer;
    color: #7dd3fc;
    font-weight: 600;
    list-style: none;
  }
  .wk-cli-details summary::-webkit-details-marker { display: none; }
  .wk-cli-details code {
    display: inline-block;
    margin-top: 3px;
    padding: 2px 6px;
    border-radius: 4px;
    background: #0f172a;
    border: 1px solid #334155;
    word-break: break-all;
  }
  .side-wokwi-panel {
    display: none;
    flex: 1 1 0;
    min-height: 0;
    flex-direction: column;
    gap: 10px;
    overflow: hidden;
  }
  .side-wokwi-panel.active { display: flex; }
  .side-wokwi-panel > .panel {
    display: flex;
    flex-direction: column;
    min-height: 0;
  }
  .side-wokwi-panel > .panel:first-child {
    flex: 0 1 auto;
    max-height: 46%;
  }
  .side-wokwi-panel > .panel:last-child {
    flex: 1 1 0;
    min-height: 180px;
  }
  .wk-guide-body {
    flex: 1 1 auto;
    min-height: 0;
    max-height: 360px;
    overflow-y: auto;
    padding: 10px 12px 12px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    font-size: 11.6px;
    line-height: 1.5;
    color: #334155;
  }
  @media (min-width: 1440px) {
    .side-wokwi-panel .wk-guide-body { max-height: none; }
  }
  @media (max-width: 1120px) {
    .stage-wokwi { min-height: 0; }
    .wk-canvas-wrap { min-height: 320px; height: 48vh; max-height: 480px; }
    .side-wokwi-panel {
      flex: 0 0 auto;
      height: auto;
      overflow: visible;
    }
    .side-wokwi-panel > .panel:first-child {
      flex: 0 0 auto;
      max-height: none;
    }
    .side-wokwi-panel > .panel:last-child {
      flex: 0 0 auto;
      min-height: 0;
    }
    .side-wokwi-panel .wk-guide-body {
      max-height: none;
      overflow-y: visible;
    }
  }
  @media (max-width: 640px) {
    .wk-topbar { padding: 6px 10px; gap: 6px; }
    .wk-brand { font-size: 12.5px; gap: 6px; }
    .wk-clock { font-size: 11.5px; padding: 3px 8px; }
    .wk-canvas-wrap { min-height: 250px; height: 42vh; max-height: 360px; }
    .wk-canvas-hint { display: none; }
    .wk-tune-bar { padding: 8px 10px; gap: 9px; font-size: 11.5px; }
    .wk-slider-item { flex: 1 1 100%; justify-content: space-between; min-height: 36px; }
    .wk-slider-item input[type="range"] { flex: 1; width: auto; max-width: 175px; min-height: 28px; }
    .wk-toggle { min-height: 40px; padding: 6px 11px; font-size: 12px; }
    .wk-dock { padding: 8px 10px 12px; max-height: none; }
    .wk-term { height: 150px; font-size: 10.5px; }
    .wk-check-list { gap: 8px; }
    .wk-check-item { padding: 10px 11px; gap: 10px; border-radius: 9px; }
    .wk-check-item input[type="checkbox"] { width: 22px; height: 22px; margin-top: 2px; }
    .wk-check-label { font-size: 12.5px; line-height: 1.48; }
    .wk-step-actions { gap: 8px; margin-top: 6px; }
    .wk-mini-btn {
      min-height: 42px;
      padding: 8px 14px;
      font-size: 12.5px;
      border-radius: 8px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    #wkGuideReset { min-height: 36px; padding: 4px 11px; font-size: 12px; }
  }
  .wk-guide-prog {
    font-family: var(--font-mono);
    font-size: 11px;
    padding: 2px 8px;
    border-radius: 999px;
    background: #e0f2fe;
    border: 1px solid #38bdf8;
    color: #0369a1;
  }
  .wk-guide-list {
    margin: 0;
    padding-left: 16px;
  }
  .wk-guide-list li { margin-bottom: 4px; }
  .wk-guide-list strong { color: #0f172a; }
  .wk-guide-warn {
    padding: 7px 9px;
    background: #fef2f2;
    border: 1px solid #fecaca;
    border-left: 3px solid #dc2626;
    border-radius: 6px;
    font-size: 11px;
    color: #991b1b;
  }
  .wk-check-list {
    display: flex;
    flex-direction: column;
    gap: 5px;
  }
  .wk-check-item {
    display: flex;
    align-items: flex-start;
    gap: 7px;
    padding: 6px 8px;
    border-radius: 7px;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    color: #1e293b;
    transition: border-color 0.15s, background 0.15s;
  }
  .wk-check-item:hover { border-color: #38bdf8; background: #f0f9ff; }
  .wk-check-item.done {
    background: #f0fdf4;
    border-color: #86efac;
    color: #14532d;
  }
  .wk-check-item input[type="checkbox"] {
    margin-top: 2px;
    accent-color: #16a34a;
    cursor: pointer;
    flex: 0 0 auto;
  }
  .wk-check-content {
    flex: 1 1 auto;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .wk-check-label { cursor: pointer; }
  .wk-check-item strong { color: #0f172a; }
  .wk-loc-tag {
    display: inline-block;
    font-size: 10px;
    font-weight: 700;
    padding: 0 5px;
    border-radius: 4px;
    background: #e2e8f0;
    color: #334155;
    margin: 0 2px;
  }
  .wk-step-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    margin-top: 2px;
  }
  .wk-mini-btn {
    padding: 2px 7px;
    font-size: 10.5px;
    font-weight: 700;
    border-radius: 5px;
    border: 1px solid #94a3b8;
    background: #ffffff;
    color: #0f172a;
    cursor: pointer;
  }
  .wk-mini-btn:hover { background: #e0f2fe; border-color: #0284c7; color: #0369a1; }
  .wk-mini-btn.demo { background: #0284c7; border-color: #0284c7; color: #ffffff; }
  .wk-mini-btn.demo:hover { background: #0369a1; }
  .wk-toggle:disabled,
  input[type="range"]:disabled {
    opacity: 0.38;
    cursor: not-allowed;
  }
  @keyframes wkSpotPulse {
    0%, 100% { box-shadow: 0 0 0 2px #facc15, 0 0 14px 4px rgba(250, 204, 21, 0.85); }
    50% { box-shadow: 0 0 0 4px #fef08a, 0 0 22px 8px rgba(250, 204, 21, 1); }
  }
  .wk-spotlight {
    position: relative;
    z-index: 20;
    outline: 2px solid #facc15 !important;
    border-radius: 6px;
    animation: wkSpotPulse 0.65s ease-in-out infinite;
  }
"""

WOKWI_TAB_HTML = r"""
    <div class="stage-wokwi" id="stageWokwi">
      <div class="wk-topbar">
        <div class="wk-brand">
          <span class="wk-logo">WOKWi</span>
          <span>互動模擬器（ESP32-S3 置中）</span>
        </div>
        <div class="wk-sim-btns">
          <button type="button" class="wk-circle-btn green" id="wkBtnRestart" title="重啟模擬與開機自檢">⟳</button>
          <button type="button" class="wk-circle-btn" id="wkBtnStop" title="停止模擬">■</button>
          <button type="button" class="wk-circle-btn" id="wkBtnPause" title="暫停／繼續">❚❚</button>
          <button type="button" class="wk-toggle danger" id="wkPowerBtn">⚡ 模擬斷電</button>
          <button type="button" class="wk-toggle" id="wkK1">K1 補水 OFF</button>
          <button type="button" class="wk-toggle" id="wkK2">K2 停循環 OFF</button>
        </div>
        <div class="wk-sim-btns">
          <button type="button" class="wk-toggle" id="wkZoomOut">－</button>
          <button type="button" class="wk-toggle" id="wkZoomFit">適配</button>
          <button type="button" class="wk-toggle" id="wkZoomIn">＋</button>
          <span class="wk-clock"><span id="wkClock">⏱ 00:00.000</span><span id="wkSpeed">100%</span></span>
        </div>
      </div>

      <div class="wk-canvas-wrap">
        <svg id="wkCanvasSvg" xmlns="http://www.w3.org/2000/svg"></svg>
        <div class="wk-canvas-hint">滾輪縮放 · 右鍵／中鍵平移 · 點擊開關互動 · 雙擊重置</div>
      </div>

      <div class="wk-tune-bar">
        <div class="wk-slider-item" id="wkPhWrap"><span>pH 原始 (0–5V)</span><input type="range" id="wkPh" min="0" max="500" value="323"><span class="val" id="wkPhVal">3.23V</span></div>
        <div class="wk-slider-item" id="wkTdsWrap"><span>TDS (0–2.3V)</span><input type="range" id="wkTds" min="0" max="230" value="113"><span class="val" id="wkTdsVal">1.13V</span></div>
        <div class="wk-slider-item" id="wkDistWrap"><span>A02YYUW 水位</span><input type="range" id="wkDist" min="5" max="150" value="42"><span class="val" id="wkDistVal">42cm</span></div>
        <div class="wk-slider-item" style="margin-left:auto">
          <button type="button" class="wk-toggle on" id="wkFuse24">24V Fuse</button>
          <button type="button" class="wk-toggle on" id="wkFuse12">12V Fuse</button>
          <button type="button" class="wk-toggle on" id="wkEstop">LA38 正常</button>
        </div>
      </div>

      <div class="wk-dock">
        <div class="wk-dock-head">
          <div class="wk-badges">
            <span class="wk-badge" id="wkB_psram">✅ GPIO35-37 已禁用</span>
            <span class="wk-badge" id="wkB_no">✅ 補水 NO1 = OFF</span>
            <span class="wk-badge" id="wkB_nc">✅ 循環 NC2 = ON</span>
            <span class="wk-badge" id="wkB_i2c">✅ I²C 0x48 / 0x68</span>
            <span class="wk-badge" id="wkB_ow">✅ DS18B20 IO13</span>
            <span class="wk-badge" id="wkB_ph">✅ pH 分壓 = 1.62V</span>
          </div>
          <div>
            <button type="button" class="wk-toggle" id="wkRerunBtn">重跑開機自檢</button>
            <button type="button" class="wk-toggle" id="wkClearBtn">清除</button>
          </div>
        </div>
        <div class="wk-term" id="wkTerm"></div>
        <div class="wk-cli-note">
          <span>離線互動模擬（與 <code>wokwi/diagram.json</code> 同源）。</span>
          <details class="wk-cli-details">
            <summary>進階：本機 CLI 指令 ▾</summary>
            <code>%USERPROFILE%\.wokwi\bin\wokwi-cli.exe wokwi --scenario test_scenario.yaml --timeout 15000</code>
          </details>
        </div>
      </div>
    </div>
"""

WOKWI_SIDEBAR_HTML = r"""
    <div class="side-wokwi-panel" id="sideWokwiPanel">
      <section class="panel">
        <div class="panel-title">
          <span>✅ 模擬重點（5 項）</span>
          <span style="font-size:10.5px;color:#0f6b7a;font-family:var(--font-mono)">快覽</span>
        </div>
        <div class="wk-guide-body">
          <ul class="wk-guide-list">
            <li><strong>腳位安全：</strong>避開 <code>GPIO35–37</code> 與 I²C 位址衝突。</li>
            <li><strong>水泵極性：</strong>補水 <code>NO1</code>（斷電停）、循環 <code>NC2</code>（斷電轉）。</li>
            <li><strong>保護連動：</strong>測試 <code>24V/12V Fuse</code> 與 <code>LA38</code> 急停。</li>
            <li><strong>pH 分壓：</strong>確認原始 0–5V 降壓後 ≤ <code>2.50V</code>。</li>
            <li><strong>水位感測：</strong>拖曳滑桿確認終端機數值即時更新。</li>
          </ul>
          <div class="wk-guide-warn">
            ⚠️ <strong>仍須實機量電：</strong>市電 RCD、防水滴水彎、二極管方向及 RS485 極性，請依 <strong>「4. 安全核對」</strong> 實測。
          </div>
        </div>
      </section>

      <section class="panel">
        <div class="panel-title">
          <span>🧪 建議測試步驟</span>
          <div style="display:flex;align-items:center;gap:6px">
            <span class="wk-guide-prog" id="wkGuideProg">0 / 8 已檢查</span>
            <button type="button" id="wkGuideReset" style="padding:2px 7px;font-size:11px">重設</button>
          </div>
        </div>
        <div class="wk-guide-body">
          <div class="wk-check-list" id="wkCheckList">
            <div class="wk-check-item"><input type="checkbox" id="wkChk1" data-wk-chk="1"><div class="wk-check-content"><label class="wk-check-label" for="wkChk1"><strong>1. 開機自檢：</strong>按「⟳」確認 6 枚徽章全綠。</label><div class="wk-step-actions"><button type="button" class="wk-mini-btn" data-wk-find="wkBtnRestart">找按鈕</button><button type="button" class="wk-mini-btn demo" data-wk-demo="1">▶ 示範</button></div></div></div>
            <div class="wk-check-item"><input type="checkbox" id="wkChk2" data-wk-chk="2"><div class="wk-check-content"><label class="wk-check-label" for="wkChk2"><strong>2. 補水泵 (K1)：</strong>切 ON 確認亮燈，再切回 OFF。</label><div class="wk-step-actions"><button type="button" class="wk-mini-btn" data-wk-find="wkK1">找按鈕</button><button type="button" class="wk-mini-btn demo" data-wk-demo="2">▶ 示範</button></div></div></div>
            <div class="wk-check-item"><input type="checkbox" id="wkChk3" data-wk-chk="3"><div class="wk-check-content"><label class="wk-check-label" for="wkChk3"><strong>3. 循環泵 (K2)：</strong>切 ON 確認滅燈，再切回 OFF 續轉。</label><div class="wk-step-actions"><button type="button" class="wk-mini-btn" data-wk-find="wkK2">找按鈕</button><button type="button" class="wk-mini-btn demo" data-wk-demo="3">▶ 示範</button></div></div></div>
            <div class="wk-check-item"><input type="checkbox" id="wkChk4" data-wk-chk="4"><div class="wk-check-content"><label class="wk-check-label" for="wkChk4"><strong>4. 斷電保護：</strong>開 K1/K2 後按「模擬斷電」→ NO1 停、NC2 轉。</label><div class="wk-step-actions"><button type="button" class="wk-mini-btn" data-wk-find="wkK1,wkK2,wkPowerBtn">找按鈕</button><button type="button" class="wk-mini-btn demo" data-wk-demo="4">▶ 示範</button></div></div></div>
            <div class="wk-check-item"><input type="checkbox" id="wkChk5" data-wk-chk="5"><div class="wk-check-content"><label class="wk-check-label" for="wkChk5"><strong>5. 保險絲／急停：</strong>點 24V/12V Fuse 與 LA38 觀察斷路。</label><div class="wk-step-actions"><button type="button" class="wk-mini-btn" data-wk-find="wkFuse24,wkFuse12,wkEstop">找按鈕</button><button type="button" class="wk-mini-btn demo" data-wk-demo="5">▶ 示範</button></div></div></div>
            <div class="wk-check-item"><input type="checkbox" id="wkChk6" data-wk-chk="6"><div class="wk-check-content"><label class="wk-check-label" for="wkChk6"><strong>6. pH 分壓：</strong>拖至 <code>5.00V</code>，確認輸出 ≤ <code>2.50V</code>。</label><div class="wk-step-actions"><button type="button" class="wk-mini-btn" data-wk-find="wkPhWrap,wkB_ph">找滑桿</button><button type="button" class="wk-mini-btn demo" data-wk-demo="6">▶ 示範</button></div></div></div>
            <div class="wk-check-item"><input type="checkbox" id="wkChk7" data-wk-chk="7"><div class="wk-check-content"><label class="wk-check-label" for="wkChk7"><strong>7. TDS／水位：</strong>拖曳滑桿確認終端機數值即時更新。</label><div class="wk-step-actions"><button type="button" class="wk-mini-btn" data-wk-find="wkTdsWrap,wkDistWrap">找滑桿</button><button type="button" class="wk-mini-btn demo" data-wk-demo="7">▶ 示範</button></div></div></div>
            <div class="wk-check-item"><input type="checkbox" id="wkChk8" data-wk-chk="8"><div class="wk-check-content"><label class="wk-check-label" for="wkChk8"><strong>8. 進階 CLI（選用）：</strong>本機執行 <code>wokwi-cli.exe</code> 驗證。</label><div class="wk-step-actions"><button type="button" class="wk-mini-btn" id="wkCopyCliBtn">📋 複製指令</button></div></div></div>
          </div>
        </div>
      </section>
    </div>
"""

WOKWI_TAB_JS = r"""
(function setupWokwiTab() {
  const svg = document.getElementById("wkCanvasSvg");
  const term = document.getElementById("wkTerm");
  if (!svg || !term) return;

  const diag = DATA.wokwi_diagram || { parts: [], connections: [] };
  const NS = "http://www.w3.org/2000/svg";
  const el = (tag, attrs = {}, parent = null) => {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (parent) parent.appendChild(n);
    return n;
  };

  const st = {
    running: true,
    paused: false,
    elapsedMs: 0,
    espPower: true,
    fuse24: true,
    light1: true,
    light2: true,
    fuse12: true,
    estopOk: true,
    k1Cmd: false,
    k2Stop: false,
    phRaw: 3.23,
    tdsV: 1.13,
    distCm: 42,
    zoom: 1.0,
  };

  const BASE_VB = { x: -690, y: -102, w: 1418, h: 716 };
  let vb = { ...BASE_VB };
  function applyViewBox() {
    st.zoom = +(BASE_VB.w / vb.w).toFixed(3);
    svg.setAttribute("viewBox", `${vb.x.toFixed(1)} ${vb.y.toFixed(1)} ${vb.w.toFixed(1)} ${vb.h.toFixed(1)}`);
  }
  function resetViewBox() {
    vb = { ...BASE_VB };
    applyViewBox();
  }
  function zoomAtClient(factor, clientX, clientY) {
    const rect = svg.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const fx = (clientX - rect.left) / rect.width;
    const fy = (clientY - rect.top) / rect.height;
    const worldX = vb.x + fx * vb.w;
    const worldY = vb.y + fy * vb.h;
    const nw = Math.min(BASE_VB.w * 2.2, Math.max(BASE_VB.w / 3.5, vb.w / factor));
    const nh = nw * (BASE_VB.h / BASE_VB.w);
    vb.x = worldX - fx * nw;
    vb.y = worldY - fy * nh;
    vb.w = nw;
    vb.h = nh;
    applyViewBox();
  }
  applyViewBox();

  // CAD mouse controls (matching Tab 1 2D schematic & Tab 2 3D viewer)
  let wkPan = null;
  svg.addEventListener("contextmenu", e => e.preventDefault());
  svg.addEventListener("auxclick", e => { if (e.button === 1) e.preventDefault(); });
  svg.addEventListener("wheel", e => {
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.15 : 1 / 1.15;
    zoomAtClient(factor, e.clientX, e.clientY);
  }, { passive: false });
  svg.addEventListener("pointerdown", e => {
    if (e.button === 1 || e.button === 2) {
      e.preventDefault();
      wkPan = { x: e.clientX, y: e.clientY, vx: vb.x, vy: vb.y };
      svg.style.cursor = "grabbing";
      svg.setPointerCapture?.(e.pointerId);
    }
  });
  svg.addEventListener("pointermove", e => {
    if (!wkPan) return;
    const rect = svg.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    vb.x = wkPan.vx - (e.clientX - wkPan.x) * (vb.w / rect.width);
    vb.y = wkPan.vy - (e.clientY - wkPan.y) * (vb.h / rect.height);
    applyViewBox();
  });
  const endWkPan = () => { wkPan = null; svg.style.cursor = ""; };
  svg.addEventListener("pointerup", endWkPan);
  svg.addEventListener("pointercancel", endWkPan);
  svg.addEventListener("dblclick", e => {
    if (e.target.closest(".wk-part-interactive")) return;
    resetViewBox();
  });

  function partPinXY(part, pin) {
    const t = part.type, x = Number(part.left), y = Number(part.top);
    if (t === "board-esp32-s3-devkitc-1") {
      const L = ["3V3.1","3V3.2","RST","4","5","6","7","15","16","17","18","8","3","46","9","10","11","12","13","14","5V","GND.2"];
      const R = ["GND.1","TX","RX","1","2","42","41","40","39","38","37","36","35","0","45","48","47","21","20","19","GND.3","GND.4"];
      if (L.includes(pin)) return [x, y + 18 + L.indexOf(pin) * 9.5];
      if (R.includes(pin)) return [x + 106, y + 18 + R.indexOf(pin) * 9.5];
    } else if (t === "wokwi-hc-sr04") {
      const m = { VCC:[60,82], TRIG:[70,82], ECHO:[80,82], GND:[90,82] };
      if (m[pin]) return [x + m[pin][0], y + m[pin][1]];
    } else if (t === "wokwi-ds1307") {
      const m = { GND:[0,20], "5V":[0,30], SDA:[0,40], SCL:[0,50] };
      if (m[pin]) return [x + m[pin][0], y + m[pin][1]];
    } else if (t === "wokwi-ds18b20") {
      const m = { GND:[6,42], DQ:[16,42], VCC:[26,42] };
      if (m[pin]) return [x + m[pin][0], y + m[pin][1]];
    } else if (t === "wokwi-potentiometer") {
      const m = { GND:[24,86], SIG:[39,86], VCC:[54,86] };
      if (m[pin]) return [x + m[pin][0], y + m[pin][1]];
    } else if (t === "wokwi-relay-module") {
      const m = { VCC:[0,14], GND:[0,30], IN:[0,46], NC:[124,14], COM:[124,30], NO:[124,46] };
      if (m[pin]) return [x + m[pin][0], y + m[pin][1]];
    } else if (t === "wokwi-slide-switch") {
      const m = { "1":[12,36], "2":[23,36], "3":[34,36] };
      if (m[pin]) return [x + m[pin][0], y + m[pin][1]];
    } else if (t === "wokwi-resistor") {
      const m = { "1":[0,9], "2":[58,9] };
      if (m[pin]) return [x + m[pin][0], y + m[pin][1]];
    } else if (t === "wokwi-led") {
      const m = { A:[15,52], C:[25,52] };
      if (m[pin]) return [x + m[pin][0], y + m[pin][1]];
    }
    return [x, y];
  }

  function buildPolyline(p0, p1, steps) {
    const pts = [p0.slice()];
    let cx = p0[0], cy = p0[1];
    for (const s of (steps || [])) {
      const m = /^([hv])(-?\d+(?:\.\d+)?)$/.exec(String(s));
      if (!m) continue;
      if (m[1] === "h") cx += Number(m[2]);
      else cy += Number(m[2]);
      pts.push([cx, cy]);
    }
    if (Math.abs(cx - p1[0]) > 0.5 && Math.abs(cy - p1[1]) > 0.5) pts.push([p1[0], cy]);
    pts.push(p1.slice());
    return pts;
  }

  const ledColorMap = {
    purple: ["#c084fc", "#7e22ce"],
    yellow: ["#fde047", "#ca8a04"],
    white:  ["#f8fafc", "#cbd5e1"],
    green:  ["#4ade80", "#16a34a"],
    blue:   ["#2563eb", "#1e3a8a"],
  };

  function wireHex(c) {
    if (!c) return "#94a3b8";
    if (c === "black") return "#0f172a";
    if (c === "red") return "#ef4444";
    if (c === "orange") return "#f97316";
    if (c === "blue") return "#3b82f6";
    if (c === "green") return "#22c55e";
    if (c === "teal") return "#14b8a6";
    if (c === "purple") return "#a855f7";
    if (c === "cyan") return "#06b6d4";
    if (c === "gold") return "#eab308";
    if (c === "brown") return "#a16207";
    return c;
  }

  const pmap = {};
  (diag.parts || []).forEach(p => { pmap[p.id] = p; });

  // Prepare defs (glow filter) & layers
  const defs = el("defs", {}, svg);
  const fGlow = el("filter", { id: "wkLedGlow", x: "-80%", y: "-80%", width: "260%", height: "260%" }, defs);
  el("feGaussianBlur", { stdDeviation: "4.5", result: "b" }, fGlow);
  const fm = el("feMerge", {}, fGlow);
  el("feMergeNode", { in: "b" }, fm);
  el("feMergeNode", { in: "SourceGraphic" }, fm);

  const wireLayer = el("g", { id: "wkWireLayer" }, svg);
  const partLayer = el("g", { id: "wkPartLayer" }, svg);
  const textLayer = el("g", { id: "wkTextLayer" }, svg);

  // Render exact orthogonal wires from diagram.json
  let wiresRendered = 0;
  (diag.connections || []).forEach(c => {
    const [src, dst, color, steps] = c;
    if (!src || !dst || src.startsWith("$") || dst.startsWith("$")) return;
    const [sc, sp] = src.split(":");
    const [dc, dp] = dst.split(":");
    if (!pmap[sc] || !pmap[dc]) return;
    wiresRendered++;
    const pts = buildPolyline(partPinXY(pmap[sc], sp), partPinXY(pmap[dc], dp), steps);
    const d = pts.map((p, i) => `${i === 0 ? "M" : "L"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ");
    if (color === "black") {
      el("path", { d, fill: "none", stroke: "#475569", "stroke-width": 4.2, "stroke-linejoin": "round" }, wireLayer);
    }
    el("path", { d, fill: "none", stroke: wireHex(color), "stroke-width": 2.4, "stroke-linejoin": "round", "stroke-linecap": "round" }, wireLayer);
  });

  // Render interactive Wokwi hardware parts
  const refs = { leds: {}, switches: {}, relays: {}, pots: {}, espPwr: null, espRun: null, distText: null };
  let partsRendered = 0;

  function toggleSwitchById(id) {
    if (id === "sw_fuse_24v") st.fuse24 = !st.fuse24;
    else if (id === "sw_fuse_12v") st.fuse12 = !st.fuse12;
    else if (id === "sw_light1_sim") st.light1 = !st.light1;
    else if (id === "sw_light2_sim") st.light2 = !st.light2;
    else if (id === "estop_sw") st.estopOk = !st.estopOk;
    else return;
    updateSim(`點擊畫布開關 ${id}`);
  }

  (diag.parts || []).forEach(p => {
    const x = Number(p.left), y = Number(p.top), t = p.type;
    if (t === "wokwi-text") {
      const txt = el("text", {
        x, y: y + 11, fill: p.id === "lbl_banner" ? "#e2e8f0" : "#cbd5e1",
        "font-size": p.id === "lbl_banner" ? 13 : 11,
        "font-weight": p.id === "lbl_banner" ? 700 : 600,
        "font-family": "var(--font-body)",
      }, textLayer);
      txt.textContent = p.attrs?.text || "";
      return;
    }
    partsRendered++;
    const g = el("g", { transform: `translate(${x},${y})` }, partLayer);

    if (t === "board-esp32-s3-devkitc-1") {
      el("rect", { x: 0, y: 0, width: 106, height: 232, rx: 5, fill: "#1f2937", stroke: "#64748b", "stroke-width": 1.4 }, g);
      // RF antenna + metallic shield
      el("rect", { x: 18, y: 6, width: 70, height: 22, rx: 2, fill: "#111827" }, g);
      el("path", { d: "M28,22 v-10 h10 v10 h10 v-10 h10 v10 h10 v-10 h10", fill: "none", stroke: "#ca8a04", "stroke-width": 2 }, g);
      el("rect", { x: 16, y: 30, width: 74, height: 68, rx: 3, fill: "#cbd5e1", stroke: "#64748b" }, g);
      const stxt = el("text", { x: 53, y: 66, "text-anchor": "middle", fill: "#1e293b", "font-size": 8.2, "font-weight": 700, "font-family": "var(--font-mono)" }, g);
      stxt.textContent = "ESP32-S3";
      const stxt2 = el("text", { x: 53, y: 78, "text-anchor": "middle", fill: "#334155", "font-size": 7, "font-family": "var(--font-mono)" }, g);
      stxt2.textContent = "N16R8";
      // 2x22 gold pin headers
      for (let i = 0; i < 22; i++) {
        const py = 18 + i * 9.5;
        el("circle", { cx: 4, cy: py, r: 2.3, fill: "#fbbf24", stroke: "#111", "stroke-width": 0.6 }, g);
        el("circle", { cx: 102, cy: py, r: 2.3, fill: "#fbbf24", stroke: "#111", "stroke-width": 0.6 }, g);
      }
      // Boot/Reset buttons & Dual USB-C
      el("rect", { x: 24, y: 194, width: 14, height: 10, rx: 2, fill: "#94a3b8" }, g);
      el("rect", { x: 68, y: 194, width: 14, height: 10, rx: 2, fill: "#94a3b8" }, g);
      el("rect", { x: 18, y: 218, width: 22, height: 16, rx: 3, fill: "#94a3b8", stroke: "#334155" }, g);
      el("rect", { x: 66, y: 218, width: 22, height: 16, rx: 3, fill: "#94a3b8", stroke: "#334155" }, g);
      // PWR & RUN LEDs
      refs.espPwr = el("circle", { cx: 53, cy: 132, r: 4, fill: "#ef4444", filter: "url(#wkLedGlow)" }, g);
      refs.espRun = el("circle", { cx: 53, cy: 148, r: 3.5, fill: "#22c55e" }, g);
      const lb = el("text", { x: 53, y: 170, "text-anchor": "middle", fill: "#94a3b8", "font-size": 7.5, "font-family": "var(--font-mono)" }, g);
      lb.textContent = "PWR / RUN";
    } else if (t === "wokwi-relay-module") {
      el("rect", { x: 0, y: 0, width: 124, height: 62, rx: 4, fill: "#dc2626", stroke: "#fca5a5", "stroke-width": 1 }, g);
      el("rect", { x: 26, y: 10, width: 72, height: 42, rx: 3, fill: "#1d4ed8", stroke: "#93c5fd", "stroke-width": 0.9 }, g);
      const rl = el("text", { x: 62, y: 31, "text-anchor": "middle", fill: "#fff", "font-size": 9.5, "font-weight": 700 }, g);
      rl.textContent = "Relay";
      const sub = el("text", { x: 62, y: 42, "text-anchor": "middle", fill: "#bfdbfe", "font-size": 7.5, "font-family": "var(--font-mono)" }, g);
      sub.textContent = p.id === "relay_circ" ? "NC2" : "NO1";
      // Left pins + Right screw terminals
      [14, 30, 46].forEach((py, idx) => {
        el("circle", { cx: 4, cy: py, r: 2.5, fill: "#fbbf24" }, g);
        el("rect", { x: 108, y: py - 6, width: 14, height: 12, rx: 2, fill: "#0284c7", stroke: "#e0f2fe", "stroke-width": 0.6 }, g);
        const ll = el("text", { x: 10, y: py + 3, fill: "#fff", "font-size": 6.5, "font-family": "var(--font-mono)" }, g);
        ll.textContent = ["VCC","GND","IN"][idx];
      });
      const rLed = el("circle", { cx: 16, cy: 52, r: 3.5, fill: "#450a0a" }, g);
      refs.relays[p.id] = { led: rLed, stateText: sub };
    } else if (t === "wokwi-led") {
      const col = (p.attrs?.color) || "white";
      const [onC, offC] = ledColorMap[col] || ledColorMap.white;
      el("line", { x1: 15, y1: 36, x2: 15, y2: 52, stroke: "#cbd5e1", "stroke-width": 2.4 }, g);
      el("line", { x1: 25, y1: 36, x2: 25, y2: 52, stroke: "#cbd5e1", "stroke-width": 2.4 }, g);
      const dome = el("path", { d: "M9,36 v-12 a11,11 0 0,1 22,0 v12 z", fill: offC, stroke: "#e2e8f0", "stroke-width": 1.1 }, g);
      const glow = el("circle", { cx: 20, cy: 20, r: 10, fill: onC, opacity: 0, filter: "url(#wkLedGlow)" }, g);
      const lb = el("text", { x: 20, y: 65, "text-anchor": "middle", fill: "#e2e8f0", "font-size": 9 }, g);
      lb.textContent = p.attrs?.label || p.id;
      refs.leds[p.id] = { dome, glow, onC, offC };
    } else if (t === "wokwi-slide-switch") {
      g.classList.add("wk-part-interactive");
      g.addEventListener("click", () => toggleSwitchById(p.id));
      el("rect", { x: 0, y: 4, width: 46, height: 22, rx: 3, fill: "#64748b", stroke: "#cbd5e1", "stroke-width": 1 }, g);
      el("rect", { x: 8, y: 9, width: 30, height: 12, rx: 2, fill: "#1e293b" }, g);
      [12, 23, 34].forEach(px => el("line", { x1: px, y1: 26, x2: px, y2: 36, stroke: "#cbd5e1", "stroke-width": 2.5 }, g));
      const knob = el("rect", { x: 9, y: 2, width: 14, height: 18, rx: 2, fill: "#0f172a", stroke: "#e2e8f0", "stroke-width": 1.2 }, g);
      const badge = el("circle", { cx: 38, cy: 10, r: 3, fill: "#22c55e" }, g);
      refs.switches[p.id] = { knob, badge };
    } else if (t === "wokwi-resistor") {
      el("line", { x1: 0, y1: 9, x2: 12, y2: 9, stroke: "#cbd5e1", "stroke-width": 2 }, g);
      el("line", { x1: 46, y1: 9, x2: 58, y2: 9, stroke: "#cbd5e1", "stroke-width": 2 }, g);
      el("rect", { x: 12, y: 2, width: 34, height: 14, rx: 5, fill: "#d6b485", stroke: "#78350f", "stroke-width": 0.9 }, g);
      [[18,"#dc2626"],[24,"#dc2626"],[30,"#78350f"],[39,"#eab308"]].forEach(([bx, bc]) => {
        el("rect", { x: bx, y: 2.5, width: 3, height: 13, fill: bc }, g);
      });
    } else if (t === "wokwi-hc-sr04") {
      el("rect", { x: 0, y: 0, width: 152, height: 70, rx: 4, fill: "#1d4ed8", stroke: "#93c5fd", "stroke-width": 1.2 }, g);
      [38, 114].forEach(cx => {
        el("circle", { cx, cy: 34, r: 24, fill: "#e5e7eb", stroke: "#9ca3af", "stroke-width": 2 }, g);
        el("circle", { cx, cy: 34, r: 17, fill: "#334155", stroke: "#64748b", "stroke-width": 1.5 }, g);
      });
      [60, 70, 80, 90].forEach(px => el("line", { x1: px, y1: 70, x2: px, y2: 82, stroke: "#cbd5e1", "stroke-width": 2.4 }, g));
      const dt = el("text", { x: 76, y: 56, "text-anchor": "middle", fill: "#fde047", "font-size": 10, "font-weight": 700, "font-family": "var(--font-mono)" }, g);
      dt.textContent = "42cm";
      refs.distText = dt;
    } else if (t === "wokwi-ds18b20") {
      el("rect", { x: 4, y: 4, width: 24, height: 24, rx: 4, fill: "#111827", stroke: "#94a3b8", "stroke-width": 1 }, g);
      [6, 16, 26].forEach(px => el("line", { x1: px, y1: 28, x2: px, y2: 42, stroke: "#cbd5e1", "stroke-width": 2.2 }, g));
      const tt = el("text", { x: 16, y: 19, "text-anchor": "middle", fill: "#7dd3fc", "font-size": 6.8, "font-family": "var(--font-mono)" }, g);
      tt.textContent = "24.5";
    } else if (t === "wokwi-ds1307") {
      el("rect", { x: 0, y: 0, width: 102, height: 74, rx: 6, fill: "#1e40af", stroke: "#93c5fd", "stroke-width": 1.2 }, g);
      el("circle", { cx: 62, cy: 37, r: 22, fill: "#cbd5e1", stroke: "#64748b", "stroke-width": 2 }, g);
      const rt = el("text", { x: 62, y: 41, "text-anchor": "middle", fill: "#1e293b", "font-size": 8.5, "font-weight": 700, "font-family": "var(--font-mono)" }, g);
      rt.textContent = "RTC";
      [20, 30, 40, 50].forEach(py => el("circle", { cx: 5, cy: py, r: 2.3, fill: "#fbbf24" }, g));
    } else if (t === "wokwi-potentiometer") {
      el("rect", { x: 0, y: 0, width: 78, height: 74, rx: 5, fill: "#0284c7", stroke: "#bae6fd", "stroke-width": 1 }, g);
      el("circle", { cx: 39, cy: 36, r: 25, fill: "#cbd5e1", stroke: "#475569", "stroke-width": 2 }, g);
      const dial = el("g", { transform: "rotate(0 39 36)" }, g);
      el("line", { x1: 39, y1: 36, x2: 39, y2: 14, stroke: "#0f172a", "stroke-width": 4, "stroke-linecap": "round" }, dial);
      [24, 39, 54].forEach(px => el("line", { x1: px, y1: 74, x2: px, y2: 86, stroke: "#cbd5e1", "stroke-width": 2.4 }, g));
      const vt = el("text", { x: 39, y: 69, "text-anchor": "middle", fill: "#fef08a", "font-size": 9, "font-weight": 700, "font-family": "var(--font-mono)" }, g);
      vt.textContent = p.id === "pot_ph" ? "3.23V" : "1.13V";
      refs.pots[p.id] = { dial, vt };
    }
  });

  function ts() { return new Date().toTimeString().slice(0, 8); }
  function logLine(cls, text) {
    const div = document.createElement("div");
    div.className = cls;
    div.textContent = `[${ts()}] ${text}`;
    term.appendChild(div);
    while (term.children.length > 80) term.removeChild(term.firstChild);
    term.scrollTop = term.scrollHeight;
  }

  function updateSim(reason) {
    // Real hardware physics:
    // 1) 24V lighting has its own isolated 24V PSU (independent of ESP32 & 12V fuse).
    // 2) 12V main fuse feeds DDR-15G-5 -> 5V -> ESP32-S3 + all sensors + relay coils.
    const logicPower = st.espPower && st.fuse12;
    const bar1On = st.fuse24 && st.light1;
    const bar2On = st.fuse24 && st.light2;
    const ind24On = st.fuse24;
    const ind12On = st.fuse12;
    const topupOn = logicPower && st.k1Cmd && st.estopOk;
    const circOn = logicPower ? !st.k2Stop : true; // NC2 fail-safe (independent 24V pump PSU)
    const phDiv = st.phRaw / 2.0;

    const ledStates = {
      led_ind_24v_sim: ind24On,
      led_bar1_sim: bar1On,
      led_bar2_sim: bar2On,
      led_ind_12v_sim: ind12On,
      led_topup_no: topupOn,
      led_circ_nc: circOn,
    };
    for (const [id, on] of Object.entries(ledStates)) {
      const o = refs.leds[id];
      if (!o) continue;
      o.dome.setAttribute("fill", on ? o.onC : o.offC);
      o.glow.setAttribute("opacity", on ? "0.95" : "0");
    }

    const swStates = {
      sw_fuse_24v: st.fuse24,
      sw_fuse_12v: st.fuse12,
      sw_light1_sim: st.light1,
      sw_light2_sim: st.light2,
      estop_sw: st.estopOk,
    };
    for (const [id, on] of Object.entries(swStates)) {
      const o = refs.switches[id];
      if (!o) continue;
      o.knob.setAttribute("x", on ? "9" : "23");
      o.badge.setAttribute("fill", on ? "#22c55e" : "#ef4444");
    }

    if (refs.relays.relay_topup) {
      refs.relays.relay_topup.led.setAttribute("fill", topupOn ? "#22c55e" : "#450a0a");
      refs.relays.relay_topup.stateText.textContent = topupOn ? "NO1:ON" : "NO1:OFF";
    }
    if (refs.relays.relay_circ) {
      refs.relays.relay_circ.led.setAttribute("fill", circOn ? "#22c55e" : "#f59e0b");
      refs.relays.relay_circ.stateText.textContent = circOn ? "NC2:ON" : "NC2:OPEN";
    }
    if (refs.espPwr) refs.espPwr.setAttribute("fill", logicPower ? "#ef4444" : "#3f3f46");
    if (refs.espRun) refs.espRun.setAttribute("fill", (logicPower && st.running && !st.paused) ? "#22c55e" : "#3f3f46");
    if (refs.distText) refs.distText.textContent = logicPower ? `${st.distCm}cm` : "OFF";

    if (refs.pots.pot_ph) {
      const ang = -135 + (st.phRaw / 5.0) * 270;
      refs.pots.pot_ph.dial.setAttribute("transform", `rotate(${ang.toFixed(1)} 39 36)`);
      refs.pots.pot_ph.vt.textContent = logicPower ? `${st.phRaw.toFixed(2)}V` : "OFF";
    }
    if (refs.pots.pot_tds) {
      const ang = -135 + (st.tdsV / 2.3) * 270;
      refs.pots.pot_tds.dial.setAttribute("transform", `rotate(${ang.toFixed(1)} 39 36)`);
      refs.pots.pot_tds.vt.textContent = logicPower ? `${st.tdsV.toFixed(2)}V` : "OFF";
    }

    document.getElementById("wkPhVal").textContent = logicPower ? (st.phRaw.toFixed(2) + "V") : "OFF";
    document.getElementById("wkTdsVal").textContent = logicPower ? (st.tdsV.toFixed(2) + "V") : "OFF";
    document.getElementById("wkDistVal").textContent = logicPower ? (st.distCm + "cm") : "OFF";

    const noPwrTip = logicPower ? "" : "12V 已熔斷或 ESP32 已斷電，邏輯與感測器無供電";
    ["wkK1", "wkK2", "wkPh", "wkTds", "wkDist"].forEach(id => {
      const elCtrl = document.getElementById(id);
      if (!elCtrl) return;
      elCtrl.disabled = !logicPower;
      elCtrl.title = noPwrTip;
    });

    const bNo = document.getElementById("wkB_no");
    const bNc = document.getElementById("wkB_nc");
    const bI2c = document.getElementById("wkB_i2c");
    const bOw = document.getElementById("wkB_ow");
    const bPh = document.getElementById("wkB_ph");
    bNo.textContent = `補水 NO1 = ${topupOn ? "ON" : "OFF"}`;
    bNo.classList.toggle("warn", topupOn && !logicPower);
    bNc.textContent = `循環 NC2 = ${circOn ? "ON" : "OFF"}`;
    bNc.classList.toggle("warn", !circOn);
    if (bI2c) {
      bI2c.textContent = logicPower ? "✅ I²C 0x48 / 0x68" : "⚡ I²C 斷電";
      bI2c.classList.toggle("warn", !logicPower);
    }
    if (bOw) {
      bOw.textContent = logicPower ? "✅ DS18B20 IO13" : "⚡ Sensor 斷電";
      bOw.classList.toggle("warn", !logicPower);
    }
    bPh.textContent = logicPower ? `pH 分壓 = ${phDiv.toFixed(2)}V` : "⚡ pH 分壓 = OFF";
    bPh.classList.toggle("warn", !logicPower || phDiv > 3.3);

    const syncBtn = (id, on, onTxt, offTxt) => {
      const b = document.getElementById(id);
      if (!b) return;
      b.classList.toggle("on", on);
      b.textContent = on ? onTxt : offTxt;
    };
    syncBtn("wkFuse24", st.fuse24, "24V Fuse ON", "24V 熔斷");
    syncBtn("wkFuse12", st.fuse12, "12V Fuse ON", "12V 熔斷");
    syncBtn("wkEstop", st.estopOk, "LA38 正常", "LA38 急停");
    syncBtn("wkK1", logicPower && st.k1Cmd, "K1 補水 ON", logicPower ? "K1 補水 OFF" : "K1 無電 (OFF)");
    syncBtn("wkK2", logicPower && st.k2Stop, "K2 停循環 ON", logicPower ? "K2 停循環 OFF" : "K2 無電 (NC2 轉)");

    if (reason) {
      const sensStr = logicPower
        ? `pH分壓=${phDiv.toFixed(2)}V | TDS=${st.tdsV.toFixed(2)}V | 水位=${st.distCm}cm`
        : "ESP32/Sensor=OFF(無供電)";
      logLine(!logicPower ? "t-warn" : (phDiv > 3.3 ? "t-err" : "t-live"),
        `[LIVE] ${reason} | 24V=${ind24On ? "OK" : "OFF"} | 12V=${ind12On ? "OK" : "OFF"} | 補水(NO1)=${topupOn ? "ON" : "OFF"} | 循環(NC2)=${circOn ? "ON" : "OFF"} | ${sensStr}`);
    }
  }

  function runBoot() {
    logLine("t-dim", "────────────────────────────────────────────────────────────────");
    logLine("t-pass", `[BOOT] Pearl Tank ESP32-S3 Fail-Safe Self-Test (SHA: ${DATA.sha256})`);
    logLine("t-pass", "[PASS] GPIO35/36/37 (PSRAM) 已鎖定禁用 ｜ IO21→NO1(補水停) ｜ IO38→NC2(循環轉)");
    logLine("t-pass", `[PASS] I²C (IO8/9)=0x48,0x68 ｜ DS18B20=IO13 ｜ 超聲波=IO5/6 ｜ pH分壓=${(st.phRaw/2).toFixed(2)}V`);
    logLine("t-dim", "────────────────────────────────────────────────────────────────");
  }

  document.getElementById("wkBtnRestart").addEventListener("click", () => {
    st.running = true; st.paused = false; st.elapsedMs = 0; st.espPower = true;
    document.getElementById("wkPowerBtn").classList.remove("on");
    document.getElementById("wkPowerBtn").textContent = "⚡ 模擬斷電";
    runBoot(); updateSim("重啟模擬");
  });
  document.getElementById("wkBtnStop").addEventListener("click", () => {
    st.running = false; st.paused = false;
    document.getElementById("wkSpeed").textContent = "0%";
    updateSim("已停止模擬");
  });
  document.getElementById("wkBtnPause").addEventListener("click", () => {
    if (!st.running) return;
    st.paused = !st.paused;
    document.getElementById("wkSpeed").textContent = st.paused ? "PAUSED" : "100%";
    updateSim(st.paused ? "已暫停" : "繼續模擬");
  });
  document.getElementById("wkPowerBtn").addEventListener("click", ev => {
    st.espPower = !st.espPower;
    ev.currentTarget.classList.toggle("on", !st.espPower);
    ev.currentTarget.textContent = st.espPower ? "⚡ 模擬斷電" : "🔌 恢復 ESP32 供電";
    if (!st.espPower) logLine("t-warn", "[FAIL-SAFE] ESP32 已斷電！驗證：補水泵(NO1)=立即停泵、循環泵(NC2)=照常運轉！");
    updateSim(st.espPower ? "恢復供電" : "斷電測試");
  });
  document.getElementById("wkFuse24").addEventListener("click", () => { st.fuse24 = !st.fuse24; updateSim("切換 24V Fuse"); });
  document.getElementById("wkFuse12").addEventListener("click", () => {
    st.fuse12 = !st.fuse12;
    if (!st.fuse12) {
      logLine("t-warn", "[FAIL-SAFE] 12V 主保險絲熔斷！DDR-15G-5 失電 → ESP32 與全部 Sensor 斷電，補水(NO1)=強制停泵、循環(NC2)=照常運轉！");
    } else {
      logLine("t-pass", "[POWER] 12V 主保險絲已恢復 → DDR-15G-5 輸出 5V，ESP32 與感測器重新供電。");
    }
    updateSim("切換 12V Fuse");
  });
  document.getElementById("wkEstop").addEventListener("click", () => { st.estopOk = !st.estopOk; updateSim("切換 LA38 急停"); });
  document.getElementById("wkK1").addEventListener("click", () => {
    if (!st.espPower || !st.fuse12) return;
    st.k1Cmd = !st.k1Cmd; updateSim("切換 GPIO21 (K1)");
  });
  document.getElementById("wkK2").addEventListener("click", () => {
    if (!st.espPower || !st.fuse12) return;
    st.k2Stop = !st.k2Stop; updateSim("切換 GPIO38 (K2)");
  });
  document.getElementById("wkPh").addEventListener("input", e => { st.phRaw = e.target.value / 100; updateSim("pH 電位調整"); });
  document.getElementById("wkTds").addEventListener("input", e => { st.tdsV = e.target.value / 100; updateSim("TDS 電位調整"); });
  document.getElementById("wkDist").addEventListener("input", e => { st.distCm = Number(e.target.value); updateSim("水位距離調整"); });
  document.getElementById("wkRerunBtn").addEventListener("click", runBoot);
  document.getElementById("wkClearBtn").addEventListener("click", () => { term.innerHTML = ""; });
  document.getElementById("wkZoomIn").addEventListener("click", () => {
    const r = svg.getBoundingClientRect();
    zoomAtClient(1.2, r.left + r.width / 2, r.top + r.height / 2);
  });
  document.getElementById("wkZoomOut").addEventListener("click", () => {
    const r = svg.getBoundingClientRect();
    zoomAtClient(1 / 1.2, r.left + r.width / 2, r.top + r.height / 2);
  });
  document.getElementById("wkZoomFit").addEventListener("click", resetViewBox);

  let lastTick = performance.now();
  setInterval(() => {
    const now = performance.now();
    const dt = now - lastTick;
    lastTick = now;
    if (st.running && !st.paused && activeViewTab === "wokwi") {
      st.elapsedMs += dt;
      const totalSec = Math.floor(st.elapsedMs / 1000);
      const mm = String(Math.floor(totalSec / 60)).padStart(2, "0");
      const ss = String(totalSec % 60).padStart(2, "0");
      const ms = String(Math.floor(st.elapsedMs % 1000)).padStart(3, "0");
      document.getElementById("wkClock").textContent = `⏱ ${mm}:${ss}.${ms}`;
    }
  }, 83);

  // Interactive Step-by-Step Verification Checklist + Spotlight + One-Click Demo
  const chkInputs = Array.from(document.querySelectorAll('#wkCheckList input[type="checkbox"]'));
  const progEl = document.getElementById("wkGuideProg");
  const updateChecklistUI = () => {
    let done = 0;
    chkInputs.forEach(inp => {
      if (inp.checked) done += 1;
      inp.closest(".wk-check-item")?.classList.toggle("done", inp.checked);
    });
    if (progEl) progEl.textContent = `${done} / ${chkInputs.length} 已檢查`;
  };
  chkInputs.forEach(inp => inp.addEventListener("change", updateChecklistUI));
  document.getElementById("wkGuideReset")?.addEventListener("click", () => {
    chkInputs.forEach(inp => { inp.checked = false; });
    updateChecklistUI();
  });
  updateChecklistUI();

  let spotTimer = null;
  let demoTimers = [];
  const clearDemoTimers = () => { demoTimers.forEach(t => clearTimeout(t)); demoTimers = []; };
  const spotlightIds = (ids) => {
    document.querySelectorAll(".wk-spotlight").forEach(el => el.classList.remove("wk-spotlight"));
    if (spotTimer) clearTimeout(spotTimer);
    ids.forEach(id => {
      const node = document.getElementById(id.trim());
      if (node) node.classList.add("wk-spotlight");
    });
    spotTimer = setTimeout(() => {
      document.querySelectorAll(".wk-spotlight").forEach(el => el.classList.remove("wk-spotlight"));
    }, 2800);
  };
  const restorePowerReady = () => {
    st.running = true; st.paused = false; st.espPower = true;
    st.fuse24 = true; st.fuse12 = true; st.estopOk = true;
    const pb = document.getElementById("wkPowerBtn");
    if (pb) { pb.classList.remove("on"); pb.textContent = "⚡ 模擬斷電"; }
  };

  document.querySelectorAll("[data-wk-find]").forEach(btn => {
    btn.addEventListener("click", () => {
      const ids = (btn.getAttribute("data-wk-find") || "").split(",").filter(Boolean);
      spotlightIds(ids);
    });
  });

  document.querySelectorAll("[data-wk-demo]").forEach(btn => {
    btn.addEventListener("click", () => {
      clearDemoTimers();
      const step = btn.getAttribute("data-wk-demo");
      if (step === "1") {
        restorePowerReady(); st.k1Cmd = false; st.k2Stop = false; st.elapsedMs = 0;
        spotlightIds(["wkBtnRestart"]);
        runBoot(); updateSim("示範 Step 1：開機自檢");
      } else if (step === "2") {
        restorePowerReady(); st.k1Cmd = true;
        spotlightIds(["wkK1", "wkB_no"]);
        updateSim("示範 Step 2：開啟 K1 補水 (NO1=ON)");
        demoTimers.push(setTimeout(() => {
          st.k1Cmd = false; updateSim("示範 Step 2：關閉 K1 補水 (NO1=OFF)");
        }, 1600));
      } else if (step === "3") {
        restorePowerReady(); st.k2Stop = true;
        spotlightIds(["wkK2", "wkB_nc"]);
        updateSim("示範 Step 3：開啟 K2 暫停循環 (NC2=OFF)");
        demoTimers.push(setTimeout(() => {
          st.k2Stop = false; updateSim("示範 Step 3：關閉 K2 恢復循環 (NC2=ON)");
        }, 1600));
      } else if (step === "4") {
        restorePowerReady(); st.k1Cmd = true; st.k2Stop = true;
        spotlightIds(["wkK1", "wkK2", "wkPowerBtn"]);
        updateSim("示範 Step 4：先開 K1+K2，1 秒後模擬斷電...");
        demoTimers.push(setTimeout(() => {
          st.espPower = false;
          const pb = document.getElementById("wkPowerBtn");
          if (pb) { pb.classList.add("on"); pb.textContent = "🔌 恢復 ESP32 供電"; }
          spotlightIds(["wkPowerBtn", "wkB_no", "wkB_nc"]);
          logLine("t-warn", "[FAIL-SAFE] ESP32 已斷電！驗證：補水泵(NO1)=立即停泵、循環泵(NC2)=照常運轉！");
          updateSim("示範 Step 4：斷電 Fail-Safe 驗證完成");
        }, 1100));
      } else if (step === "5") {
        restorePowerReady(); st.k1Cmd = true; st.fuse12 = false;
        spotlightIds(["wkFuse12", "wkB_no", "wkB_nc", "wkB_ph"]);
        logLine("t-warn", "[FAIL-SAFE] 示範 12V 主保險絲熔斷 → ESP32 與全部 Sensor 斷電，NO1 強制停泵、NC2 照常運轉！");
        updateSim("示範 Step 5：12V 熔斷測試（2.2 秒後自動復位）");
        demoTimers.push(setTimeout(() => {
          st.fuse12 = true; st.k1Cmd = false;
          logLine("t-pass", "[POWER] 12V 保險絲已自動復位，ESP32 與感測器恢復供電。");
          updateSim("示範 Step 5：12V 復位完成");
        }, 2200));
      } else if (step === "6") {
        restorePowerReady(); st.phRaw = 5.0;
        const phSlider = document.getElementById("wkPh");
        if (phSlider) phSlider.value = "500";
        spotlightIds(["wkPhWrap", "wkB_ph"]);
        updateSim("示範 Step 6：pH 原始拉滿 5.00V → 分壓 2.50V (≤3.3V)");
      } else if (step === "7") {
        restorePowerReady(); st.tdsV = 1.85; st.distCm = 28;
        const tdsSlider = document.getElementById("wkTds");
        const distSlider = document.getElementById("wkDist");
        if (tdsSlider) tdsSlider.value = "185";
        if (distSlider) distSlider.value = "28";
        spotlightIds(["wkTdsWrap", "wkDistWrap"]);
        updateSim("示範 Step 7：調整 TDS=1.85V 與水位=28cm");
      }
    });
  });

  document.getElementById("wkCopyCliBtn")?.addEventListener("click", async (ev) => {
    const cmd = "C:\\Users\\User\\.wokwi\\bin\\wokwi-cli.exe wokwi --scenario test_scenario.yaml --timeout 15000";
    const b = ev.currentTarget;
    try {
      await navigator.clipboard.writeText(cmd);
      b.textContent = "✓ 已複製指令";
      setTimeout(() => { b.textContent = "📋 複製 CLI 指令"; }, 1800);
    } catch (_) {
      logLine("t-live", `[CLI 指令] ${cmd}`);
      b.textContent = "已輸出至終端";
      setTimeout(() => { b.textContent = "📋 複製 CLI 指令"; }, 1800);
    }
  });

  window.__PEARL_WOKWI_DEBUG__ = { partsRendered, wiresRendered, state: st };
  runBoot();
  updateSim();
})();
"""
