#!/usr/bin/env python3
"""
Reusable HTML/CSS/JS fragment for Tab 4: "安全核對" (Post-arrival unboxing
checklist, zero-smoke multimeter SOP, collapsible student-friendly explanations
in professional teacher tone, and collapsible 4-layer verification matrix)
inside docs/interactive-wiring-guide.html.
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

  /* Compact Status & Progress Bar */
  .sf-status-bar {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-left: 5px solid var(--accent);
    border-radius: 12px;
    padding: 14px 18px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    display: flex;
    flex-direction: column;
    gap: 9px;
  }
  .sf-status-head {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .sf-status-title {
    margin: 0;
    font-size: 17px;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.3;
  }
  .sf-save-badge {
    font-size: 11.6px;
    font-weight: 600;
    color: #065f46;
    font-family: var(--font-mono);
  }
  .sf-status-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px 14px;
  }
  .sf-pills {
    display: inline-flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
  }
  .sf-pill {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 11.6px;
    font-weight: 700;
    padding: 4px 10px;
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
    display: inline-flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 7px;
  }
  .sf-action-btn {
    min-height: 34px;
    padding: 5px 12px;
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
  .sf-hint {
    font-size: 11.8px;
    color: #065f46;
    font-weight: 700;
    min-height: 16px;
  }
  .sf-hint:empty { display: none; }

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

  /* Merged Interactive Checklist Items (Strictly Aligned Columns) */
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
    display: grid;
    grid-template-columns: 32px 34px minmax(0, 1fr);
    column-gap: 10px;
    align-items: start;
    min-width: 0;
  }
  .sf-chk-wrap {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 32px;
    height: 26px;
    cursor: pointer;
    border-radius: 6px;
  }
  .sf-chk-wrap:hover {
    background: rgba(15, 118, 110, 0.08);
  }
  .sf-chk-wrap input[type="checkbox"] {
    width: 20px;
    height: 20px;
    accent-color: #0f766e;
    cursor: pointer;
    margin: 0;
  }
  .sf-num {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 34px;
    height: 26px;
    border-radius: 999px;
    background: #0f172a;
    color: #ffffff;
    font-size: 11.4px;
    font-weight: 800;
    font-family: var(--font-mono);
    line-height: 1;
    box-sizing: border-box;
    text-align: center;
  }
  .sf-item.checked .sf-num {
    background: #15803d;
  }
  .sf-main {
    min-width: 0;
    padding-top: 2px;
  }
  .sf-title-line {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
    font-size: 13.2px;
    font-weight: 700;
    color: #0f172a;
    line-height: 1.45;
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
    line-height: 1.5;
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
    width: 205px;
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

  /* On-demand "方法與原因" Disclosure (closed by default) */
  .sf-why {
    margin-top: 6px;
    min-width: 0;
  }
  .sf-why-sum {
    list-style: none;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    min-height: 32px;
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
  .sf-why-sum::after {
    content: "▾";
    font-size: 10px;
    color: #64748b;
  }
  .sf-why[open] > .sf-why-sum::after {
    content: "▴";
    color: #0369a1;
  }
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

  /* Collapsed Advanced Engineering Reference Section */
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

  @media (max-width: 1120px) {
    .stage-safety { padding: 14px 14px 26px; }
  }
  @media (max-width: 640px) {
    .stage-safety { padding: 10px 10px 22px; }
    .sf-status-bar { padding: 12px 13px; gap: 8px; }
    .sf-status-title { font-size: 15.2px; }
    .sf-status-row { gap: 8px; }
    .sf-status-actions { width: 100%; }
    .sf-action-btn { flex: 1 1 auto; min-height: 40px; text-align: center; }
    .safety-card { padding: 13px 12px; border-radius: 10px; }
    .safety-card h2 { font-size: 14.2px; line-height: 1.4; }
    .sf-item { padding: 10px 10px; }
    .sf-item-row {
      grid-template-columns: 36px 32px minmax(0, 1fr);
      column-gap: 7px;
    }
    .sf-chk-wrap { width: 36px; height: 34px; }
    .sf-chk-wrap input[type="checkbox"] { width: 22px; height: 22px; }
    .sf-num { width: 32px; height: 26px; margin-top: 4px; }
    .sf-main { padding-top: 5px; }
    .sf-title-line { font-size: 12.6px; }
    .sf-criteria { font-size: 11.8px; }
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

        <!-- Compact Status & Progress Bar -->
        <div class="sf-status-bar" id="safetyStatusBar">
          <div class="sf-status-head">
            <h1 class="sf-status-title">到貨開箱與空載試電核對</h1>
            <span class="sf-save-badge" id="sfSaveBadge">已開啟本機自動儲存</span>
          </div>
          <div class="sf-status-row">
            <div class="sf-pills">
              <span class="sf-pill sf-pill-ok">✓ 30 mA RCD 已確認</span>
              <span class="sf-pill sf-pill-prog" id="sfProgressPill">進度 0 / 14 已通過</span>
            </div>
            <div class="sf-status-actions">
              <button type="button" class="sf-action-btn" id="sfBtnExport">匯出紀錄 JSON</button>
              <button type="button" class="sf-action-btn" id="sfBtnImport">匯入紀錄</button>
              <input type="file" id="sfImportFile" accept="application/json,.json" hidden>
              <button type="button" class="sf-action-btn danger" id="sfBtnReset">重設</button>
            </div>
          </div>
          <div class="sf-hint" id="sfStatusHint" aria-live="polite"></div>
        </div>

        <!-- Section 1: Merged Unboxing Checklist (7 items) -->
        <div class="safety-card" id="safetyUnboxList">
          <h2>1. 開箱點收與關鍵零件核對（7 項）</h2>
          <p>請先於 <strong>Tab 1 採購清單</strong> 逐件點收，再核對下列 7 項重點。如需查閱操作細節或設計原因，請按各項的 <strong>「方法與原因」</strong>。勾選紀錄會自動儲存於本瀏覽器，關閉後重新開啟仍會保留。</p>

          <div class="sf-list">
            <div class="sf-item" data-sf-item="unbox_1">
              <div class="sf-item-row">
                <label class="sf-chk-wrap" aria-label="標記開箱第 1 項通過"><input type="checkbox" data-sf-chk="unbox_1"></label>
                <span class="sf-num">1</span>
                <div class="sf-main">
                  <div class="sf-title-line"><code>B10</code> 2 路繼電器模組（紅板 5V）</div>
                  <div class="sf-criteria">合格標準：① 跳帽撥至 <strong><code>H</code></strong>　② <strong>已拔除</strong> <code>JD-VCC</code> 跳帽　③ 備妥 2 支 <code>10kΩ</code> 下拉電阻</div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>將選擇跳帽插至 <code>H</code> 位，完全拔除 <code>JD-VCC</code> 跳帽；控制腳 <code>GPIO21</code> 與 <code>GPIO38</code> 各接一支 <code>10kΩ</code> 電阻至邏輯 <code>GND</code>。</p>
                      <p><strong>原因：</strong>高電平觸發（<code>H</code>）配合下拉電阻，可避免 <code>ESP32</code> 開機或重新啟動瞬間誤觸發補水泵；拔除 <code>JD-VCC</code> 則可隔離 <code>3.3V</code> 控制側與 <code>5V</code> 線圈供電，防止倒灌損壞主板。</p>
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
                  <div class="sf-criteria">合格標準：核對晶片絲印版本為 <strong><code>v1.1</code></strong>（<code>GPIO38</code> 嚴禁使用 RGB 燈庫）</div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>開箱時核對主板絲印版本；編寫程式時切勿呼叫 <code>neopixelWrite</code>、<code>rgbLedWrite</code> 或 <code>FastLED</code>。</p>
                      <p><strong>原因：</strong><code>v1.1</code> 的 <code>GPIO38</code> 負責控制 <code>K2</code> 主循環泵，但底層線路同時連接板載彩色 LED；呼叫 RGB 指令會直接干擾循環泵的開關狀態。</p>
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
                  <div class="sf-title-line"><code>B5</code> <code>DS18B20</code> 溫度探頭及轉接小板</div>
                  <div class="sf-criteria">合格標準：小板黑色貼片電阻印有 <strong><code>472</code></strong> 字樣（內置 <code>4.7kΩ</code> 上拉），統一接至 <code>3.3V</code></div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>以放大鏡或手機微距確認小板電阻標示 <code>472</code>（即 <code>47</code> 後加 2 個零，等於 <code>4,700Ω</code>），供電一律接至 <code>ESP32-S3</code> 板載 <code>3V3</code>。</p>
                      <p><strong>原因：</strong>訊號線必須具備 <code>4.7kΩ</code> 上拉電阻方可穩定讀取水溫；統一使用 <code>3.3V</code> 共地可防止 <code>5V</code> 訊號倒灌損壞主板。</p>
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
                  <div class="sf-criteria">合格標準：確認接至 <strong><code>3.3V</code></strong> 共地，短距離測試前 <code>120Ω</code> 終端電阻保持<strong>斷開</strong></div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>確認板面 <code>120Ω</code> 終端電阻維持預設斷開狀態；左排電源端子接至 <code>3V3</code> 及邏輯 <code>GND</code>。</p>
                      <p><strong>原因：</strong>隔離板使用 <code>3.3V</code> 供電可避免訊號過壓；控制箱內屬短距離通訊，毋須接上終端電阻。</p>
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
                  <div class="sf-criteria">合格標準：兩台水泵皆已備妥，<strong>白環（銀環）</strong>清晰可見（安裝時白環接 <code>+</code>）</div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>反向並聯於水泵兩端——<strong>白環（陰極）接正極 <code>+</code></strong>，全黑端（陽極）接負極 <code>−</code>。</p>
                      <p><strong>原因：</strong>水泵線圈斷電瞬間會產生反向高壓突波，續流二極管可即時吸收該電流，保護繼電器觸點；若極性接反則會造成直接短路。</p>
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
                    <summary class="sf-why-sum">方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>實試將兩條電源線插入電源供應器的兩孔插座，輕拉確認不會鬆脫，並檢查英規三腳插頭外殼是否完整無損。</p>
                      <p><strong>原因：</strong>確保符合香港 <code>BS 1363</code> 用電安全標準，並避免接觸不良在高電流下引致發熱。</p>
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
                  <div class="sf-criteria">合格標準：知悉 <strong><code>wago_5v</code> 已滿 5/5 孔</strong>（無備用孔；日後新增 5V 元件須另備接線夾）</div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>點算現有接線夾，<code>24V</code> 與 <code>12V</code> 正負極各用 4/5 孔（餘 1 孔），<code>5V</code> 已使用全部 5/5 孔。</p>
                      <p><strong>原因：</strong>嚴禁將兩條電線同時壓入同一個接線夾孔內，以免夾持不穩導致鬆脫或短路。</p>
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
            <strong>⚠ 安全守則：步驟 1 至 5 全程切勿插上 ESP32-S3 主板，待各項檢查全部合格後方可執行步驟 6。</strong>
          </div>

          <details class="sf-meter-guide" id="sfMeterGuide">
            <summary>萬用表入門：「蜂鳴檔（Beep 檔）／直流電壓檔（DCV）」操作說明</summary>
            <div class="sf-meter-body">
              <p><strong>錶筆插法固定：</strong>黑錶筆插入 <strong><code>COM</code></strong>，紅錶筆插入 <strong><code>VΩmA</code></strong>。</p>
              <div class="safety-table-wrap">
                <table class="safety-table" style="margin-top:4px">
                  <thead>
                    <tr>
                      <th style="width:140px">檔位名稱</th>
                      <th style="width:120px">面板符號</th>
                      <th>操作方法</th>
                      <th>判讀標準</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td><strong>蜂鳴檔（Beep 檔）</strong></td>
                      <td><code>•)))</code> 或二極管</td>
                      <td><strong>必須先斷電</strong>，將紅黑錶筆分別輕觸兩條待測導線。</td>
                      <td><strong>發出「嗶—」長聲</strong>表示導通（相連）；<br><strong>完全無聲</strong>表示斷開（不相連）。</td>
                    </tr>
                    <tr>
                      <td><strong>直流電壓檔（DCV）</strong></td>
                      <td><code>V⎓</code>（轉至 <code>20V</code> / <code>200V</code>）</td>
                      <td><strong>通電後量度</strong>，黑筆接觸負極 <code>GND</code>，紅筆接觸正極 <code>+</code>。</td>
                      <td>螢幕會顯示電壓讀數（例：<code>5.02</code> 即 <code>5.02V</code>）；若出現負號僅表示紅黑錶筆對調，不會損壞儀器。</td>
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
                    <input type="text" class="sf-input" data-sf-val="pwr_1" placeholder="實測結果（例：無長響）" aria-label="步驟 1 實測結果">
                  </div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>拔除牆身電源插頭，將萬用表轉至蜂鳴檔（Beep），逐組輕觸正極與對應 <code>GND</code>。</p>
                      <p><strong>原因：</strong>若導線意外短路，通電瞬間會產生大電流並燒毀保險絲；先行斷電檢查是最基本的安全保障。</p>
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
                  <div class="sf-criteria">合格標準：<code>24V ≈ 24V</code>、<code>12V ≈ 12V</code>、<code>5V ≈ 5.0V</code>；紅／綠導軌指示燈亮起</div>
                  <div class="sf-controls">
                    <input type="text" class="sf-input" data-sf-val="pwr_2" placeholder="例：24.1 / 12.0 / 5.02V" aria-label="步驟 2 實測電壓">
                  </div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>在未插上 <code>ESP32</code> 的狀態下，逐一開啟 <code>24V</code>、<code>12V</code> 及 <code>DDR-15G-5</code>（<code>5V</code>）電源，以 DCV 檔黑筆接負極、紅筆接正極量度。</p>
                      <p><strong>原因：</strong>若誤將 <code>12V</code> 或 <code>24V</code> 接入 <code>5V</code> 匯流排，主板將會立即損壞；空載先行量度可確保電壓正確。</p>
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
                  <div class="sf-criteria">合格標準：暫時抽出 <code>2A Fuse</code> → 對應指示燈<strong>熄滅</strong>；插回後<strong>重新亮起</strong></div>
                  <div class="sf-controls">
                    <input type="text" class="sf-input" data-sf-val="pwr_3" placeholder="例：兩路均正常" aria-label="步驟 3 實測結果">
                  </div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>分別打開兩組保險絲座，確認紅燈（24V）與綠燈（12V）立即熄滅，合回後確認重新亮起。</p>
                      <p><strong>原因：</strong>指示燈必須<strong>並聯</strong>於保險絲輸出端之後，以便日後保險絲熔斷時即時識別故障迴路。</p>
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
                    <summary class="sf-why-sum">方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>在未接入控制訊號的情況下，確認補水泵保持停止，主循環泵維持導通或運轉。</p>
                      <p><strong>原因：</strong>此為<strong>安全失效保護（Fail-Safe）</strong>設計：當控制板當機或斷訊時自動停止補水以防溢水，同時維持循環泵運轉以免水生生物缺氧。</p>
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
                  <div class="sf-criteria">合格標準：按下急停 → <strong>僅停止 <code>12V</code> 補水泵</strong>，<code>24V</code> 循環泵<strong>維持運轉</strong></div>
                  <div class="sf-controls">
                    <input type="text" class="sf-input" data-sf-val="pwr_4b" placeholder="例：僅停補水泵" aria-label="步驟 4b 實測結果">
                  </div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>按下紅色蘑菇頭急停掣，確認僅切斷 <code>12V</code> 補水迴路；完成後旋開復位。</p>
                      <p><strong>原因：</strong>急停掣只串接於補水泵，確保遇上漏水按下急停時，不會同時切斷維持生態運作的主循環系統。</p>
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
                  <div class="sf-criteria">合格標準：經過 <code>10kΩ + 10kΩ</code> 後，進入 <code>ADS1115</code> 前 <strong><code>≤ 2.55V</code></strong></div>
                  <div class="sf-controls">
                    <input type="text" class="sf-input" data-sf-val="pwr_5" placeholder="例：2.48V" aria-label="步驟 5 實測電壓">
                  </div>
                  <details class="sf-why">
                    <summary class="sf-why-sum">方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>以 DCV 檔量度兩支 <code>10kΩ</code> 電阻中點對邏輯 <code>GND</code> 的電壓，確認不高於 <code>2.55V</code>（ngspice 理論值為 <code>2.4988V</code>）。</p>
                      <p><strong>原因：</strong>pH 模組最高可輸出接近 <code>5V</code>，直接輸入 <code>3.3V</code> 的 <code>ADS1115</code> 會損壞晶片；經 2:1 分壓減半後，程式會自動 <strong>× 2</strong> 還原讀數。</p>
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
                    <summary class="sf-why-sum">方法與原因</summary>
                    <div class="sf-why-body">
                      <p><strong>方法：</strong>先拔除電源再插回主板與各 <code>3.3V</code> 模組；重新通電量度 <code>3V3</code> 腳位，並燒錄開機自檢程式確認 I²C（<code>0x48</code> / <code>0x68</code>）及感測器回應正常。</p>
                      <p><strong>原因：</strong>切勿帶電插拔零件，以免接觸瞬間產生火花或電壓波動損壞電子元件。</p>
                    </div>
                  </details>
                </div>
              </div>
            </div>
          </div>

          <p class="sf-stop-note"><strong>如任何步驟未能通過：</strong>請立即拔除 220V 電源插頭，拍攝現況照片並記錄萬用表讀數通知負責教師，再對照 <strong>Tab 2（2D 原理圖）</strong> 或 <strong>Tab 3（3D 裝箱圖）</strong> 檢查接線。</p>
        </div>

        <!-- Collapsed Advanced Reference: 4-Layer Verification Matrix (non-duplicate) -->
        <details class="sf-adv" id="sfAdvLayers">
          <summary>🛡️ 進階工程稽核：38/38 全覆蓋四層驗證架構</summary>
          <div class="sf-adv-body">
            <p>正規硬體工程不會只依賴單一模擬器（Wokwi 不包含工業電源供應器、導軌保險絲、RS485 ORP 探頭或實體防水水泵）。本專案採用 <strong>4 層互補驗證</strong>，確保 <strong>38 個元件與 73 條連線 100% 受控</strong>：</p>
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
  const saveBadge = document.getElementById("sfSaveBadge");
  const hintEl = document.getElementById("sfStatusHint");
  const btnExport = document.getElementById("sfBtnExport");
  const btnImport = document.getElementById("sfBtnImport");
  const fileInput = document.getElementById("sfImportFile");
  const btnReset = document.getElementById("sfBtnReset");
  const totalCount = chkEls.length;

  let state = { version: 1, updatedAt: "", checks: {}, values: {} };
  let hintTimer = null;

  function pad2(n) { return String(n).padStart(2, "0"); }

  function formatTime(iso) {
    try {
      const d = iso ? new Date(iso) : new Date();
      if (isNaN(d.getTime())) return "";
      return `${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
    } catch (_) {
      return "";
    }
  }

  function updateSaveBadge(msg) {
    if (!saveBadge) return;
    if (msg) {
      saveBadge.textContent = msg;
      return;
    }
    if (state.updatedAt) {
      const t = formatTime(state.updatedAt);
      saveBadge.textContent = t ? `已自動儲存（${t}）` : "已自動儲存於此裝置";
    } else {
      saveBadge.textContent = "已開啟本機自動儲存";
    }
  }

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
    } catch (_) {
      updateSaveBadge("此瀏覽器模式未能自動儲存");
    }
  }

  function saveState() {
    state.updatedAt = new Date().toISOString();
    try {
      localStorage.setItem(STORE_KEY, JSON.stringify(state));
      updateSaveBadge();
    } catch (_) {
      updateSaveBadge("儲存失敗，請使用匯出 JSON 備份");
    }
  }

  function syncFromDomAndSave() {
    chkEls.forEach((chk) => { state.checks[chk.dataset.sfChk] = chk.checked; });
    valEls.forEach((inp) => { state.values[inp.dataset.sfVal] = inp.value; });
    saveState();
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
    updateSaveBadge();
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

  // Safeguard persistence when user switches apps or leaves the page
  window.addEventListener("pagehide", syncFromDomAndSave);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") {
      syncFromDomAndSave();
    } else if (document.visibilityState === "visible") {
      loadState();
      renderState();
    }
  });
  window.addEventListener("pageshow", () => {
    loadState();
    renderState();
  });

  if (btnExport) {
    btnExport.addEventListener("click", () => {
      const d = new Date();
      const name = `pearl-tank-safety-checklist-${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}.json`;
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
      showHint("已匯出檢查紀錄 JSON 檔案", false);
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
          showHint("匯入失敗：無法讀取 JSON 檔案", true);
        }
      };
      reader.readAsText(file, "utf-8");
    });
  }

  if (btnReset) {
    btnReset.addEventListener("click", () => {
      if (!window.confirm("確定要重設全部 14 項勾選紀錄與實測數值嗎？")) return;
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
