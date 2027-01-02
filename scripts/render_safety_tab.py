#!/usr/bin/env python3
"""
Reusable HTML/CSS/JS fragment for Tab 4: "安全核對" (Post-arrival unboxing
checklist, zero-smoke multimeter SOP, collapsible student-friendly explanations,
and collapsible advanced engineering reference tables) inside
docs/interactive-wiring-guide.html.

Design principles:
  - Single merged checklist combining checkboxes + on-demand "方法與原因" (<details>, closed by default)
  - Full-width layout (.workspace.tab-safety hides irrelevant 2D/3D side panel)
  - Persists check states and measured values in localStorage with Export / Import / Reset
  - Zero external CDN dependencies, responsive on desktop / tablet / mobile (touch target >= 38px)
  - Preserves complete resistor/protection table & 4-layer verification matrix in collapsed <details>
"""

from __future__ import annotations

SAFETY_TAB_CSS = r"""
  /* ---- Tab 4: Safety & Post-Arrival Checklist ---- */
  .workspace.tab-safety {
    grid-template-columns: 1fr !important;
  }
  .workspace.tab-safety .side-panel {
    display: none !important;
  }
  .stage-safety {
    display: none;
    flex: 1;
    overflow-y: auto;
    background: #f8fafc;
    padding: 18px 22px 32px;
    color: var(--ink);
  }
  .stage-safety.active {
    display: block;
  }
  .safety-grid {
    display: grid;
    grid-template-columns: 1fr;
    gap: 14px;
    max-width: 1060px;
    margin: 0 auto;
  }
  .safety-card {
    background: #ffffff;
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 18px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    min-width: 0;
    overflow-wrap: break-word;
  }
  .safety-card h2 {
    margin: 0 0 6px;
    font-size: 15.5px;
    font-weight: 800;
    color: #0f172a;
    border-bottom: 2px solid var(--accent-soft);
    padding-bottom: 7px;
  }
  .safety-card p {
    margin: 6px 0;
    font-size: 12.6px;
    color: #334155;
    line-height: 1.55;
  }
  .safety-card code,
  .sf-why-body code,
  .safety-table code {
    background: #f1f5f9;
    padding: 1px 5px;
    border-radius: 4px;
    font-family: var(--font-mono);
    font-size: 11.4px;
    color: #0f172a;
  }

  /* Status & Progress Bar */
  .sf-status-bar {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-left: 5px solid var(--accent);
    border-radius: 12px;
    padding: 14px 18px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }
  .sf-status-left {
    display: flex;
    flex-direction: column;
    gap: 7px;
    min-width: 0;
  }
  .sf-status-title {
    margin: 0;
    font-size: 17px;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.3;
  }
  .sf-pills {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
  }
  .sf-pill {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 11.5px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 999px;
    white-space: nowrap;
  }
  .sf-pill-ok {
    background: #ecfdf5;
    color: #065f46;
    border: 1px solid #a7f3d0;
  }
  .sf-pill-prog {
    background: #eff6ff;
    color: #1e40af;
    border: 1px solid #bfdbfe;
    font-family: var(--font-mono);
  }
  .sf-pill-prog.done {
    background: #dcfce7;
    color: #166534;
    border-color: #86efac;
  }
  .sf-status-actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 7px;
  }
  .sf-action-btn {
    min-height: 36px;
    padding: 6px 12px;
    border-radius: 8px;
    border: 1px solid #cbd5e1;
    background: #f8fafc;
    color: #0f172a;
    font-family: var(--font-body);
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    white-space: nowrap;
  }
  .sf-action-btn:hover {
    background: #e2e8f0;
    border-color: #94a3b8;
  }
  .sf-action-btn.danger {
    color: #b91c1c;
    border-color: #fecaca;
    background: #fef2f2;
  }
  .sf-action-btn.danger:hover {
    background: #fee2e2;
  }

  /* Alert Boxes */
  .alert-warn {
    background: #fef2f2;
    border: 1px solid #fca5a5;
    border-left: 4px solid #dc2626;
    border-radius: 8px;
    padding: 9px 12px;
    margin: 8px 0 10px;
    font-size: 12.5px;
    color: #7f1d1d;
    line-height: 1.5;
  }
  .sf-stop-note {
    margin: 12px 0 0;
    padding: 9px 12px;
    background: #fffbeb;
    border: 1px solid #fcd34d;
    border-left: 4px solid #d97706;
    border-radius: 8px;
    font-size: 12.2px;
    color: #78350f;
    line-height: 1.5;
  }

  /* Collapsible Multimeter 30s Primer */
  .sf-meter-guide {
    border: 1px solid #bae6fd;
    background: #f0f9ff;
    border-radius: 10px;
    margin: 8px 0 12px;
    overflow: hidden;
  }
  .sf-meter-guide > summary {
    list-style: none;
    cursor: pointer;
    padding: 10px 13px;
    font-size: 12.8px;
    font-weight: 800;
    color: #0c4a6e;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    min-height: 40px;
  }
  .sf-meter-guide > summary::-webkit-details-marker { display: none; }
  .sf-meter-guide > summary::after {
    content: "展開 ▾";
    font-size: 11px;
    font-weight: 700;
    color: #0369a1;
    background: #e0f2fe;
    border: 1px solid #7dd3fc;
    border-radius: 999px;
    padding: 2px 8px;
    flex-shrink: 0;
  }
  .sf-meter-guide[open] > summary::after { content: "收起 ▴"; }
  .sf-meter-body {
    padding: 0 13px 12px;
    border-top: 1px dashed #7dd3fc;
    font-size: 12.2px;
    color: #1e293b;
  }
  .sf-meter-body p {
    margin: 8px 0 6px;
    font-size: 12.2px;
    color: #0c4a6e;
  }

  /* Merged Interactive Checklist Items */
  .sf-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-top: 10px;
  }
  .sf-item {
    border: 1px solid #e2e8f0;
    background: #ffffff;
    border-radius: 10px;
    padding: 10px 12px;
    transition: background 0.15s ease, border-color 0.15s ease;
    min-width: 0;
  }
  .sf-item:hover {
    border-color: #cbd5e1;
  }
  .sf-item.checked {
    background: #f0fdf4;
    border-color: #86efac;
  }
  .sf-item-row {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    min-width: 0;
  }
  .sf-chk-wrap {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 38px;
    min-height: 38px;
    margin: -4px 0 -4px -6px;
    cursor: pointer;
    flex-shrink: 0;
    border-radius: 8px;
  }
  .sf-chk-wrap:hover {
    background: rgba(15, 118, 110, 0.08);
  }
  .sf-chk-wrap input[type="checkbox"] {
    width: 22px;
    height: 22px;
    accent-color: #0f766e;
    cursor: pointer;
    margin: 0;
  }
  .sf-num {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 26px;
    height: 26px;
    padding: 0 5px;
    border-radius: 999px;
    background: #0f172a;
    color: #ffffff;
    font-size: 11.2px;
    font-weight: 800;
    font-family: var(--font-mono);
    flex-shrink: 0;
    margin-top: 2px;
  }
  .sf-item.checked .sf-num {
    background: #15803d;
  }
  .sf-main {
    flex: 1;
    min-width: 0;
  }
  .sf-title-line {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
    font-size: 13.2px;
    font-weight: 700;
    color: #0f172a;
    line-height: 1.4;
  }
  .sf-item.checked .sf-title-line {
    color: #14532d;
  }
  .sf-mode {
    display: inline-block;
    font-size: 10.6px;
    font-weight: 700;
    padding: 1px 7px;
    border-radius: 999px;
    background: #e0e7ff;
    color: #3730a3;
    border: 1px solid #c7d2fe;
    white-space: nowrap;
  }
  .sf-mode.beep {
    background: #fef3c7;
    color: #92400e;
    border-color: #fcd34d;
  }
  .sf-mode.dcv {
    background: #dbeafe;
    color: #1e40af;
    border-color: #93c5fd;
  }
  .sf-mode.eye {
    background: #f1f5f9;
    color: #334155;
    border-color: #cbd5e1;
  }
  .sf-criteria {
    margin-top: 3px;
    font-size: 12.2px;
    color: #475569;
    line-height: 1.48;
  }
  .sf-criteria strong {
    color: #0f172a;
  }
  .sf-controls {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    margin-top: 7px;
  }
  .sf-input {
    width: 190px;
    max-width: 100%;
    min-height: 36px;
    padding: 5px 10px;
    border-radius: 8px;
    border: 1px solid #cbd5e1;
    background: #f8fafc;
    color: #0f172a;
    font-family: var(--font-mono);
    font-size: 12px;
  }
  .sf-input:focus {
    outline: none;
    border-color: #0284c7;
    background: #ffffff;
    box-shadow: 0 0 0 3px rgba(2, 132, 199, 0.14);
  }
  .sf-item-side {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 6px;
    flex-shrink: 0;
  }

  /* On-demand "方法與原因" Disclosure (closed by default) */
  .sf-why {
    margin-top: 6px;
    min-width: 0;
  }
  .sf-why-sum {
    list-style: none;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    min-height: 34px;
    padding: 4px 11px;
    border-radius: 999px;
    border: 1px solid #cbd5e1;
    background: #f8fafc;
    color: #334155;
    font-size: 11.8px;
    font-weight: 700;
    cursor: pointer;
    user-select: none;
  }
  .sf-why-sum::-webkit-details-marker { display: none; }
  .sf-why-sum:hover {
    background: #e0f2fe;
    border-color: #7dd3fc;
    color: #0369a1;
  }
  .sf-why[open] > .sf-why-sum {
    background: #e0f2fe;
    border-color: #0284c7;
    color: #0c4a6e;
  }
  .sf-why-body {
    margin-top: 7px;
    padding: 9px 12px;
    border-radius: 8px;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-left: 3px solid #0284c7;
    font-size: 12.2px;
    color: #334155;
    line-height: 1.55;
  }
  .sf-why-body p {
    margin: 3px 0;
    font-size: 12.2px;
    color: #334155;
  }
  .sf-why-body strong {
    color: #0f172a;
  }

  /* Collapsed Advanced Engineering Reference Sections */
  .sf-adv {
    background: #ffffff;
    border: 1px solid var(--border);
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
    overflow: hidden;
    min-width: 0;
  }
  .sf-adv > summary {
    list-style: none;
    cursor: pointer;
    padding: 13px 18px;
    font-size: 13.8px;
    font-weight: 800;
    color: #1e293b;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    min-height: 46px;
  }
  .sf-adv > summary::-webkit-details-marker { display: none; }
  .sf-adv > summary:hover { background: #f8fafc; }
  .sf-adv > summary::after {
    content: "展開參考表 ▾";
    font-size: 11px;
    font-weight: 700;
    color: #475569;
    background: #f1f5f9;
    border: 1px solid #cbd5e1;
    border-radius: 999px;
    padding: 2px 9px;
    flex-shrink: 0;
  }
  .sf-adv[open] > summary {
    border-bottom: 1px solid #e2e8f0;
    background: #f8fafc;
  }
  .sf-adv[open] > summary::after { content: "收起 ▴"; }
  .sf-adv-body {
    padding: 12px 18px 16px;
    min-width: 0;
  }

  /* Scoped Scrollable Tables */
  .safety-table-wrap {
    width: 100%;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
  }
  .safety-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
    margin-top: 8px;
  }
  .safety-table th, .safety-table td {
    border: 1px solid #cbd5e1;
    padding: 7px 9px;
    text-align: left;
    vertical-align: top;
    line-height: 1.48;
  }
  .safety-table th {
    background: #f1f5f9;
    font-weight: 700;
    color: #0f172a;
  }
  .pill {
    display: inline-block;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 999px;
    white-space: nowrap;
  }
  .pill-red { background: #fee2e2; color: #b91c1c; border: 1px solid #fca5a5; }
  .pill-amber { background: #fef3c7; color: #b45309; border: 1px solid #fcd34d; }
  .pill-green { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
  .pill-blue { background: #dbeafe; color: #1d4ed8; border: 1px solid #93c5fd; }

  /* Bottom Next-Step Bar */
  .sf-next-bar {
    background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
    border: 1.5px solid #0284c7;
    border-radius: 12px;
    padding: 13px 18px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }
  .sf-next-text {
    font-size: 13px;
    font-weight: 700;
    color: #0c4a6e;
  }
  .guide-cta-main-btn {
    background: #0284c7;
    color: #ffffff;
    border: 1px solid #0369a1;
    border-radius: 9px;
    padding: 9px 18px;
    min-height: 40px;
    font-family: var(--font-body);
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    box-shadow: 0 4px 12px rgba(2, 132, 199, 0.25);
    white-space: nowrap;
  }
  .guide-cta-main-btn:hover {
    background: #0369a1;
    border-color: #075985;
  }

  /* Toast hint */
  .sf-hint {
    font-size: 11.6px;
    color: #065f46;
    font-weight: 700;
    min-height: 16px;
  }

  @media (max-width: 1120px) {
    .stage-safety { padding: 14px 14px 26px; }
  }
  @media (max-width: 640px) {
    .stage-safety { padding: 10px 10px 22px; }
    .sf-status-bar { padding: 12px 13px; gap: 10px; }
    .sf-status-title { font-size: 15px; }
    .sf-status-actions { width: 100%; }
    .sf-action-btn { flex: 1 1 auto; min-height: 40px; text-align: center; }
    .safety-card { padding: 13px 12px; border-radius: 10px; }
    .safety-card h2 { font-size: 14.2px; line-height: 1.4; }
    .sf-item { padding: 10px 10px; }
    .sf-item-row { gap: 7px; }
    .sf-title-line { font-size: 12.6px; }
    .sf-criteria { font-size: 11.8px; }
    .sf-item-side {
      width: 100%;
      align-items: stretch;
      margin-top: 6px;
    }
    .sf-input { width: 100%; min-height: 40px; font-size: 12.5px; }
    .sf-why-sum { min-height: 38px; padding: 6px 12px; font-size: 12px; }
    .sf-meter-guide > summary { font-size: 12.2px; padding: 10px 11px; }
    .sf-adv > summary { font-size: 12.8px; padding: 12px 13px; }
    .sf-adv-body { padding: 10px 12px 14px; }
    .safety-table { min-width: 480px; font-size: 11.2px; }
    .sf-next-bar { padding: 12px 13px; }
    .guide-cta-main-btn { width: 100%; justify-content: center; min-height: 42px; font-size: 12.8px; }
  }
"""

