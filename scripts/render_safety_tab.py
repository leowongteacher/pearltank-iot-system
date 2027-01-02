#!/usr/bin/env python3
"""
Reusable HTML/CSS fragment for Tab 3: "電阻、保護與安全指南"
inside docs/interactive-wiring-guide.html.

Guides non-engineering users on:
  - Which resistors/protections are mandatory vs recommended vs built-in
  - Critical relay trigger level confirmation (BOM B10 H-trigger + 10k pull-down & GPIO38 RGB ban)
  - Full 38/38 component coverage across the 4 verification layers
  - Clean one-click jump card to Tab 5 ("🔧 互動施工導覽") to avoid duplicate visuals
  - Standard schematic reading tips & 6-step zero-smoke multimeter SOP
"""

from __future__ import annotations

SAFETY_TAB_CSS = """
  .stage-safety {
    display: none;
    flex: 1;
    overflow-y: auto;
    background: #f8fafc;
    padding: 18px 22px 28px;
    color: var(--ink);
  }
  .stage-safety.active {
    display: block;
  }
  .safety-grid {
    display: grid;
    grid-template-columns: 1fr;
    gap: 14px;
    max-width: 1120px;
    margin: 0 auto;
  }
  .safety-card {
    background: #fff;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px 18px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    min-width: 0;
    overflow-wrap: break-word;
  }
  .safety-table-wrap {
    width: 100%;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
  }
  .safety-card h2 {
    margin: 0 0 8px;
    font-size: 15px;
    color: #0f172a;
    border-bottom: 2px solid var(--accent-soft);
    padding-bottom: 6px;
  }
  .safety-card p {
    margin: 6px 0;
    font-size: 12.5px;
    color: #334155;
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
  .alert-warn {
    background: #fef2f2;
    border: 1px solid #fca5a5;
    border-left: 4px solid #dc2626;
    border-radius: 8px;
    padding: 10px 12px;
    margin: 10px 0;
    font-size: 12.5px;
    color: #7f1d1d;
  }
  .sop-list {
    margin: 8px 0 0;
    padding-left: 20px;
    font-size: 12.5px;
  }
  .sop-list li {
    margin-bottom: 7px;
    color: #1e293b;
  }
  .sop-list code, .safety-table code {
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 4px;
    font-family: var(--font-mono);
    font-size: 11.2px;
  }
  .guide-cta-card {
    background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
    border: 2px solid #0284c7;
    border-radius: 12px;
    padding: 16px 20px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .guide-cta-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
  }
  .guide-cta-head h2 {
    margin: 0;
    font-size: 16px;
    color: #0c4a6e;
    border: none;
    padding: 0;
  }
  .guide-cta-main-btn {
    background: #0284c7;
    color: #ffffff;
    border: 1px solid #0369a1;
    border-radius: 9px;
    padding: 9px 18px;
    font-size: 13.5px;
    font-weight: 700;
    cursor: pointer;
    box-shadow: 0 4px 12px rgba(2, 132, 199, 0.28);
  }
  .guide-cta-main-btn:hover {
    background: #0369a1;
    border-color: #075985;
  }
  .guide-cta-steps {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 8px;
  }
  .guide-cta-step-btn {
    justify-content: flex-start;
    text-align: left;
    background: #ffffff;
    border: 1px solid #7dd3fc;
    color: #0f172a;
    border-radius: 8px;
    padding: 8px 11px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
  }
  .guide-cta-step-btn:hover {
    background: #bae6fd;
    border-color: #0284c7;
  }
  @media (max-width: 1120px) {
    .stage-safety { padding: 14px 14px 24px; }
  }
  @media (max-width: 640px) {
    .stage-safety { padding: 10px 10px 20px; }
    .safety-card { padding: 12px 13px; border-radius: 9px; }
    .safety-card h2 { font-size: 14px; line-height: 1.4; }
    .alert-warn { font-size: 11.8px; line-height: 1.5; padding: 9px 11px; }
    .safety-table { min-width: 520px; font-size: 11.2px; }
    .guide-cta-card { padding: 12px 13px; border-radius: 10px; }
    .guide-cta-head h2 { font-size: 14.5px; line-height: 1.4; }
    .guide-cta-main-btn { width: 100%; justify-content: center; font-size: 12.8px; }
    .guide-cta-steps { grid-template-columns: 1fr; }
  }
"""