SAFETY_TAB_HTML = r"""
    <div class="stage-safety" id="stageSafety">
      <div class="safety-grid">

        <!-- Top Status & Progress Bar -->
        <div class="sf-status-bar" id="safetyStatusBar">
          <div class="sf-status-left">
            <h1 class="sf-status-title">到貨開箱與空載試電核對</h1>
            <div class="sf-pills">
              <span class="sf-pill sf-pill-ok">✓ 30 mA RCD 已確認</span>
              <span class="sf-pill sf-pill-ok">✓ 副校已批准</span>
              <span class="sf-pill sf-pill-prog" id="sfProgressPill">進度 0 / 14 已通過</span>
            </div>
            <div class="sf-hint" id="sfStatusHint" aria-live="polite"></div>
          </div>
          <div class="sf-status-actions">
            <button type="button" class="sf-action-btn" id="sfBtnExport">匯出紀錄 JSON</button>
            <button type="button" class="sf-action-btn" id="sfBtnImport">匯入紀錄</button>
            <input type="file" id="sfImportFile" accept="application/json,.json" hidden>
            <button type="button" class="sf-action-btn danger" id="sfBtnReset">重設</button>
          </div>
        </div>

        <!-- Section 1: Merged Unboxing Checklist (7 items, explanations closed by default) -->
        <div class="safety-card" id="safetyUnboxList">
          <h2>1. 開箱點收與關鍵零件核對（7 項）</h2>
          <p>先在 <strong>Tab 1 採購清單</strong> 逐件收貨，再核對以下 7 項；唔明點做先撳各項嘅 <strong>「？方法與原因」</strong>。進度自動儲存在瀏覽器。</p>

          <div class="sf-list">
            <div class="sf-item" data-sf-item="unbox_1">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記開箱第 1 項通過"><input type="checkbox" data-sf-chk="unbox_1"></label>
                <span class="sf-num">1</span>
                <div class="sf-main">
                  <div class="sf-title-line"><code>B10</code> 2 路繼電器模組（紅板 5V）</div>
                  <div class="sf-criteria">合格標準：① 跳帽撥至 <strong><code>H</code></strong>　② <strong>已拔除</strong> <code>JD-VCC</code> 跳帽　③ 備妥 2 支 <code>10kΩ</code> 下拉電阻</div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">？方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>把選擇跳帽插到 <code>H</code> 位，完全拔走 <code>JD-VCC</code> 跳帽；控制腳 <code>GPIO21</code>、<code>GPIO38</code> 各接一支 <code>10kΩ</code> 電阻到邏輯 <code>GND</code>。</p>
                      <p><strong>原因：</strong><code>H</code> 加上下拉電阻，防止 ESP32 開機或重啟的一瞬間誤觸發補水；拔除 <code>JD-VCC</code> 則把 <code>3.3V</code> 控制電與 <code>5V</code> 線圈電分開，防倒灌燒板。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>

            <div class="sf-item" data-sf-item="unbox_2">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記開箱第 2 項通過"><input type="checkbox" data-sf-chk="unbox_2"></label>
                <span class="sf-num">2</span>
                <div class="sf-main">
                  <div class="sf-title-line"><code>B1</code> <code>ESP32-S3 DevKitC-1</code></div>
                  <div class="sf-criteria">合格標準：核對晶片絲印版本為 <strong><code>v1.1</code></strong>（記住 <code>GPIO38</code> 嚴禁使用 RGB 燈庫）</div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">？方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>開箱時看主板絲印版本；之後寫程式絕不加入 <code>neopixelWrite</code>、<code>rgbLedWrite</code> 或 <code>FastLED</code>。</p>
                      <p><strong>原因：</strong><code>v1.1</code> 的 <code>GPIO38</code> 已負責控制 <code>K2</code> 主循環泵，但底層同時連著板載彩色 LED，開 RGB 指令會干擾循環泵開關。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>

            <div class="sf-item" data-sf-item="unbox_3">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記開箱第 3 項通過"><input type="checkbox" data-sf-chk="unbox_3"></label>
                <span class="sf-num">3</span>
                <div class="sf-main">
                  <div class="sf-title-line"><code>B5</code> <code>DS18B20</code> 溫度探頭＋小板</div>
                  <div class="sf-criteria">合格標準：小板黑色細電阻印有 <strong><code>472</code></strong> 字樣（內置 <code>4.7kΩ</code> 上拉），並統一接 <code>3.3V</code></div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">？方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>用手機微距看小板上的黑色貼片電阻是否印著 <code>472</code>（<code>47</code> 加 2 個零 ＝ <code>4,700Ω</code>），供電一律接 <code>ESP32-S3</code> 板載 <code>3V3</code>。</p>
                      <p><strong>原因：</strong>訊號線必須有 <code>4.7kΩ</code> 上拉電阻才能穩定讀到水溫；統一用 <code>3.3V</code> 共地可防止 <code>5V</code> 倒灌損壞主板。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>

            <div class="sf-item" data-sf-item="unbox_4">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記開箱第 4 項通過"><input type="checkbox" data-sf-chk="unbox_4"></label>
                <span class="sf-num">4</span>
                <div class="sf-main">
                  <div class="sf-title-line"><code>B29</code> <code>TTL TO RS485 (C)</code> 隔離板</div>
                  <div class="sf-criteria">合格標準：確定會接 <strong><code>3.3V</code></strong> 共地，短距測試前 <code>120Ω</code> 跳帽／焊點保持<strong>斷開</strong></div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">？方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>檢查板面 <code>120Ω</code> 終端電阻保持預設斷開；左排電源接 <code>3V3</code> 與邏輯 <code>GND</code>。</p>
                      <p><strong>原因：</strong>隔離板接 <code>3.3V</code> 避免訊號過壓；箱內短距離測試不需終端電阻，接錯反而加重驅動負擔。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>

            <div class="sf-item" data-sf-item="unbox_5">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記開箱第 5 項通過"><input type="checkbox" data-sf-chk="unbox_5"></label>
                <span class="sf-num">5</span>
                <div class="sf-main">
                  <div class="sf-title-line"><code>1N5408</code> 續流二極管（×2）</div>
                  <div class="sf-criteria">合格標準：兩台水泵均有準備，<strong>白環（銀環）</strong>清晰可見（安裝時白環接 <code>+</code>）</div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">？方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>反向並聯在水泵兩端——<strong>白環（陰極）接 <code>+</code></strong>，全黑端（陽極）接 <code>−</code>。</p>
                      <p><strong>原因：</strong>水泵斷電瞬間線圈會產生反向高壓電；二極管可即時「消化」呢股電流，避免燒蝕繼電器觸點。如果調轉裝會直接短路。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>

            <div class="sf-item" data-sf-item="unbox_6">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記開箱第 6 項通過"><input type="checkbox" data-sf-chk="unbox_6"></label>
                <span class="sf-num">6</span>
                <div class="sf-main">
                  <div class="sf-title-line"><code>B13</code> 港版 <code>BS 1363</code> 電源線（×2）</div>
                  <div class="sf-criteria">合格標準：兩孔 <code>C7</code> 八字尾插能穩固插入 <code>GST25B12</code> / <code>GST36B24</code> 的 <code>C8</code> 座</div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">？方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>實際試插兩條電源線入火牛兩孔座，輕拉確認不會鬆脫，並檢查英規三腳插頭外殼完整。</p>
                      <p><strong>原因：</strong>確保符合香港 <code>BS 1363</code> 用電安全規格，接觸不良會在高電流下發熱。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>

            <div class="sf-item" data-sf-item="unbox_7">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記開箱第 7 項通過"><input type="checkbox" data-sf-chk="unbox_7"></label>
                <span class="sf-num">7</span>
                <div class="sf-main">
                  <div class="sf-title-line"><code>WAGO</code> 快速接線夾孔位確認</div>
                  <div class="sf-criteria">合格標準：知悉 <strong><code>wago_5v</code> 已滿 5/5 孔</strong>（無備用孔；日後加新 5V 元件須另備接線夾）</div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">？方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>點數現有接線夾，<code>24V</code> 與 <code>12V</code> 正負各用 4/5 孔（餘 1 孔），<code>5V</code> 已用盡 5/5 孔。</p>
                      <p><strong>原因：</strong>禁止將兩條不同電線硬塞進同一個 WAGO 孔內，會導致夾不緊或脫線短路。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Section 2: Merged Zero-Smoke Multimeter Power-On Check (7 steps) -->
        <div class="safety-card" id="safetyPowerList">
          <h2>2. 「未插 ESP32」萬用表空載試電（7 步）</h2>
          <div class="alert-warn">
            <strong>⚠ 鐵律：步驟 1 至 5 全程「不要插上 ESP32-S3 主板」，確認全部安全才做步驟 6。</strong>
          </div>

          <details class="sf-meter-guide" id="sfMeterGuide">
            <summary>🔧 唔識用萬用表？撳呢度睇「蜂鳴檔（Beep 檔）／直流電壓檔（DCV）」30 秒入門</summary>
            <div class="sf-meter-body">
              <p><strong>錶筆插法固定：</strong>黑筆插 <strong><code>COM</code></strong>，紅筆插 <strong><code>VΩmA</code></strong>。</p>
              <div class="safety-table-wrap">
                <table class="safety-table" style="margin-top:4px">
                  <thead>
                    <tr>
                      <th style="width:140px">檔位名稱</th>
                      <th style="width:120px">面板符號</th>
                      <th>怎樣操作</th>
                      <th>怎樣判斷結果</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td><strong>蜂鳴檔（Beep 檔）</strong></td>
                      <td><code>•)))</code> 或二極管</td>
                      <td><strong>必須先斷電</strong>，紅黑錶筆點在兩條想測的線上。</td>
                      <td><strong>「嗶—」長響</strong>＝相連（導通）；<br><strong>完全無聲</strong>＝無相連（斷開）。</td>
                    </tr>
                    <tr>
                      <td><strong>直流電壓檔（DCV）</strong></td>
                      <td><code>V⎓</code>（轉 <code>20V</code> / <code>200V</code>）</td>
                      <td><strong>通電後</strong>，黑筆放負極 <code>GND</code>，紅筆放正極 <code>+</code>。</td>
                      <td>顯示電壓數字（如 <code>5.02</code>＝<code>5.02V</code>）；出現負號只是錶筆調轉，唔會整壞。</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </details>

          <div class="sf-list">
            <div class="sf-item" data-sf-item="pwr_1">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記試電步驟 1 通過"><input type="checkbox" data-sf-chk="pwr_1"></label>
                <span class="sf-num">1</span>
                <div class="sf-main">
                  <div class="sf-title-line">斷電防短路檢查（未插 220V）<span class="sf-mode beep">蜂鳴檔</span></div>
                  <div class="sf-criteria">合格標準：<code>24V</code>、<code>12V</code>、<code>5V</code>、<code>3.3V</code> 對 <code>GND</code> <strong>均不長響</strong></div>
                  <div class="sf-controls">
                    <input type="text" class="sf-input" data-sf-val="pwr_1" placeholder="實測：例 無長響" aria-label="步驟 1 實測結果">
                  </div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">？方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>拔開牆蘇插頭，萬用表轉到蜂鳴檔（Beep），逐對輕觸各組正極與對應 <code>GND</code>。</p>
                      <p><strong>原因：</strong>如果兩條線不小心短路，一通電就會產生大電流燒保險絲甚至冒煙，斷電先 check 最安全。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>

            <div class="sf-item" data-sf-item="pwr_2">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記試電步驟 2 通過"><input type="checkbox" data-sf-chk="pwr_2"></label>
                <span class="sf-num">2</span>
                <div class="sf-main">
                  <div class="sf-title-line">空載量度各組電壓（通電）<span class="sf-mode dcv">DCV</span></div>
                  <div class="sf-criteria">合格標準：<code>24V ≈ 24V</code>、<code>12V ≈ 12V</code>、<code>5V ≈ 5.0V</code>；紅／綠導軌指示燈亮</div>
                  <div class="sf-controls">
                    <input type="text" class="sf-input" data-sf-val="pwr_2" placeholder="例：24.1 / 12.0 / 5.02V" aria-label="步驟 2 實測電壓">
                  </div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">？方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>先不插 ESP32，逐一開啟 <code>24V</code>、<code>12V</code> 及 <code>DDR-15G-5</code> <code>5V</code> 供電，用 DCV 檔黑筆接負、紅筆接正量度。</p>
                      <p><strong>原因：</strong>萬一錯把 <code>12V</code> 或 <code>24V</code> 駁進 <code>5V</code> 軌，主板會一秒燒毀；空載先量可以保住最貴嘅控制板。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>

            <div class="sf-item" data-sf-item="pwr_3">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記試電步驟 3 通過"><input type="checkbox" data-sf-chk="pwr_3"></label>
                <span class="sf-num">3</span>
                <div class="sf-main">
                  <div class="sf-title-line">保險絲斷燈測試<span class="sf-mode eye">目測</span></div>
                  <div class="sf-criteria">合格標準：暫時抽出 <code>2A Fuse</code> → 對應指示燈<strong>熄滅</strong>；插回後<strong>再亮</strong></div>
                  <div class="sf-controls">
                    <input type="text" class="sf-input" data-sf-val="pwr_3" placeholder="例：兩路均正常" aria-label="步驟 3 實測結果">
                  </div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">？方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>分別打開兩粒保險絲座，確認紅燈（24V）與綠燈（12V）立即熄滅，再關回確認復亮。</p>
                      <p><strong>原因：</strong>指示燈必須<strong>並聯</strong>在保險絲之後，日後保險絲燒斷時師生一眼就見到係邊條路出事。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>

            <div class="sf-item" data-sf-item="pwr_4a">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記試電步驟 4a 通過"><input type="checkbox" data-sf-chk="pwr_4a"></label>
                <span class="sf-num">4a</span>
                <div class="sf-main">
                  <div class="sf-title-line">繼電器預設狀態（未接訊號）<span class="sf-mode beep">蜂鳴檔／目測</span></div>
                  <div class="sf-criteria">合格標準：<code>K1</code> 補水泵（<code>NO1</code>）<strong>斷開</strong>；<code>K2</code> 循環泵（<code>NC2</code>）<strong>導通</strong></div>
                  <div class="sf-controls">
                    <input type="text" class="sf-input" data-sf-val="pwr_4a" placeholder="例：NO1斷 / NC2通" aria-label="步驟 4a 實測結果">
                  </div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">？方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>在未接控制訊號下，確認補水泵不會啟動，主循環泵保持導通／運轉。</p>
                      <p><strong>原因：</strong>這是<strong>安全失效保護（Fail-Safe）</strong>——當機或斷訊時停補水防溢水，同時保住循環泵防珍珠蚌缺氧。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>

            <div class="sf-item" data-sf-item="pwr_4b">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記試電步驟 4b 通過"><input type="checkbox" data-sf-chk="pwr_4b"></label>
                <span class="sf-num">4b</span>
                <div class="sf-main">
                  <div class="sf-title-line"><code>LA38</code> 急停掣測試<span class="sf-mode eye">目測／通斷</span></div>
                  <div class="sf-criteria">合格標準：按下急停 → <strong>只停 <code>12V</code> 補水泵</strong>，<code>24V</code> 循環泵<strong>照常運轉</strong></div>
                  <div class="sf-controls">
                    <input type="text" class="sf-input" data-sf-val="pwr_4b" placeholder="例：只停補水泵" aria-label="步驟 4b 實測結果">
                  </div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">？方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>按下紅色蘑菇頭急停掣，確認只切斷 <code>12V</code> 補水迴路；旋開復位。</p>
                      <p><strong>原因：</strong>急停掣只串接補水泵，確保漏水撳急停時唔會意外停埋維持生命嘅主循環系統。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>

            <div class="sf-item" data-sf-item="pwr_5">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記試電步驟 5 通過"><input type="checkbox" data-sf-chk="pwr_5"></label>
                <span class="sf-num">5</span>
                <div class="sf-main">
                  <div class="sf-title-line"><code>pH-4502C</code> 分壓輸出檢查<span class="sf-mode dcv">DCV</span></div>
                  <div class="sf-criteria">合格標準：經過 <code>10kΩ + 10kΩ</code> 後，入 <code>ADS1115</code> 前 <strong><code>≤ 2.55V</code></strong></div>
                  <div class="sf-controls">
                    <input type="text" class="sf-input" data-sf-val="pwr_5" placeholder="例：2.48V" aria-label="步驟 5 實測電壓">
                  </div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">？方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>用 DCV 檔量度兩支 <code>10kΩ</code> 電阻中間一點對邏輯 <code>GND</code> 的電壓，確認低於 <code>2.55V</code>。</p>
                      <p><strong>原因：</strong>pH 板最高可輸出接近 <code>5V</code>，直接入 <code>3.3V</code> 的 <code>ADS1115</code> 會燒晶片；分壓減半後，程式會自動 <strong>× 2</strong> 還原。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>

            <div class="sf-item" data-sf-item="pwr_6">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記試電步驟 6 通過"><input type="checkbox" data-sf-chk="pwr_6"></label>
                <span class="sf-num">6</span>
                <div class="sf-main">
                  <div class="sf-title-line">斷電插回 <code>ESP32-S3</code> 開機<span class="sf-mode dcv">DCV</span></div>
                  <div class="sf-criteria">合格標準：<code>3V3</code> 穩定輸出約 <strong><code>3.30V</code></strong>；執行 <code>selftest.ino</code> 通過</div>
                  <div class="sf-controls">
                    <input type="text" class="sf-input" data-sf-val="pwr_6" placeholder="例：3.31V / PASS" aria-label="步驟 6 實測電壓">
                  </div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">？方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>先拔電源再插回主板與 <code>3.3V</code> 模組；重新通電量 <code>3V3</code> 腳，再燒錄開機自檢程式確認 I²C（<code>0x48</code> / <code>0x68</code>）與感測器正常。</p>
                      <p><strong>原因：</strong>切勿「帶電熱插拔」零件，以免接觸瞬間火花或電壓抖動損壞晶片。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>
          </div>

          <p class="sf-stop-note"><strong>任何一步不合格？</strong>立即拔除 220V 電源插頭，拍下相片及記低萬用表數字通知老師，對照 <strong>Tab 2（2D 原理圖）</strong> 或 <strong>Tab 3（3D 裝箱圖）</strong> 重新查線。</p>
        </div>

        <!-- Collapsed Advanced Reference A: Resistor & Protection Matrix -->
        <details class="sf-adv" id="sfAdvResistors">
          <summary>📋 進階工程核對：盒 B 電阻與被動保護零件總表（給進階查閱）</summary>
          <div class="sf-adv-body">
            <div class="alert-warn">
              <strong>⚠ 已確實定案安全核對（BOM B10 繼電器 ＋ BOM B1 ESP32-S3 v1.1 GPIO38）：</strong><br>
              1. <strong>繼電器觸發（B10，已確實）：</strong>選用「高／低電平可切換（H/L 跳線）款」，撥至<strong>高電平觸發（H）</strong>，並在 <code>GPIO21 (IN1)</code>、<code>GPIO38 (IN2)</code> 對邏輯 <code>GND</code> 各加 <strong><code>10kΩ（1/4W）</code> 下拉電阻</strong>。同時<strong>拔除 <code>JD-VCC</code> 跳帽</strong>，改由 <code>3.3V</code> 供控制側 <code>VCC</code>、<code>5V</code> 供線圈 <code>JD-VCC</code>。<br>
              2. <strong>ESP32-S3 v1.1 <code>GPIO38</code>（已確實）：</strong>內連板載 WS2812 RGB LED，韌體<strong>嚴禁呼叫 <code>neopixelWrite</code> / <code>rgbLedWrite</code> / <code>FastLED</code></strong>，以免干擾主循環泵繼電器 <code>IN2</code>。
            </div>
            <div class="safety-table-wrap">
              <table class="safety-table">
                <thead>
                  <tr>
                    <th style="width:110px">分類</th>
                    <th style="width:180px">位置／模組</th>
                    <th style="width:190px">電阻／保護零件規格</th>
                    <th>目的與施工注意事項</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td><span class="pill pill-red">必須另加</span></td>
                    <td><code>pH-4502C PO</code> → <code>ADS1115 AIN0</code></td>
                    <td><strong><code>10kΩ + 10kΩ</code></strong><br>1% 精度、1/4W 金屬膜電阻（2:1 分壓）</td>
                    <td><strong>不可省略！</strong>pH 板吃 5V，最高輸出可達 5V；分壓後壓至 <code>≤ 2.50V</code>（ngspice 實算 <code>2.4988V</code>）保護 3.3V ADC。可選於 <code>AIN0</code> 對 <code>GND</code> 並聯 <code>0.1µF</code> 陶瓷電容抗干擾。</td>
                  </tr>
                  <tr>
                    <td><span class="pill pill-amber">強烈建議加裝</span></td>
                    <td><code>GPIO21 (IN1)</code> / <code>GPIO38 (IN2)</code> → <code>邏輯 GND</code></td>
                    <td><strong><code>10kΩ × 2</code></strong><br>1/4W 下拉電阻</td>
                    <td>配合「高電平觸發」繼電器模組，防止 ESP32 開機、復位或燒錄期間 GPIO 浮空造成補水泵誤啟動。</td>
                  </tr>
                  <tr>
                    <td><span class="pill pill-amber">必備保護</span></td>
                    <td>兩台水泵兩端（<code>D1</code> / <code>D2</code>）</td>
                    <td><strong><code>1N5408 × 2</code></strong><br>3A 1000V 續流二極管</td>
                    <td><strong>反向並聯</strong>：<strong>陰極（有白／銀環一端）接水泵 <code>+</code></strong>、陽極接水泵 <code>−</code>。反接會直接短路燒毀火牛或保險絲！</td>
                  </tr>
                  <tr>
                    <td><span class="pill pill-green">已內置免外加</span></td>
                    <td><code>DS18B20</code> 防水溫度模組</td>
                    <td>內置 <code>4.7kΩ</code> 上拉電阻</td>
                    <td>僅限「帶轉接模組／小板」款式。<strong>⚠️ 若剪掉小板只接裸線</strong>，必須自行在 <code>DQ</code> 與 <code>3.3V</code> 之間加裝 <code>4.7kΩ</code> 上拉電阻。</td>
                  </tr>
                  <tr>
                    <td><span class="pill pill-green">已內置免外加</span></td>
                    <td><code>ADS1115 (0x48)</code> / <code>DS3231 (0x68)</code></td>
                    <td>內置 <code>10kΩ / 4.7kΩ</code> I²C 上拉</td>
                    <td>已由 ESP32-S3 板載 <code>3V3</code> 供電，內部上拉自動拉至安全 3.3V。</td>
                  </tr>
                  <tr>
                    <td><span class="pill pill-red">韌體禁令</span></td>
                    <td><code>ESP32-S3 v1.1</code> <code>GPIO38</code></td>
                    <td><strong>嚴禁驅動板載 RGB LED</strong></td>
                    <td><code>v1.1</code> 的 <code>GPIO38</code> 內連板載 WS2812，呼叫 RGB API 會直接令主循環泵繼電器 <code>IN2</code> 抖動。</td>
                  </tr>
                  <tr>
                    <td><span class="pill pill-green">已內置／選啟</span></td>
                    <td><code>TTL TO RS485 (C)</code></td>
                    <td>一體電源+數字雙隔離 · 200W TVS · 6kV ESD · <strong><code>120Ω</code> 預設斷開</strong></td>
                    <td>3.3V/5V 自動流向免接 DE/RE；左排上→下 <code>VCC/TXD/RXD/GND</code>、右排 <code>A+/B-/PE</code>，板載 <code>120Ω</code> 終端電阻預設斷開（須焊點選啟）。實測讀不到 ORP 時優先對調 TXD/RXD。</td>
                  </tr>
                  <tr>
                    <td><span class="pill pill-green">已內置免外加</span></td>
                    <td>24V / 12V 導軌 LED 指示燈</td>
                    <td>內置限流電阻</td>
                    <td>直接<strong>並聯</strong>接於 <code>2A Fuse</code> 輸出端與對應負極之間（正常亮、斷 Fuse 熄，嚴禁串聯）。</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </details>

        <!-- Collapsed Advanced Reference B: 4-Layer Verification Matrix -->
        <details class="sf-adv" id="sfAdvLayers">
          <summary>🛡️ 進階工程稽核：38/38 全覆蓋四層驗證架構</summary>
          <div class="sf-adv-body">
            <p>業界正規硬體工程不會只靠單一模擬器（Wokwi 不包含工業火牛、導軌保險絲、RS485 ORP 探頭或實體防水水泵）。本專案採用 <strong>4 層互補驗證</strong>，確保 <strong>38 個元件與 73 條連線 100% 受控</strong>：</p>
            <div class="safety-table-wrap">
              <table class="safety-table">
                <thead>
                  <tr>
                    <th style="width:160px">驗證層級</th>
                    <th style="width:130px">元件覆蓋</th>
                    <th style="width:200px">負責腳本／工具</th>
                    <th>實際檢查內容</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td><span class="pill pill-blue">第 1 層：電氣規則</span></td>
                    <td><strong>38 / 38 元件</strong><br>73 / 73 連線</td>
                    <td><code>scripts/verify_wiring.py</code><br>（含 12 項故障注入自測）</td>
                    <td>禁用舊件、耐壓與 3.3V 防倒灌、5 個接地域 BFS 隔離、PSRAM 禁區、並聯指示燈、NO/NC、急停隔離、續流二極管方向、pH 分壓、線徑 AWG 載流安全。</td>
                  </tr>
                  <tr>
                    <td><span class="pill pill-blue">第 2 層：物理算壓</span></td>
                    <td>電源保護與分壓核心</td>
                    <td><code>scripts/run_spice_check.py</code><br>（原生 <code>ngspice_con.EXE</code>）</td>
                    <td>以電路方程式計算正常／斷保險絲的指示燈電壓（<code>23.85V/0V</code>、<code>11.90V/0V</code>）與 pH 5.0V 分壓輸出（<code>2.4988V ≤ 3.3V</code>）。</td>
                  </tr>
                  <tr>
                    <td><span class="pill pill-blue">第 3 層：互動模擬</span></td>
                    <td>ESP32-S3 + 感測 + 繼電器 + 24V/12V 等效迴路</td>
                    <td><code>wokwi-cli</code> / IDE<br>（<code>wokwi/diagram.json</code>）</td>
                    <td>執行 ESP32-S3 韌體，驗證開機 <code>NO=OFF / NC=ON</code>、I²C 掃描、超聲波／1-Wire 腳位、急停開關及 24V/12V 保險絲互動演示。</td>
                  </tr>
                  <tr>
                    <td><span class="pill pill-blue">第 4 層：圖面幾何</span></td>
                    <td><strong>38 / 38 元件</strong><br>73 / 73 線束</td>
                    <td><code>test_html_schematic.py</code><br>（2D 原理圖 + 3D 分區實物走線）</td>
                    <td>確保網頁電壓資料與 SSOT 一致、零斜線、零穿越方塊、Zone ⑤ 零重疊、零文字溢出與離線資源完整。</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </details>

        <!-- Bottom Compact Jump Bar -->
        <div class="sf-next-bar">
          <div class="sf-next-text">14 項核對完成後，即可開始裝箱施工：</div>
          <button type="button" class="guide-cta-main-btn" id="btnJumpGuideFromSafety" onclick="switchViewTab('guide')">🔧 前往 Tab 5 互動施工導覽 →</button>
        </div>

      </div>
    </div>
"""