SAFETY_TAB_HTML = """
    <div class="stage-safety" id="stageSafety">
      <div class="safety-grid">

        <div class="safety-card">
          <h2>一、到底需不需要額外加電阻？盒 B 電阻與被動保護零件總表</h2>
          <p>非工程背景最容易搞混「哪些電阻模組已經內置、哪些要自己焊／接」。請直接按以下三類核對：</p>

          <div class="alert-warn">
            <strong>⚠ 已確實定案安全核對（BOM B10 繼電器 ＋ BOM B1 ESP32-S3 v1.1 GPIO38）：</strong><br>
            1. <strong>繼電器觸發（B10，已確實）：</strong>定案選用「<strong>高／低電平可切換（H/L 跳線）款</strong>」，撥至<strong>高電平觸發（H）</strong>，並在 <code>GPIO21 (IN1)</code>、<code>GPIO38 (IN2)</code> 對<code>邏輯 GND</code> 各加一顆 <strong><code>10kΩ（1/4W）</code> 下拉電阻</strong>（確保開機／燒錄瞬間絕不誤觸發補水泵）。若實物為純低電平款，<strong>必須拔除 <code>JD-VCC</code> 跳帽</strong>，改由 <code>3.3V</code> 供控制側 <code>VCC</code>、<code>5V</code> 供線圈 <code>JD-VCC</code>。<br>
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
                <td><strong>不可省略！</strong>pH 板吃 5V，最高輸出可達 5V；分壓後壓至 <code>≤ 2.50V</code>（ngspice 實算 <code>2.4988V</code>）保護 3.3V ADC。可選於 <code>AIN0</code> 對 <code>GND</code> 並聯一顆 <code>0.1µF</code> 陶瓷電容抗干擾。</td>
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
                <td>僅限使用「帶轉接模組／小板」款式。<strong>⚠️ 若剪掉小板只接裸線（紅黃黑）</strong>，必須自行在 <code>DQ</code> 與 <code>3.3V</code> 之間加裝 <code>4.7kΩ</code> 上拉電阻。</td>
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
                <td>3.3V/5V 自動流向免接 DE/RE；左排上→下 <code>VCC/TXD/RXD/GND</code>、右排 <code>A+/B-/PE</code>，板載 <code>120Ω</code> 終端電阻<strong>預設斷開（須焊點選啟）</strong>。<br><span style="color:#b45309"><strong>小提醒：</strong>實測讀不到 ORP 時優先對調 TXD/RXD。</span></td>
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

        <div class="guide-cta-card">
          <div class="guide-cta-head">
            <div>
              <h2>二、由零開始施工、實景裝機與 6 項安全剖面圖解 → 已整合至獨立 Tab 5</h2>
              <p style="margin:4px 0 0;font-size:12.5px;color:#0369a1">包含學校珍珠缸上下實景剖面、尼龍隔離柱、冷壓端子壓接、EMI 左側走線、TDS 禁水紅線、U 型滴水彎與 6 步進度驗收（支援「✓ 正確做法 vs ✗ 常見錯誤」互動對照）。</p>
            </div>
            <button type="button" class="guide-cta-main-btn" id="btnJumpGuideFromSafety" onclick="switchViewTab('guide')">🔧 前往 Tab 5 互動施工導覽 →</button>
          </div>
          <div class="guide-cta-steps">
            <button type="button" class="guide-cta-step-btn" onclick="switchViewTab('guide');window.pearlGuideGoStep?.(0)">Step 1｜開箱點料與極性核對</button>
            <button type="button" class="guide-cta-step-btn" onclick="switchViewTab('guide');window.pearlGuideGoStep?.(1)">Step 2｜雙排箱體與尼龍隔離柱</button>
            <button type="button" class="guide-cta-step-btn" onclick="switchViewTab('guide');window.pearlGuideGoStep?.(2)">Step 3｜冷壓端子與 EMI 左側走線</button>
            <button type="button" class="guide-cta-step-btn" onclick="switchViewTab('guide');window.pearlGuideGoStep?.(3)">Step 4｜未插 ESP32 萬用表空載試工</button>
            <button type="button" class="guide-cta-step-btn" onclick="switchViewTab('guide');window.pearlGuideGoStep?.(4)">Step 5｜上方珍珠缸探頭架＋滴水彎</button>
            <button type="button" class="guide-cta-step-btn" onclick="switchViewTab('guide');window.pearlGuideGoStep?.(5)">Step 6｜插回 ESP32 開機與 72h 測試</button>
          </div>
        </div>

        <div class="safety-card">
          <h2>三、為何 Wokwi 模擬器只有部分元件？38/38 全覆蓋四層驗證架構</h2>
          <p>業界正規硬體工程不會只靠單一模擬器（像 Wokwi 這類教學模擬器本身不包含工業火牛、導軌保險絲、RS485 ORP 探頭或實體防水水泵）。本專案已改用 <strong>4 層互補驗證</strong>，確保 <strong>38 個元件與 73 條連線 100% 受控</strong>：</p>
          <div class="safety-table-wrap">
          <table class="safety-table">
            <thead>
              <tr>
                <th style="width:160px">驗證層級</th>
                <th style="width:130px">元件覆蓋</th>
                <th style="width:200px">負責腳本／工具</th>
                <th>實際幫你檢查了什麼？</th>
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
                <td>用真實電路方程式計算正常／斷保險絲的指示燈電壓（<code>23.85V/0V</code>、<code>11.90V/0V</code>）與 pH 5.0V 分壓輸出（<code>2.4988V ≤ 3.3V</code>）。</td>
              </tr>
              <tr>
                <td><span class="pill pill-blue">第 3 層：互動模擬</span></td>
                <td>ESP32-S3 + 感測 + 繼電器 + 24V/12V 燈光等效迴路</td>
                <td><code>wokwi-cli</code> / IDE<br>（<code>wokwi/diagram.json</code>）</td>
                <td>真實執行 ESP32-S3 韌體，驗證開機 <code>NO=OFF / NC=ON</code>、I²C 掃描、超聲波／1-Wire 腳位、急停開關，以及 24V/12V 保險絲與並聯燈互動演示。</td>
              </tr>
              <tr>
                <td><span class="pill pill-blue">第 4 層：圖面幾何</span></td>
                <td><strong>38 / 38 元件</strong><br>73 / 73 線束</td>
                <td><code>test_html_schematic.py</code><br>（2D 原理圖 + 3D 分區實物走線）</td>
                <td>確保網頁上的電壓資料與 SSOT 完全一致、零斜線、零穿越方塊、Zone ⑤ 嚴格零重疊、零文字溢出與離線資源完整。</td>
              </tr>
            </tbody>
          </table>
          </div>
        </div>

        <div class="safety-card">
          <h2>四、正規電路圖讀法與「零炸板」6 步萬用表文字速查 SOP</h2>
          <p><strong>看圖口訣（30 秒掌握正規原則）：</strong>① <strong>由左至右讀電源</strong>（火牛 → 保險絲 → 並聯指示燈 → 負載）；② <strong>認清 5 個獨立「地」</strong>（24V 燈光、12V/ORP、邏輯 5V+3.3V、補水泵、循環泵絕不可亂接在一起）；③ <strong>保險絲永遠串在最前面</strong>，指示燈永遠<strong>並聯</strong>在保險絲之後；④ <strong>每次改接線只改 <code>hardware/wiring.yaml</code></strong>，再執行 <code>python scripts/run_full_audit.py</code> 產出最新報告。</p>
          <ol class="sop-list">
            <li><strong>斷電目視與導通測試（未插 ESP32-S3 前）：</strong>用萬用表「蜂鳴檔」確認 24V <code>+</code>/<code>−</code>、12V <code>+</code>/<code>−</code>、5V <code>+</code>/<code>GND</code> 之間皆<strong>無短路</strong>，且 5 個獨立接地域彼此<strong>不通</strong>。</li>
            <li><strong>核對 <code>1N5408</code> 白環方向：</strong>確認兩台水泵上的二極管<strong>有銀色／白色環的一端</strong>接水泵正極（<code>+</code>）。</li>
            <li><strong>空載上電量電壓（仍未插 ESP32-S3）：</strong>打開 <strong><code>GST36B24-P1J</code></strong>（已核實 B23 35cm 燈棒 <code>10W×2 = 20W</code>，負載 56.2%，餘裕充足）與 <strong><code>GST25B12-P1J</code></strong>，確認導軌指示燈亮起；用萬用表 DC 電壓檔量得 <code>24V (±0.5V)</code>、<code>12V (±0.3V)</code>、以及 <code>DDR-15G-5</code> 輸出 <strong><code>5.0V (±0.15V)</code></strong>。</li>
            <li><strong>測試保險絲與水泵安全預設：</strong>拔出 2A 保險絲，確認對應指示燈立即熄滅後插回。在繼電器未觸發狀態下，量 <code>NO1</code> 應斷開（補水泵不動）、<code>NC2</code> 應導通（循環泵轉動）；按下 <code>LA38</code> 急停確認只停補水泵、不停主循環泵。</li>
            <li><strong>測試 pH 分壓安全電壓：</strong>把 <code>pH-4502C</code> 接上 5V（不插 ADC），用萬用表量分壓輸出點對邏輯 <code>GND</code>，確認 <strong><code>≤ 2.55V</code></strong>（絕對低於 3.3V）。</li>
            <li><strong>斷電插回 ESP32-S3 正式上電：</strong>先拔電源再插上 ESP32-S3 與全部 3.3V 模組，重新通電後量測板載 <code>3V3</code> 腳為 <code>3.30V (±0.1V)</code>，並以串口讀取 I²C（<code>0x48</code>/<code>0x68</code>）、DS18B20 與超聲波數值，連續觀察 72 小時穩定性。</li>
          </ol>
        </div>

      </div>
    </div>
"""