SAFETY_TAB_JS = r"""
(function initSafetyChecklist() {
  const STORE_KEY = "pearl_tank_safety_check_v1";
  const stage = document.getElementById("stageSafety");
  if (!stage) return;

  const chkEls = Array.from(stage.querySelectorAll("input[data-sf-chk]"));
  const valEls = Array.from(stage.querySelectorAll("input[data-sf-val]"));
  const progPill = document.getElementById("sfProgressPill");
  const hintEl = document.getElementById("sfStatusHint");
  const btnExport = document.getElementById("sfBtnExport");
  const btnImport = document.getElementById("sfBtnImport");
  const fileInput = document.getElementById("sfImportFile");
  const btnReset = document.getElementById("sfBtnReset");
  const totalCount = chkEls.length;

  let state = { version: 1, updatedAt: "", checks: {}, values: {} };
  let hintTimer = null;

  function showHint(msg, isError) {
    if (!hintEl) return;
    hintEl.textContent = msg;
    hintEl.style.color = isError ? "#b91c1c" : "#065f46";
    if (hintTimer) clearTimeout(hintTimer);
    hintTimer = setTimeout(() => { hintEl.textContent = ""; }, 3500);
  }

  function loadState() {
    try {
      const raw = localStorage.getItem(STORE_KEY);
      if (!raw) return;
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === "object") {
        state = {
          version: 1,
          updatedAt: String(parsed.updatedAt || ""),
          checks: (parsed.checks && typeof parsed.checks === "object") ? parsed.checks : {},
          values: (parsed.values && typeof parsed.values === "object") ? parsed.values : {},
        };
      }
    } catch (_) {}
  }

  function saveState() {
    state.updatedAt = new Date().toISOString();
    try { localStorage.setItem(STORE_KEY, JSON.stringify(state)); } catch (_) {}
  }

  function renderState() {
    let doneCount = 0;
    chkEls.forEach((chk) => {
      const id = chk.dataset.sfChk;
      const checked = Boolean(state.checks[id]);
      chk.checked = checked;
      if (checked) doneCount++;
      const card = chk.closest(".sf-item");
      if (card) card.classList.toggle("checked", checked);
    });
    valEls.forEach((inp) => {
      const id = inp.dataset.sfVal;
      inp.value = typeof state.values[id] === "string" ? state.values[id] : "";
    });
    if (progPill) {
      progPill.textContent = `進度 ${doneCount} / ${totalCount} 已通過`;
      progPill.classList.toggle("done", doneCount === totalCount && totalCount > 0);
    }
  }

  chkEls.forEach((chk) => {
    chk.addEventListener("change", () => {
      state.checks[chk.dataset.sfChk] = chk.checked;
      saveState();
      renderState();
    });
  });

  valEls.forEach((inp) => {
    inp.addEventListener("input", () => {
      state.values[inp.dataset.sfVal] = inp.value;
      saveState();
    });
  });

  if (btnExport) {
    btnExport.addEventListener("click", () => {
      const d = new Date();
      const pad = (n) => String(n).padStart(2, "0");
      const name = `pearl-tank-safety-checklist-${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}.json`;
      const payload = JSON.stringify({
        version: 1,
        updatedAt: new Date().toISOString(),
        checks: state.checks,
        values: state.values,
      }, null, 2);
      const blob = new Blob([payload], { type: "application/json;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = name;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      showHint("已匯出檢查紀錄 JSON 檔", false);
    });
  }

  if (btnImport && fileInput) {
    btnImport.addEventListener("click", () => {
      fileInput.value = "";
      fileInput.click();
    });
    fileInput.addEventListener("change", () => {
      const file = fileInput.files && fileInput.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        try {
          const parsed = JSON.parse(String(reader.result || "{}"));
          if (!parsed || typeof parsed !== "object" || typeof parsed.checks !== "object") {
            showHint("匯入失敗：JSON 格式不正確", true);
            return;
          }
          state = {
            version: 1,
            updatedAt: String(parsed.updatedAt || new Date().toISOString()),
            checks: Object.assign({}, parsed.checks),
            values: (parsed.values && typeof parsed.values === "object") ? Object.assign({}, parsed.values) : {},
          };
          saveState();
          renderState();
          showHint("已成功匯入檢查紀錄", false);
        } catch (_) {
          showHint("匯入失敗：無法讀取 JSON 檔", true);
        }
      };
      reader.readAsText(file, "utf-8");
    });
  }

  if (btnReset) {
    btnReset.addEventListener("click", () => {
      if (!window.confirm("確定要清空全部 14 項勾選同實測數值嗎？")) return;
      state = { version: 1, updatedAt: "", checks: {}, values: {} };
      try { localStorage.removeItem(STORE_KEY); } catch (_) {}
      renderState();
      showHint("已重設全部檢查項目", false);
    });
  }

  loadState();
  renderState();
})();
"""
