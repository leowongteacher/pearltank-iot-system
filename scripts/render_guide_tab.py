"""
Standalone Tab 5 ("🔧 互動施工導覽") for docs/interactive-wiring-guide.html.

Unified architecture (Zero duplication with Tab 2):
  1. Directly reuses Tab 2's window.__PEARL_3D_SHARED__ (LAYOUT_3D, buildComponent3D,
     computeWire3DPoints, loadOfflineTexture) so every part position & wire matches Tab 2 100%!
  2. Full CAD mouse controls matching Tab 2:
     Left-click select · Right-drag rotate · Middle-drag pan · Wheel zoom (locked, never scrolls page)
  3. 10 practical incremental build steps (Step 1, 2, 3, 4a–4f, 5):
     - Step 1–3: Box B empty shell -> 6 DIN parts -> 6 WAGO + nylon standoffs + 7 core backplate parts
     - Step 4a–4f: Soldering prep -> 24V Lighting -> 12V→5V No-load test (ESP32 removed) ->
                   3.3V & Internal signals -> Pump Relays & E-stop -> 5 External tank probes
     - Step 5: School Real-Site 3D Pearl Tank (lazy-built on demand)
  4. Keeps fast cold-start rendering (<250ms under software WebGL) via lazy builders + shared image cache.
"""

from __future__ import annotations

GUIDE_TAB_CSS = """
  .stage-guide {
    display: none;
    flex: 1 1 auto;
    min-width: 0;
    min-height: 0;
    height: 100%;
    overflow: hidden;
    background: linear-gradient(180deg, #f8fafc 0%, #eef2f6 100%);
    padding: 10px 14px 12px;
  }
  .stage-guide.active {
    display: flex;
    flex-direction: column;
  }
  .guide-shell {
    flex: 1 1 auto;
    min-height: 0;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .guide-hero {
    flex: 0 0 auto;
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 12px;
    padding: 9px 14px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .guide-hero-title h2 {
    margin: 0;
    font-size: 15.2px;
    color: #0f172a;
    display: flex;
    align-items: center;
    gap: 7px;
  }
  .guide-hero-title p {
    margin: 2px 0 0;
    font-size: 11.3px;
    color: #475569;
  }
  .guide-progress-bar-wrap {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }
  .guide-prog-pill {
    background: #eff6ff;
    border: 1px solid #93c5fd;
    color: #1d4ed8;
    font-size: 11.2px;
    font-weight: 700;
    padding: 4px 9px;
    border-radius: 999px;
  }
  .guide-bar-track {
    width: 96px;
    height: 7px;
    border-radius: 999px;
    background: #e2e8f0;
    overflow: hidden;
  }
  .guide-bar-fill {
    height: 100%;
    width: 0%;
    background: linear-gradient(90deg, #0ea5e9, #10b981);
    transition: width 0.25s ease;
  }
  .guide-tool-btn {
    padding: 4px 9px;
    border-radius: 7px;
    border: 1px solid #cbd5e1;
    background: #f8fafc;
    color: #0f172a;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
  }
  .guide-tool-btn:hover { background: #e2e8f0; }
  .guide-tool-btn.danger { color: #b91c1c; border-color: #fca5a5; background: #fef2f2; }
  .guide-tool-btn.danger:hover { background: #fee2e2; }

  .guide-stepper {
    flex: 0 0 auto;
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    gap: 5px;
  }
  @media (max-width: 1280px) {
    .guide-stepper { grid-template-columns: repeat(5, minmax(0, 1fr)); }
  }
  @media (max-width: 1120px) {
    .stage-guide { height: auto; overflow-y: auto; padding: 10px; }
    .guide-main-grid { overflow: visible; }
    .guide-stepper { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .guide-stage-3d { min-height: 380px; height: 52vh; max-height: 560px; }
    .side-guide-panel { max-height: none; overflow-y: visible; }
  }
  @media (max-width: 640px) {
    .stage-guide { padding: 8px; }
    .guide-hero { padding: 8px 10px; gap: 6px; border-radius: 10px; }
    .guide-hero-title h2 { font-size: 13.8px; }
    .guide-hero-title p { font-size: 10.6px; }
    .guide-stepper {
      display: flex;
      flex-wrap: nowrap;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
      gap: 6px;
      padding-bottom: 3px;
    }
    .guide-stepper::-webkit-scrollbar { display: none; }
    .guide-step-chip { flex: 0 0 112px; padding: 6px 8px; }
    .guide-card { padding: 8px 10px; border-radius: 10px; }
    .guide-visual-head { gap: 5px; }
    .guide-visual-head h3 { font-size: 12px; }
    .guide-cam-btns {
      flex-wrap: nowrap;
      overflow-x: auto;
      max-width: 100%;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
    }
    .guide-cam-btns::-webkit-scrollbar { display: none; }
    .guide-cam-btn { flex: 0 0 auto; white-space: nowrap; min-height: 30px; font-size: 10.8px; }
    .guide-stage-3d { min-height: 300px; height: 48vh; max-height: 430px; }
    .guide-3d-hud { display: none; }
    .guide-3d-badge { font-size: 10px; padding: 3px 8px; max-width: calc(100% - 16px); }
    .guide-caption { font-size: 11px; padding: 6px 8px; }
  }
  .guide-step-chip {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 1px;
    padding: 5px 7px;
    border-radius: 8px;
    border: 1px solid #cbd5e1;
    background: #ffffff;
    cursor: pointer;
    text-align: left;
    transition: all 0.14s ease;
    min-width: 0;
  }
  .guide-step-chip:hover { border-color: #38bdf8; background: #f0f9ff; }
  .guide-step-chip.active {
    border-color: #0284c7;
    background: #e0f2fe;
    box-shadow: 0 2px 8px rgba(2, 132, 199, 0.16);
  }
  .guide-step-chip.done { border-color: #16a34a; background: #f0fdf4; }
  .guide-step-chip .gsc-num { font-size: 9.4px; font-weight: 800; color: #0284c7; }
  .guide-step-chip.done .gsc-num { color: #15803d; }
  .guide-step-chip .gsc-label {
    font-size: 10.6px;
    font-weight: 700;
    color: #0f172a;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    width: 100%;
  }

  .guide-main-grid {
    flex: 1 1 auto;
    min-height: 0;
    display: grid;
    grid-template-columns: 1fr;
    gap: 10px;
    overflow: hidden;
  }
  .side-guide-panel {
    display: none;
    flex: 0 1 auto;
    min-height: 0;
    max-height: 440px;
    flex-direction: column;
    gap: 8px;
    padding: 12px 13px;
    overflow-y: auto;
  }
  .side-guide-panel.active { display: flex; }
  .guide-card {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 12px;
    padding: 10px 12px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    display: flex;
    flex-direction: column;
    gap: 8px;
    min-height: 0;
    overflow: hidden;
  }
  .guide-card.guide-step-detail {
    overflow-y: auto;
  }
  .guide-visual-head {
    flex: 0 0 auto;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
  }
  .guide-visual-head h3 { margin: 0; font-size: 13px; color: #0f172a; }
  .guide-cam-btns { display: flex; gap: 5px; flex-wrap: wrap; }
  .guide-cam-btn {
    padding: 3px 9px;
    border-radius: 6px;
    border: 1px solid #cbd5e1;
    background: #f8fafc;
    color: #334155;
    font-size: 11px;
    font-weight: 700;
    cursor: pointer;
  }
  .guide-cam-btn:hover { background: #e0f2fe; border-color: #38bdf8; color: #0369a1; }
  .guide-cam-btn.active { background: #0f172a; border-color: #0f172a; color: #ffffff; }

  .guide-stage-3d {
    position: relative;
    flex: 1 1 auto;
    min-height: 280px;
    width: 100%;
    border-radius: 10px;
    border: 1px solid #cbd5e1;
    background: radial-gradient(circle at 50% 35%, #ffffff 0%, #e2e8f0 100%);
    overflow: hidden;
    touch-action: none;
    -webkit-user-select: none;
    user-select: none;
  }
  .guide-stage-3d canvas {
    display: block;
    width: 100%;
    height: 100%;
    touch-action: none;
    -webkit-user-select: none;
    user-select: none;
  }
  .guide-3d-hud {
    position: absolute;
    left: 10px;
    bottom: 8px;
    background: rgba(15, 23, 42, 0.80);
    color: #f8fafc;
    font-size: 10.4px;
    padding: 4px 9px;
    border-radius: 7px;
    pointer-events: none;
  }
  .guide-3d-badge {
    position: absolute;
    top: 8px;
    left: 8px;
    background: rgba(2, 132, 199, 0.92);
    color: #ffffff;
    font-size: 11px;
    font-weight: 700;
    padding: 4px 10px;
    border-radius: 7px;
    pointer-events: none;
  }

  .guide-caption {
    flex: 0 0 auto;
    font-size: 11.3px;
    line-height: 1.42;
    padding: 7px 10px;
    border-radius: 8px;
    background: #f0f9ff;
    border: 1px solid #bae6fd;
    color: #0c4a6e;
  }
  .guide-step-detail h3 { margin: 0; font-size: 14.2px; color: #0f172a; line-height: 1.35; }
  .guide-sec-label {
    font-size: 11px;
    font-weight: 700;
    color: #475569;
    margin: 4px 0 0;
    letter-spacing: 0.02em;
  }
  .guide-notes-box {
    font-size: 11.4px;
    line-height: 1.48;
    padding: 7px 10px;
    border-radius: 8px;
    background: #fffbeb;
    border: 1px solid #fcd34d;
    color: #92400e;
  }
  .guide-notes-box ul {
    margin: 3px 0 0;
    padding-left: 16px;
  }
  .guide-notes-box li { margin-bottom: 3px; }
  .guide-notes-box li:last-child { margin-bottom: 0; }
  .guide-reason-box {
    font-size: 11.3px;
    line-height: 1.48;
    padding: 7px 10px;
    border-radius: 8px;
    background: #f0f9ff;
    border: 1px solid #bae6fd;
    color: #0c4a6e;
  }
  .guide-wire-stat {
    display: inline-block;
    margin-top: 2px;
    padding: 3px 8px;
    border-radius: 6px;
    background: #e0f2fe;
    color: #0369a1;
    font-size: 10.9px;
    font-weight: 700;
    font-family: var(--font-mono);
  }
  .guide-checklist { display: flex; flex-direction: column; gap: 5px; margin-top: 2px; }
  .guide-check-item {
    display: flex;
    align-items: flex-start;
    gap: 7px;
    padding: 6px 8px;
    border-radius: 8px;
    border: 1px solid #e2e8f0;
    background: #f8fafc;
    cursor: pointer;
    font-size: 11.7px;
    line-height: 1.45;
    color: #1e293b;
  }
  .guide-check-item:hover { background: #f1f5f9; border-color: #94a3b8; }
  .guide-check-item.checked { background: #f0fdf4; border-color: #86efac; color: #14532d; }
  .guide-check-item input[type="checkbox"] { margin-top: 2px; width: 14px; height: 14px; accent-color: #16a34a; cursor: pointer; flex: 0 0 auto; }
  .guide-step-num {
    font-family: var(--font-mono);
    font-weight: 700;
    color: #0369a1;
    flex: 0 0 auto;
    min-width: 16px;
  }
  .guide-check-item.checked .guide-step-num { color: #15803d; }
  .guide-nav-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-top: auto;
    padding-top: 8px;
    border-top: 1px solid #e2e8f0;
  }
  .guide-nav-row button {
    padding: 6px 13px;
    border-radius: 8px;
    border: 1px solid #cbd5e1;
    background: #ffffff;
    color: #0f172a;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
  }
  .guide-nav-row button.primary { background: #0284c7; border-color: #0284c7; color: #ffffff; }
  .guide-nav-row button.primary:hover { background: #0369a1; }
  .guide-nav-row button:disabled { opacity: 0.4; cursor: not-allowed; }
"""

GUIDE_TAB_HTML = """
    <div class="stage-guide" id="stageGuide" aria-label="3D 逐步互動施工導覽">
      <div class="guide-shell">
        <div class="guide-hero">
          <div class="guide-hero-title">
            <h2>🔧 3D 逐步互動施工導覽（共用 Tab 2 統一佈局與走線 · 13 步拆細）</h2>
            <p>100% 共用 Tab 2 座標、真實貼圖與正交線道（零接線誤差）；附 Step 4g 上方 4 探頭＋B42 防水箱實體安裝與排序專圖，支援完整 CAD 滑鼠操作。</p>
          </div>
          <div class="guide-progress-bar-wrap">
            <div class="guide-bar-track"><div class="guide-bar-fill" id="guideBarFill"></div></div>
            <span class="guide-prog-pill" id="guideProgPill">進度 0 / 33</span>
            <button type="button" class="guide-tool-btn" id="btnGuideExport">匯出進度</button>
            <button type="button" class="guide-tool-btn" id="btnGuideImport">匯入進度</button>
            <input type="file" id="guideImportFile" accept="application/json,.json" hidden>
            <button type="button" class="guide-tool-btn danger" id="btnGuideReset">重置</button>
            <button type="button" class="guide-tool-btn" onclick="switchViewTab('3d')">返回 Tab 2</button>
          </div>
        </div>

        <div class="guide-stepper" id="guideStepper"></div>

        <div class="guide-main-grid">
          <section class="guide-card">
            <div class="guide-visual-head">
              <h3 id="guideVisualTitle">3D 裝箱即時預覽（共用 Tab 2 引擎）</h3>
              <div class="guide-cam-btns">
                <button type="button" class="guide-cam-btn active" id="btnGuideToggleBox">箱體外框：開</button>
                <button type="button" class="guide-cam-btn" data-gcam="front">正面</button>
                <button type="button" class="guide-cam-btn" data-gcam="angle">斜角</button>
                <button type="button" class="guide-cam-btn" data-gcam="reset">自動對焦</button>
              </div>
            </div>
            <div class="guide-stage-3d" id="guideStage3d">
              <div class="guide-3d-badge" id="guide3dBadge">Step 1 / 10</div>
              <div class="guide-3d-hud">操作：<strong>左鍵／點一下選取零件</strong> · <strong>右鍵／單指拖曳旋轉</strong> · <strong>中鍵平移</strong> · <strong>雙指捏合縮放與平移</strong> · 滾輪縮放</div>
            </div>
            <div class="guide-caption" id="guideCaption"></div>
          </section>
        </div>
      </div>
    </div>
"""

GUIDE_SIDEBAR_HTML = """
    <section class="panel side-guide-panel guide-step-detail" id="sideGuidePanel">
      <div class="panel-title" style="margin:-12px -13px 4px;border-radius:10px 10px 0 0">
        <span>🔧 當前施工步驟與檢核</span>
        <span id="guideStepMeta" style="font-size:11px;color:#475569;font-family:var(--font-mono)"></span>
      </div>
      <h3 id="guideStepTitle"></h3>
      <div id="guideWireStatWrap"></div>
      <div class="guide-checklist" id="guideChecklist"></div>
      <div class="guide-notes-box" id="guideStepNotes"></div>
      <div class="guide-reason-box" id="guideStepReason"></div>
      <div class="guide-nav-row">
        <button type="button" id="btnGuidePrev">← 上一步</button>
        <button type="button" class="primary" id="btnGuideNext">下一步 →</button>
      </div>
    </section>
"""

GUIDE_TAB_JS = """
(function initPearlGuideTab() {
  const STORAGE_KEY = "pearl_tank_guide_progress_v2";
  const stage = document.getElementById("stageGuide");
  const container3d = document.getElementById("guideStage3d");
  if (!stage || !container3d) return;

  const DIN_IDS = ["fuse_24v", "led_ind_24v", "fuse_12v", "led_ind_12v", "ddr_15g_5", "wago_gnd_logic"];
  const WAGO_IDS = ["wago_24v_pos", "wago_24v_neg", "wago_12v_pos", "wago_12v_neg", "wago_5v", "wago_3v3"];
  const BACKPLATE_IDS = ["ds3231", "ads1115", "ph_divider", "esp32_s3", "relay_2ch", "estop_la38", "rs485_mod"];
  const INTERNAL_IDS = DIN_IDS.concat(WAGO_IDS, BACKPLATE_IDS); // 19 internal Box B parts
  const LIGHT_EXT_IDS = ["psu_24v_light", "sw_light_1", "sw_light_2", "soft_start_1", "soft_start_2", "led_bar_1", "led_bar_2"];
  const PUMP_EXT_IDS = ["psu_pump1", "pump1_topup", "diode_d1", "psu_pump2", "pump2_circ", "diode_d2", "a02yyuw"];
  const SENSOR_EXT_IDS = ["tds_sen0244", "ph_4502c", "orp_sensor", "ds18b20"];

  // Exact non-overlapping wire groups (15 + 11 + 17 + 17 + 13 = 73/73 wires)
  const W_4B_LIGHT = ["W01","W02","W03","W04","W05","W06","W07","W08","W09","W10","W11","W12","W13","W14","W73"];
  const W_4C_POWER = ["W15","W16","W17","W18","W19","W20","W21","W24","W25","W26","W27"];
  const W_4D_LOGIC = ["W28","W31","W34","W35","W36","W37","W38","W39","W44","W45","W46","W47","W48","W49","W53","W54","W58"];
  const W_4E_PUMPS = ["W42","W43","W51","W52","W60","W61","W62","W63","W64","W65","W66","W67","W68","W69","W70","W71","W72"];
  const W_4F_SENS  = ["W22","W23","W29","W30","W32","W33","W40","W41","W50","W55","W56","W57","W59"];

  const CUM_4B = W_4B_LIGHT;
  const CUM_4C = CUM_4B.concat(W_4C_POWER);
  const CUM_4D = CUM_4C.concat(W_4D_LOGIC);
  const CUM_4E = CUM_4D.concat(W_4E_PUMPS);
  const CUM_4F = CUM_4E.concat(W_4F_SENS); // 73/73

  const GUIDE_STEPS = [
    {
      code: "1",
      short: "空箱鑽孔",
      title: "Step 1｜準備 IP65 箱體與箱底鑽孔",
      wireNote: "本步不接線（0 / 73）",
      notes: [
        "嚴禁於箱頂或左右側壁開孔，所有防水接頭一律開在箱底。",
        "鑽孔後必須以吸塵機／軟刷徹底清走金屬碎屑並確認乾燥。",
        "右側感測線束預留 2 個箱底孔（孔 1：pH/TDS 類比 6 線；孔 2：DS18B20/ORP 數位+12V 7 線）。"
      ],
      reason: "先鑽孔後裝件可杜絕鐵屑短路；僅箱底進線配合 U 型滴水彎可防止水滴沿線倒流入箱，分 2 孔則避免高頻／12V 雜訊干擾類比探頭。",
      cam: { theta: 0.24, phi: 1.32, radius: 56, tx: 0.0, ty: -1.6, tz: 1.5 },
      caption: "步驟 1：只展示空 IP65 箱體、金屬底板與箱底一字排開的防水接頭孔位（零頂部／側壁開孔）。",
      mode: "box",
      showComps: [],
      highlightComps: [],
      showWires: [],
      newWires: [],
      showStandoffs: false,
      espRemoved: false,
      checks: [
        "檢查 300×300×170 mm IP65 透明門箱體與金屬安裝底板平整無毛刺",
        "於箱底標記並鑽好所有防水接頭孔位（含右側感測 2 孔）",
        "徹底吸走箱內鐵屑並保持乾燥，才開始安裝導軌與零件"
      ]
    },
    {
      code: "2a",
      short: "鎖 DIN 導軌",
      title: "Step 2a｜鎖固 35mm 開槽 C45 DIN 導軌與保護套",
      wireNote: "本步不接線（0 / 73）",
      notes: [
        "確認 25 cm 黃鋅開槽 C45 鋼導軌（厚 1 mm）水平鎖固於下排底板，用 M4 螺絲穿過長圓孔固定至少 3 點。",
        "兩端必須套上黑色 U 型末端保護套（B20），防止施工及日後檢修劃傷手或磨破電線外皮。",
        "預留左右各 ≥10 mm 空間供終端固定件鎖固。"
      ],
      reason: "先精準固定開槽導軌可讓所有導軌元件排成直線且承重穩固，黃鋅防腐塗層在潮濕魚缸底櫃環境比普通鐵軌更耐用。",
      cam: { theta: 0.04, phi: 1.48, radius: 34, tx: 0.0, ty: -9.6, tz: 1.6 },
      caption: "步驟 2a：展示真實 35mm 黃鋅開槽 C45 導軌與兩端黑色保護套（尚未卡裝零件）。",
      mode: "box",
      showDinRail: true,
      highlightDinRail: true,
      showComps: [],
      highlightComps: [],
      showWires: [],
      newWires: [],
      showStandoffs: false,
      espRemoved: false,
      checks: [
        "將 25 cm 35mm 黃鋅開槽 C45 導軌水平鎖固於金屬底板下排（確認無晃動）",
        "導軌兩端套緊黑色末端保護套（B20）防割手與磨線",
        "確認導軌左右與箱壁間距足夠容納電源線垂直進入"
      ]
    },
    {
      code: "2b",
      short: "保護與降壓件",
      title: "Step 2b｜卡裝 24V/12V 保護件與隔離降壓（5 件）",
      wireNote: "本步不接線（0 / 73）",
      notes: [
        "由左至右依序卡上：24V 2A 保險絲座 → 24V 紅色指示燈 → 12V 2A 保險絲座 → 12V 綠色指示燈 → DDR-15G-5 隔離降壓。",
        "RT18-32X 保險絲座電線由頂／底部方孔垂直插入；JD9 單迴路指示燈的 1(+) 左下與 2(−) 右下雙孔並排於底部，正面十字螺絲只作壓緊。",
        "DDR-15G-5 絲印必須朝外，嚴格保持「下入 12V、上出 5V」。"
      ],
      reason: "先固定最重且高的保護件與降壓器可避免後續裝配線時撞壞精密 PCB；下排 DDR-15G-5 頂部 5V 可直線向上接入中排 +5V 分線排。",
      cam: { theta: 0.04, phi: 1.48, radius: 30, tx: -5.2, ty: -9.6, tz: 2.2 },
      caption: "步驟 2b：5 件保護與降壓件卡裝於真實開槽 DIN 導軌（藍色框標示本步新增）。",
      mode: "box",
      showDinRail: true,
      showComps: ["fuse_24v", "led_ind_24v", "fuse_12v", "led_ind_12v", "ddr_15g_5"],
      highlightComps: ["fuse_24v", "led_ind_24v", "fuse_12v", "led_ind_12v", "ddr_15g_5"],
      showWires: [],
      newWires: [],
      showStandoffs: false,
      espRemoved: false,
      checks: [
        "依序卡上 24V/12V 2A 保險絲座及紅（24V）／綠（12V）指示燈，確認底部卡扣咬實導軌",
        "確認 RT18-32X 內已裝入 2A 陶瓷熔芯（切勿誤裝 32A）",
        "卡上 DDR-15G-5 並確認絲印朝外（下入 12V、上出 5V）"
      ]
    },
    {
      code: "2c",
      short: "CMK420 組裝",
      title: "Step 2c｜拼裝 CMK420 20 孔共地匯流排",
      wireNote: "下排 6 / 6 導軌件就位（0 / 73 線）",
      notes: [
        "① 將 10 只灰色 CMK420 免螺絲單體（上下各 1 個藍色撥片手柄）緊貼卡上導軌右側。",
        "② 在正中央溝槽垂直壓入「紅色 10 位連接條」，一次過把上下 20 孔全部並聯導通成單一邏輯 GND 匯流排。",
        "③ 左右兩側卡緊灰色導軌固定件並鎖緊螺絲，防止插線時整排滑動。",
        "④ 接線策略：上排 10 孔就近接箱內邏輯線（7 條），下排 10 孔接底部出箱外線（4 條），一孔一線餘 9 孔備用。"
      ],
      reason: "利用 CMK420 實物「上 10＋下 10＋中央紅連接條」結構，可令箱內 GND 線不必繞到導軌下方再折返，徹底杜絕黑線橫穿保險絲底部的混亂視覺。",
      cam: { theta: 0.04, phi: 1.48, radius: 19, tx: 8.6, ty: -9.6, tz: 1.8 },
      caption: "步驟 2c：CMK420 20 孔真實組裝特寫（10 只灰色單體＋上下藍撥片＋中央紅色 10 位連接條＋兩側固定件）。",
      mode: "box",
      showDinRail: true,
      showComps: DIN_IDS,
      highlightComps: ["wago_gnd_logic"],
      showWires: [],
      newWires: [],
      showStandoffs: false,
      espRemoved: false,
      checks: [
        "10 只灰色 CMK420 單體緊貼卡上導軌右側（上下藍色手柄對齊）",
        "於正中央插槽壓實紅色 10 位連接條，萬用表蜂鳴檔確認第 1 孔至第 10 孔上下全導通",
        "鎖緊左右兩側灰色固定件螺絲，確認整排 20 孔穩固不滑動"
      ]
    },
    {
      code: "3",
      short: "底板與隔離柱",
      title: "Step 3｜安裝中排 6 顆 221-415 與上排 7 件核心板件",
      wireNote: "箱內 19 / 19 零件就位（0 / 73 線）",
      notes: [
        "所有 PCB 四角必墊 5–10 mm 尼龍絕緣柱，嚴禁直接貼金屬底板鎖螺絲。",
        "中排 6 顆 221-415 端子不可遮擋 DDR-15G-5 頂部散熱與出線。",
        "預先將繼電器跳帽設於 H（高電平觸發），LA38 急停接常閉紅座 (11/12)。"
      ],
      reason: "金屬底板具導電性，尼龍柱是防底板短路紅線；將繼電器與急停靠左對齊水泵、pH/TDS 移至箱外 B42，可讓箱內走線最短且零雜亂。",
      cam: { theta: 0.04, phi: 1.48, radius: 44, tx: 0.0, ty: 0.2, tz: 1.8 },
      caption: "步驟 3：箱內全部 19 件零件（6 DIN 下排 + 6 顆 221-415 中排 + 7 核心板件上排）就位，黃色柱體為尼龍絕緣隔離柱。",
      mode: "box",
      showDinRail: true,
      showComps: INTERNAL_IDS,
      highlightComps: WAGO_IDS.concat(BACKPLATE_IDS),
      showWires: [],
      newWires: [],
      showStandoffs: true,
      espRemoved: false,
      checks: [
        "於中排平貼固定 6 顆 221-415 免螺絲端子（24V±、12V±、5V、3.3V）",
        "於上排底板鎖上 M2.5/M3 尼龍絕緣柱，再固定 7 件核心板件（急停、繼電器、分壓板、ADS1115、DS3231、ESP32-S3、RS485）",
        "核對繼電器 H/L 跳帽設為 H，並確認各板背面完全懸空絕緣"
      ]
    },
    {
      code: "4a",
      short: "辣雞與端子",
      title: "Step 4a｜接線準備：預焊與冷壓針型端子",
      wireNote: "預焊與壓接準備（0 / 73 線）",
      notes: [
        "所有焊點必須套熱縮管絕緣。",
        "1N5408 白色銀環端（陰極）必朝水泵正極 (+)，反接上電會立即短路燒火牛。",
        "E0508（白，50 粒）：啱晒 22AWG / 20AWG 單線，鎖入 ESP32 螺絲端子最整齊。",
        "E1508（紅，50 粒）：啱晒 18AWG 電源線，或者將兩條 22AWG 細線（例如 I²C GPIO8/9）一齊壓入一粒（直接取代 TE0508 雙線端子！）。"
      ],
      reason: "全箱 95% 採冷壓端子＋免螺絲端子工藝可防潮抗鬆脫；僅兩處預焊可大幅降低錯焊風險並方便日後抽換零件。",
      cam: { theta: 0.04, phi: 1.48, radius: 58, tx: -11.0, ty: 7.0, tz: 1.8 },
      caption: "步驟 4a：高亮標示需要預焊與檢查極性的零件（箱內 ph_divider 洞洞板與左上兩顆箱外 1N5408 二極管）。",
      mode: "box",
      showDinRail: true,
      showComps: INTERNAL_IDS.concat(["diode_d1", "diode_d2"]),
      highlightComps: ["ph_divider", "diode_d1", "diode_d2"],
      showWires: [],
      newWires: [],
      showStandoffs: true,
      espRemoved: false,
      checks: [
        "為 18–24 AWG 多芯軟線全數壓接對應規格冷壓針型端子（Ferrules）",
        "預焊 10kΩ+10kΩ pH 分壓洞洞板，萬用表量測約 10kΩ/10kΩ 並套絕緣",
        "預備兩支 1N5408 續流二極管，於白色銀環端貼上「正極 (+)」標記"
      ]
    },
    {
      code: "4b",
      short: "24V 燈光",
      title: "Step 4b｜接線①：左下 24V 獨立防水燈光迴路",
      wireNote: "本步新增 15 條（W01–W14, W73）· 累計 15 / 73",
      notes: [
        "24V 指示燈必須「並聯」於保險絲輸出與 24V- 之間，嚴禁串聯（串聯會令燈棒不亮）。",
        "LXW20-11M 藍色微動開關採常閉 NC 接法：+24V 進底部 22(+) 插片、21(-) 出往 ZXL-H12 緩啟動器進線 V+（配 6.3mm 母插簧）。",
        "6.3mm 帶護套母插簧端子（B21b）安裝法：用學校現有尖嘴鉗逐邊捲緊銅翼（有烙鐵可補點少少焊錫），大力拉扯測試實淨後套上透明護套就非常穩妥。",
        "24V- 分線排嚴禁與 12V- 或邏輯 GND 相連。"
      ],
      reason: "24V 燈光迴路與主控板完全電氣隔離，優先完成並獨立試電可先排除高壓負載問題，不影響後續弱電板。",
      cam: { theta: 0.03, phi: 1.52, radius: 56, tx: -18.0, ty: -8.5, tz: 1.8 },
      caption: "步驟 4b：僅亮起左下 24V 燈光迴路（紫／黑 15 條直角直線），展示 LXW20-11M 底插片與 ZXL-H12 緩啟動器接法。",
      mode: "box",
      showDinRail: true,
      showComps: INTERNAL_IDS.concat(LIGHT_EXT_IDS),
      highlightComps: ["psu_24v_light", "fuse_24v", "led_ind_24v", "wago_24v_pos", "wago_24v_neg"],
      showWires: CUM_4B,
      newWires: W_4B_LIGHT,
      showStandoffs: true,
      espRemoved: false,
      checks: [
        "接線：GST36B24 火牛 → 24V 2A 保險絲 → 24V+ 分線排 → 並聯指示燈與雙微動開關（22+/21- NC）→ ZXL-H12 緩啟動器 → 兩支 IP67 燈棒",
        "獨立通電測試兩支燈棒漸亮正常且 24V 紅色指示燈恆亮",
        "拔出 24V 2A 保險絲，確認指示燈與兩支燈棒立即同時熄滅"
      ]
    },
    {
      code: "4c",
      short: "12V→5V 試電",
      title: "Step 4c｜接線②：12V→5V 供電幹線與空載試電",
      wireNote: "本步新增 11 條（W15–W21, W24–W27）· 累計 26 / 73",
      notes: [
        "試電前必須先拔離 ESP32-S3（圖示半透明），未測準電壓前嚴禁插回！",
        "確認 DDR-15G-5 初級 12V- 與次級邏輯 GND 不導通（保持 DC-DC 隔離）。",
        "拔出 12V 保險絲時，12V 指示燈與 +5V 分線排必須立即歸零。"
      ],
      reason: "空載試電是保護 ESP32-S3 與全部 3.3V 模組的最後防線，能提前發現接反或過壓而零損毀。",
      cam: { theta: 0.04, phi: 1.50, radius: 66, tx: -11.5, ty: -8.0, tz: 1.8 },
      caption: "步驟 4c：12V 棕線與 5V 紅線亮起（先前 24V 線轉淡）；ESP32-S3 半透明表示先拔離供萬用表試電。",
      mode: "box",
      showDinRail: true,
      showComps: INTERNAL_IDS.concat(LIGHT_EXT_IDS, ["psu_12v_main"]),
      highlightComps: ["psu_12v_main", "fuse_12v", "ddr_15g_5", "wago_5v", "esp32_s3"],
      showWires: CUM_4C,
      newWires: W_4C_POWER,
      showStandoffs: true,
      espRemoved: true,
      checks: [
        "接線：GST25B12 火牛 → 12V 保險絲 → 並聯綠色指示燈與 DDR-15G-5 下方輸入 → 頂部 5V/GND 進匯流排",
        "拔起 ESP32-S3 後通電，用萬用表實測 12V 分線排 ≈ 11.8–12.2V、5V 分線排 ≈ 4.9–5.2V",
        "量測 12V- 與邏輯 GND 保持開路隔離，並確認拔 12V 保險絲即全線斷電"
      ]
    },
    {
      code: "4d",
      short: "3.3V 與通訊",
      title: "Step 4d｜接線③：箱內 3.3V 與板端通訊訊號",
      wireNote: "本步新增 17 條（W28, W31, W34–W39, W44–W49, W53–W54, W58）· 累計 43 / 73",
      notes: [
        "必須先完全斷電才可插回 ESP32-S3。",
        "ADS1115、DS3231、RS485 一律只接 3.3V 分線排，嚴禁誤接 5V 防倒灌燒腳。",
        "I²C 嚴守 SDA(藍)↔SDA、SCL(深藍)↔SCL；GPIO35–37 留空，GPIO38 禁呼 RGB API。"
      ],
      reason: "ESP32-S3 屬純 3.3V 耐壓晶片且 GPIO35–37 為片內 Octal PSRAM 專用，統一從 3.3V 分線排供電並避開禁區可杜絕燒板與當機。",
      cam: { theta: 0.03, phi: 1.50, radius: 44, tx: 0.0, ty: 2.0, tz: 1.8 },
      caption: "步驟 4d：高亮全部箱內 3.3V 供電、I²C、RS485 TTL 與繼電器線圈訊號線（與 Tab 2 完全一致）。",
      mode: "box",
      showDinRail: true,
      showComps: INTERNAL_IDS.concat(LIGHT_EXT_IDS, ["psu_12v_main"]),
      highlightComps: ["esp32_s3", "ads1115", "ds3231", "rs485_mod", "wago_3v3"],
      showWires: CUM_4D,
      newWires: W_4D_LOGIC,
      showStandoffs: true,
      espRemoved: false,
      checks: [
        "斷電後插回 ESP32-S3，接妥 3V3 → 3.3V 分線排（供 ADS1115 / DS3231 / RS485）",
        "接妥 I²C（GPIO8 SDA / GPIO9 SCL）、RS485 TTL（GPIO14/15）與 pH 分壓輸出 → AIN0",
        "接妥繼電器線圈 5V / GND（GND 走 CMK420 上排孔經中層通道，零橫穿保險絲底），並確認 GPIO35–37 空置"
      ]
    },
    {
      code: "4e",
      short: "水泵與超聲波",
      title: "Step 4e｜接線④：左上水泵、A02YYUW 超聲波與急停",
      wireNote: "本步新增 17 條（W42–W43, W51–W52, W60–W72）· 累計 60 / 73",
      notes: [
        "補水泵必接 NO1 並串入 LA38 急停紅座 (11/12)；循環泵必接 NC2 且不經急停。",
        "A02YYUW 超聲波必接 3.3V（禁接 5V 防 TX 倒灌），UART1 交叉接 GPIO5/6。",
        "所有左側外線必須先下垂至箱底 U 型滴水彎，再向上經防水接頭進箱。"
      ],
      reason: "NO1/NC2 構成硬體級 Fail-Safe：當機或斷電時補水必停（防淹水）、循環必續轉（保珍珠蚌溶氧），按急停亦只停補水不缺氧。",
      cam: { theta: -0.02, phi: 1.52, radius: 74, tx: -18.5, ty: 2.0, tz: 1.8 },
      caption: "步驟 4e：高亮左側外部水泵與超聲波區（暖橙 NO1 補水泵、藍色 NC2 循環泵、A02YYUW 超聲波），全部經箱底 U 型滴水彎進箱。",
      mode: "box",
      showDinRail: true,
      showComps: INTERNAL_IDS.concat(LIGHT_EXT_IDS, ["psu_12v_main"], PUMP_EXT_IDS),
      highlightComps: ["relay_2ch", "estop_la38", "pump1_topup", "pump2_circ", "a02yyuw"],
      showWires: CUM_4E,
      newWires: W_4E_PUMPS,
      showStandoffs: true,
      espRemoved: false,
      checks: [
        "接妥繼電器控制線（IN1 品紅 / IN2 靛紫）與 12V 補水泵 NO1 迴路（經 LA38 急停＋並聯 1N5408）",
        "接妥 24V 主循環泵 NC2 迴路（不經急停＋並聯 1N5408），測試按急停只停補水不停循環",
        "接妥 A02YYUW 超聲波 3.3V 與 UART1（GPIO5/6），確認所有外線皆留 U 型滴水彎進箱底"
      ]
    },
    {
      code: "4f",
      short: "Box B 感測接線",
      title: "Step 4f｜接線⑤：Box B 至上方 4 探頭電線接駁",
      wireNote: "本步新增 13 條（W22–W23, W29–W30, W32–W33, W40–W41, W50, W55–W57, W59）· 累計 73 / 73",
      notes: [
        "本步集中完成 Box B 內部至上方 4 探頭的兩束跨箱接線（束 1 進底孔 1、束 2 進底孔 2）。",
        "束 1（類比 6 線）：pH PO 必經 10kΩ+10kΩ 分壓板實測 ≤2.50V 後才接入 ADS1115 AIN0；TDS AO 直接進 AIN1。",
        "束 2（數位+12V 7 線）：DS18B20 接 3.3V 與 GPIO13；ORP 12V 接獨立 12V 排、RS485 A+/B- 接雙隔離板右側（無回應先核對 A+/B- 極性）。"
      ],
      reason: "進 Box B 底部開 2 孔分 2 束，是為了隔離高阻抗類比訊號（pH/TDS）與 12V/RS485 高頻雜訊，防止水質讀數漂移；實物安裝與水位定位請見下一步 Step 4g。",
      cam: { theta: 0.01, phi: 1.54, radius: 122, tx: -10.5, ty: 2.2, tz: 1.5 },
      caption: "步驟 4f：全部 38 件零件與 73 條直角直線 100% 完成！集中核對 Box B 端「孔1: B42 類比 6 線」與「孔2: ORP/TMP 數位+12V 7 線」接駁。",
      mode: "box",
      showDinRail: true,
      showComps: INTERNAL_IDS.concat(LIGHT_EXT_IDS, ["psu_12v_main"], PUMP_EXT_IDS, SENSOR_EXT_IDS),
      highlightComps: SENSOR_EXT_IDS,
      showWires: CUM_4F,
      newWires: W_4F_SENS,
      showStandoffs: true,
      showMiniBox: true,
      espRemoved: false,
      checks: [
        "將束 1（類比 6 線：pH/TDS 的 5V/GND/訊號）經 U 型滴水彎穿入 Box B 底孔 1，量測 pH 分壓 ≤2.50V 後接入 ADS1115",
        "將束 2（DS18B20 3 線＋ORP 12V/RS485 4 線）經 U 型滴水彎穿入 Box B 底孔 2，分別接妥 GPIO13 與 TTL TO RS485 (C) 雙隔離板",
        "核對 73/73 條連線全數導通且無 5V 倒灌至 3.3V 腳位"
      ]
    },
    {
      code: "4g",
      short: "4 探頭裝盒與水位",
      title: "Step 4g｜安裝變送板入 B42 盒內＆4 探頭水位定位",
      wireNote: "缸邊實體安裝專圖（4 支實物探頭＋B42 盒內 90° 垂直裝板與接線）",
      notes: [
        "PH-4502C 與 TDS SEN0244 兩塊 5V 變送板須「90° 垂直安裝」於 B42（F2：158×90×60 mm）內（墊 M2.5 尼龍柱），令 BNC 與探頭插座正對箱底格蘭頭，輸出排線向上彎折後匯出右底孔（束 1）。",
        "B42 僅於箱底開 3 孔（左 M16 pH、中 M12 TDS、右 M12 束 1）＋ 704T 防水膠密封，嚴禁頂部或側面開孔。",
        "水位與間距放置順序（左→右）：① pH 玻璃球浸水（頂蓋離水）→ ② TDS 雙針浸水（黑膠套離水面 ≥2 cm，與 pH 隔開 ≥8 cm）→ 【類比／數位兩組之間隔開 ≥15 cm】→ ③ DS18B20 不鏽鋼直管全浸（不入 B42）→ ④ ORP 電極浸水（與 DS18B20 隔開 ≥8 cm，遠離 TDS 防干擾，不入 B42）。"
      ],
      reason: "變送板 90° 垂直朝下直對箱底格蘭頭可避免 BNC 同軸線急彎折損；將 4 探頭按嚴格水位高度與間距夾固於缸邊，可防止 TDS 膠套進水報廢與探頭間電場干擾。",
      cam: { theta: 0.02, phi: 1.50, radius: 51, tx: 0.2, ty: 2.8, tz: 0 },
      caption: "步驟 4g（實物安裝專圖）：展示已購買 4 支實物探頭的浸水深度與缸邊排序，以及 B42 防水箱內兩塊變送板 90° 垂直安裝、盒內電線接駁與箱底 3 孔格蘭頭配置。",
      mode: "sensors_mount",
      showComps: [],
      highlightComps: [],
      showWires: [],
      newWires: [],
      showStandoffs: false,
      showMiniBox: false,
      espRemoved: false,
      checks: [
        "將 PH-4502C 與 TDS SEN0244 90° 垂直架高於 B42 盒內（墊 M2.5 尼龍柱），接妥盒內電源／訊號線至右底孔（束 1）",
        "鎖緊 B42 箱底 3 粒防水格蘭頭（左 M16 pH、中 M12 TDS、右 M12 束 1）並塗 704T 密封膠，確保 BNC 與探頭線自然垂直下垂",
        "依「① pH → ② TDS（黑膠套高於最高水位 ≥2cm）→ ③ DS18B20 → ④ ORP」固定於缸邊（間隔 ≥8 cm），檢查雙束出線 U 型滴水彎"
      ]
    },
    {
      code: "5",
      short: "實景珍珠缸",
      title: "Step 5｜學校實景 3D 珍珠缸：全系統閉環驗收",
      wireNote: "全系統實景閉環驗收（73 / 73 完成）",
      notes: [
        "4 支探頭改用黑色吸盤夾（B32b/c/d）貼附後缸壁右側（不擋正面觀賞），順序嚴格對齊 Step 4g：① pH → ② TDS（黑膠套離水 ≥2cm）→【類比/數位隔開 ≥15cm】→ ③ DS18B20 → ④ ORP。",
        "B42（F2：158×90×60mm）以 4 塊 3M 防水子母扣／VHB 雙面膠直接平貼於主缸右側玻璃外壁乾區（免額外支架、方便整個拆下校準），僅箱底開 3 孔（左 M16 pH、中 M12 TDS、右 M12 束 1）；預留 TDS 83cm 原裝軟線充裕餘量；2 支 35cm 磁吸燈棒直接吸於底濾上方橫樑。",
        "補水軟管出口必須高於底濾最高水位防倒虹吸；A02YYUW 超聲波距最高水位 >3 cm；全部外線入箱前保留 U 型滴水彎。"
      ],
      reason: "把 B42 平貼於主缸右側玻璃外壁可徹底遠離水面蒸氣、毋須鑽孔或額外鋁支架，且 3M 子母扣承重 >2kg（整盒 <200g），校準時可直接取下開蓋操作。",
      cam: { theta: 0.08, phi: 1.47, radius: 84, tx: 3.0, ty: 1.2, tz: 0 },
      caption: "步驟 5（實景 3D）：後缸壁吸盤 4 探頭＋3M 子母扣直貼主缸右外壁 B42（底開 3 孔・免支架）＋底濾 35cm 磁吸燈棒＋黑色雙耳 A02YYUW 自動補水（橙珠）與主循環（藍珠）。",
      mode: "site",
      showComps: [],
      highlightComps: [],
      showWires: [],
      newWires: [],
      showStandoffs: false,
      showMiniBox: false,
      espRemoved: false,
      checks: [
        "於後缸壁右側以吸盤夾固定 4 探頭（類比/數位隔 ≥15cm、TDS 膠套離水 ≥2cm），pH/TDS 軟線留餘量經 U 型滴水彎入右外壁 B42 底孔",
        "確認 B42 以 3M 防水子母扣平貼主缸右外壁乾區（牢靠無晃動、箱底 3 孔朝下），底濾 2 支 35cm 磁吸燈棒貼穩",
        "放水實測：低水位觸發 12V 補水泵（NO1）、24V 主循環泵（NC2）斷電仍續轉，並確認全部外線具 U 型滴水彎"
      ]
    }
  ];

  let curStep = 0;
  let checkedMap = {};
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) checkedMap = JSON.parse(raw) || {};
  } catch (e) { checkedMap = {}; }

  const stepperEl = document.getElementById("guideStepper");
  const titleEl = document.getElementById("guideStepTitle");
  const wireStatWrap = document.getElementById("guideWireStatWrap");
  const visualTitleEl = document.getElementById("guideVisualTitle");
  const notesEl = document.getElementById("guideStepNotes");
  const reasonEl = document.getElementById("guideStepReason");
  const capEl = document.getElementById("guideCaption");
  const badgeEl = document.getElementById("guide3dBadge");
  const chkEl = document.getElementById("guideChecklist");
  const metaEl = document.getElementById("guideStepMeta");
  const progPill = document.getElementById("guideProgPill");
  const barFill = document.getElementById("guideBarFill");
  const btnPrev = document.getElementById("btnGuidePrev");
  const btnNext = document.getElementById("btnGuideNext");
  const btnToggleBox = document.getElementById("btnGuideToggleBox");

  function totalChecks() { return GUIDE_STEPS.reduce((s, st) => s + st.checks.length, 0); }
  function doneChecks() {
    let n = 0;
    GUIDE_STEPS.forEach((st, si) => st.checks.forEach((_, ci) => { if (checkedMap[si + "_" + ci]) n++; }));
    return n;
  }
  function saveProgress() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(checkedMap)); } catch (e) {}
  }

  // === Unified Offline Three.js 3D Scene (100% shared layout & wire engine with Tab 2!) ===
  let gRenderer = null, gScene = null, gCam = null, gReady = false;
  let gCompsBuilt = false, gWiresBuilt = false, gSiteBuilt = false, gSensorsBuilt = false;
  let gBoxSceneGroup = null, gBoxShellGroup = null, gDinRailGroup = null, gDinRailRim = null, gSensorMiniBoxGroup = null, gSiteGroup = null, gSensorsGroup = null, gStandoffGroup = null;
  let gSiteAnim = { sonarRings: [], circBeads: [], topupBeads: [], circCurve: null, topupCurve: null, t: 0 };
  let gSiteDetails = { hasCircPump: false, hasTopupPump: false, hasUltrasonicSonar: false, hasB42MiniBox: false, hasDripLoops: false };
  let gShowBoxShell = true;
  let gMaxAniso = 4;
  const gOrbit = { theta: 0.28, phi: 1.28, radius: 52, target: null };
  const gCompMeshes = {};
  const gWireMeshes = {};
  const gPickables = [];
  let gTexturesLoaded = 0;
  let gCurrentNewWiresCount = 0;

  function gUpdateCam() {
    if (!gCam || !gOrbit.target) return;
    const sp = Math.sin(gOrbit.phi);
    gCam.position.set(
      gOrbit.target.x + gOrbit.radius * sp * Math.sin(gOrbit.theta),
      gOrbit.target.y + gOrbit.radius * Math.cos(gOrbit.phi),
      gOrbit.target.z + gOrbit.radius * sp * Math.cos(gOrbit.theta)
    );
    gCam.lookAt(gOrbit.target);
  }

  function gResize() {
    if (!gRenderer || !gCam) return;
    const w = container3d.clientWidth || 640;
    const h = container3d.clientHeight || 420;
    const aspect = w / h;
    gCam.aspect = aspect;
    gCam.fov = aspect < 1 ? Math.min(58, 40 / Math.max(0.68, aspect)) : 40;
    gCam.updateProjectionMatrix();
    gRenderer.setSize(w, h);
  }

  function makeCanvasTex(w, h, drawFn, repeatX, repeatY) {
    const cv = document.createElement("canvas");
    cv.width = w; cv.height = h;
    const ctx = cv.getContext("2d");
    drawFn(ctx, w, h);
    const tx = new THREE.CanvasTexture(cv);
    if (THREE.sRGBEncoding) tx.encoding = THREE.sRGBEncoding;
    if (repeatX || repeatY) {
      tx.wrapS = tx.wrapT = THREE.RepeatWrapping;
      tx.repeat.set(repeatX || 1, repeatY || 1);
    }
    return tx;
  }

  function makeTankBackdropTex() {
    return makeCanvasTex(512, 192, (ctx, w, h) => {
      const g = ctx.createLinearGradient(0, 0, 0, h);
      g.addColorStop(0, "#172030");
      g.addColorStop(0.55, "#0d1422");
      g.addColorStop(1, "#090e18");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, w, h);
      // Subtle matte back-grid texture matching real aquarium rear film
      ctx.strokeStyle = "rgba(148,163,184,0.06)";
      ctx.lineWidth = 1;
      for (let x = 0; x < w; x += 24) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }
      for (let y = 0; y < h; y += 24) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }
      // Two warm vertical spotlight shimmer shafts matching overhead clamp LEDs
      [w * 0.28, w * 0.72].forEach(cx => {
        const rg = ctx.createRadialGradient(cx, 12, 6, cx, 78, 128);
        rg.addColorStop(0, "rgba(254,243,199,0.20)");
        rg.addColorStop(0.55, "rgba(186,230,253,0.06)");
        rg.addColorStop(1, "rgba(15,23,42,0)");
        ctx.fillStyle = rg;
        ctx.fillRect(0, 0, w, h);
      });
    });
  }

  function makeSandTex() {
    return makeCanvasTex(256, 128, (ctx, w, h) => {
      ctx.fillStyle = "#d5be91";
      ctx.fillRect(0, 0, w, h);
      let s = 1337;
      const rnd = () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
      const cols = ["#c4aa76", "#e3d1a9", "#a98c5c", "#7c6b53", "#efe3c6"];
      for (let i = 0; i < 2600; i++) {
        ctx.fillStyle = cols[Math.floor(rnd() * cols.length)];
        const r = 0.8 + rnd() * 1.9;
        ctx.fillRect(rnd() * w, rnd() * h, r, r);
      }
    }, 3, 1);
  }

  function makeMusselShellTex() {
    return makeCanvasTex(256, 128, (ctx, w, h) => {
      const g = ctx.createLinearGradient(0, 0, w, h);
      g.addColorStop(0, "#4a2709");
      g.addColorStop(0.35, "#b45309");
      g.addColorStop(0.7, "#e6a93c");
      g.addColorStop(1, "#78350f");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = "rgba(69,26,3,0.42)";
      for (let r = 20; r < 240; r += 16) {
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.ellipse(w * 0.25, h * 0.5, r, r * 0.42, -0.08, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.fillStyle = "rgba(254,243,199,0.22)";
      ctx.beginPath();
      ctx.ellipse(w * 0.55, h * 0.36, 68, 18, -0.1, 0, Math.PI * 2);
      ctx.fill();
    });
  }

  function makeRockTex() {
    return makeCanvasTex(128, 128, (ctx, w, h) => {
      ctx.fillStyle = "#2b3544";
      ctx.fillRect(0, 0, w, h);
      let s = 4242;
      const rnd = () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
      for (let i = 0; i < 180; i++) {
        ctx.fillStyle = rnd() > 0.72 ? "rgba(63,98,18,0.45)" : (rnd() > 0.45 ? "rgba(100,116,139,0.35)" : "rgba(15,23,42,0.5)");
        ctx.fillRect(rnd() * w, rnd() * h, 4 + rnd() * 14, 3 + rnd() * 10);
      }
    });
  }

  function makeBioMediaTex() {
    return makeCanvasTex(160, 120, (ctx, w, h) => {
      ctx.fillStyle = "#1e293b";
      ctx.fillRect(0, 0, w, h);
      let s = 7771;
      const rnd = () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
      for (let i = 0; i < 160; i++) {
        const x = rnd() * w, y = rnd() * h, r = 3.5 + rnd() * 4.5;
        ctx.fillStyle = rnd() > 0.42 ? "#e2e8f0" : "#0f172a";
        ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = "rgba(71,85,105,0.5)"; ctx.lineWidth = 1; ctx.stroke();
      }
    });
  }

  function makeAluTex() {
    return makeCanvasTex(64, 256, (ctx, w, h) => {
      const g = ctx.createLinearGradient(0, 0, w, 0);
      g.addColorStop(0, "#94a3b8");
      g.addColorStop(0.28, "#e2e8f0");
      g.addColorStop(0.42, "#cbd5e1");
      g.addColorStop(0.50, "#475569");
      g.addColorStop(0.58, "#cbd5e1");
      g.addColorStop(0.75, "#f1f5f9");
      g.addColorStop(1, "#94a3b8");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, w, h);
    });
  }

  function makeBoxBFaceTex() {
    return makeCanvasTex(256, 224, (ctx, w, h) => {
      ctx.fillStyle = "#1e293b";
      ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = "#475569";
      ctx.lineWidth = 6;
      ctx.strokeRect(8, 8, w - 16, h - 16);
      // Translucent control window
      ctx.fillStyle = "#0f172a";
      ctx.fillRect(26, 26, w - 52, h - 78);
      // Mini ESP32 (green), relay (blue), WAGO (orange) silhouettes
      ctx.fillStyle = "#15803d"; ctx.fillRect(102, 42, 48, 52);
      ctx.fillStyle = "#2563eb"; ctx.fillRect(40, 48, 44, 34);
      ctx.fillStyle = "#94a3b8"; ctx.fillRect(166, 48, 46, 30);
      for (let i = 0; i < 6; i++) {
        ctx.fillStyle = "#f97316";
        ctx.fillRect(38 + i * 30, 108, 22, 12);
      }
      // Status LEDs (24V red, 12V green, 5V green) — shifted right clear of lower-left LA38 E-stop!
      [[82, "#ef4444"], [102, "#22c55e"], [122, "#16a34a"]].forEach(([x, c]) => {
        ctx.fillStyle = c;
        ctx.beginPath(); ctx.arc(x, 170, 6, 0, Math.PI * 2); ctx.fill();
      });
      ctx.fillStyle = "#f8fafc";
      ctx.font = "bold 18px 'Microsoft JhengHei', sans-serif";
      ctx.textAlign = "right";
      ctx.fillText("Box B IP65", w - 18, 174);
      ctx.fillStyle = "#94a3b8";
      ctx.font = "bold 12px sans-serif";
      ctx.fillText("NO1補水 / NC2循環", w - 18, 197);
    });
  }

  function makeTagPlane(text, bg, fg, w, h) {
    const lines = String(text).split("\\n");
    const cv = document.createElement("canvas");
    cv.width = text.length > 16 ? 560 : 420; cv.height = lines.length > 1 ? 104 : 64;
    const ctx = cv.getContext("2d");
    ctx.fillStyle = bg;
    ctx.beginPath();
    ctx.roundRect ? ctx.roundRect(4, 4, cv.width - 8, cv.height - 8, 12) : ctx.rect(4, 4, cv.width - 8, cv.height - 8);
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.45)";
    ctx.lineWidth = 3;
    ctx.stroke();
    ctx.fillStyle = fg;
    ctx.font = `700 ${lines.length > 1 ? 25 : 23}px 'Microsoft JhengHei', 'PingFang TC', sans-serif`;
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    if (lines.length === 1) {
      ctx.fillText(lines[0], cv.width / 2, cv.height / 2);
    } else {
      ctx.fillText(lines[0], cv.width / 2, cv.height * 0.34);
      ctx.fillText(lines[1], cv.width / 2, cv.height * 0.70);
    }
    const tx = new THREE.CanvasTexture(cv);
    if (THREE.sRGBEncoding) tx.encoding = THREE.sRGBEncoding;
    return new THREE.Mesh(
      new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({ map: tx, transparent: true })
    );
  }

  function buildSchoolSiteScene() {
    const grp = new THREE.Group();
    gSiteAnim = { sonarRings: [], circBeads: [], topupBeads: [], circCurve: null, topupCurve: null, t: 0 };

    const aluTex = makeAluTex();
    const aluMat = new THREE.MeshStandardMaterial({ map: aluTex, color: 0xe2e8f0, metalness: 0.65, roughness: 0.32 });
    const bracketMat = new THREE.MeshStandardMaterial({ color: 0x475569, metalness: 0.55, roughness: 0.4 });
    const shelfMat = new THREE.MeshStandardMaterial({ color: 0x94a3b8, metalness: 0.25, roughness: 0.65 });

    // === 0. Subtle Sunlit School Corridor Window Backdrop (matches real photo lighting) ===
    const winBg = new THREE.Mesh(
      new THREE.PlaneGeometry(66, 36),
      new THREE.MeshBasicMaterial({ color: 0xdfeffb, transparent: true, opacity: 0.75 })
    );
    winBg.position.set(0, 12.0, -8.5);
    grp.add(winBg);
    const mullionMat = new THREE.MeshStandardMaterial({ color: 0x9ca3af, roughness: 0.6, metalness: 0.2 });
    [-21.5, -10.8, 0, 10.8, 21.5].forEach(mx => {
      const m = new THREE.Mesh(new THREE.BoxGeometry(1.1, 36, 0.4), mullionMat);
      m.position.set(mx, 12.0, -8.2);
      grp.add(m);
    });
    const winSill = new THREE.Mesh(new THREE.BoxGeometry(66, 0.8, 1.2), mullionMat);
    winSill.position.set(0, 1.0, -8.0);
    grp.add(winSill);

    // === 1. 40x40 Silver T-Slot Aluminum Extrusion Stand (matches real school frame) ===
    [[-21, -7.8, 5.5], [21, -7.8, 5.5], [-21, -7.8, -5.5], [21, -7.8, -5.5], [0, -7.8, 5.5], [0, -7.8, -5.5]].forEach(([x, y, z]) => {
      const post = new THREE.Mesh(new THREE.BoxGeometry(0.95, 17.6, 0.95), aluMat);
      post.position.set(x, y, z);
      grp.add(post);
    });
    // Corner gusset brackets on front frame
    [[-20.2, 0.2], [20.2, 0.2], [-0.8, 0.2], [0.8, 0.2], [-20.2, -15.4], [20.2, -15.4]].forEach(([x, y]) => {
      const gus = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.75, 0.55), bracketMat);
      gus.position.set(x, y, 5.65);
      grp.add(gus);
    });
    const midBeam = new THREE.Mesh(new THREE.BoxGeometry(43.2, 1.0, 12.0), aluMat);
    midBeam.position.set(0, 0.85, 0);
    grp.add(midBeam);
    const botShelf = new THREE.Mesh(new THREE.BoxGeometry(43.2, 0.65, 12.2), shelfMat);
    botShelf.position.set(0, -16.3, 0);
    grp.add(botShelf);
    // Subtle dark rear wall behind lower cabinet so pipes & sump pop realistically
    const cabBack = new THREE.Mesh(
      new THREE.PlaneGeometry(42.2, 16.8),
      new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.85 })
    );
    cabBack.position.set(0, -7.8, -5.45);
    grp.add(cabBack);

    // Far-right UK BS 1363 13A Wall Socket (mounted high & dry)
    const sockPlate = new THREE.Mesh(new THREE.BoxGeometry(1.8, 2.5, 0.55), new THREE.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.35 }));
    sockPlate.position.set(19.6, -4.6, 2.6);
    grp.add(sockPlate);
    const sockTag = makeTagPlane("BS1363 13A\\n(RCD 保護)", "#475569", "#f8fafc", 4.4, 1.1);
    sockTag.position.set(19.8, -1.7, 5.9);
    grp.add(sockTag);

    // === 2. Upper Rimless Glass Pearl Tank (1:1 real photo composition!) ===
    const backFilm = new THREE.Mesh(
      new THREE.PlaneGeometry(41.8, 12.6),
      new THREE.MeshBasicMaterial({ map: makeTankBackdropTex() })
    );
    backFilm.position.set(0, 7.65, -5.42);
    grp.add(backFilm);

    // Contoured river-sand bed
    const sandGeo = new THREE.PlaneGeometry(41.2, 10.6, 24, 8);
    sandGeo.rotateX(-Math.PI / 2);
    const sPos = sandGeo.attributes.position;
    for (let i = 0; i < sPos.count; i++) {
      const vx = sPos.getX(i), vz = sPos.getZ(i);
      const bump = Math.sin(vx * 0.25) * 0.16 + Math.cos(vz * 0.45) * 0.12;
      sPos.setY(i, bump + (vz < 0 ? 0.22 : 0));
    }
    sandGeo.computeVertexNormals();
    const sandTop = new THREE.Mesh(sandGeo, new THREE.MeshStandardMaterial({ map: makeSandTex(), roughness: 0.94 }));
    sandTop.position.set(0, 2.55, 0);
    grp.add(sandTop);
    const sandFront = new THREE.Mesh(new THREE.BoxGeometry(41.4, 1.35, 10.7), new THREE.MeshStandardMaterial({ color: 0xc2a673, roughness: 0.96 }));
    sandFront.position.set(0, 1.9, 0);
    grp.add(sandFront);

    // Dark craggy Seiryu rocks clustered along mid-back
    const rockMat = new THREE.MeshStandardMaterial({ map: makeRockTex(), roughness: 0.88, metalness: 0.08 });
    [
      [-15.2, 3.4, -1.8, 2.4, 1.6, 1.5], [-10.5, 3.8, -2.0, 2.8, 2.1, 1.6],
      [-4.2,  3.5, -2.2, 3.2, 1.8, 1.7], [1.4,   3.7, -2.0, 3.0, 2.0, 1.6],
      [7.8,   3.4, -2.2, 2.5, 1.7, 1.5], [14.5,  3.2, -1.9, 2.2, 1.4, 1.4],
    ].forEach(([x, y, z, sx, sy, sz], i) => {
      const rock = new THREE.Mesh(new THREE.DodecahedronGeometry(1.0, 0), rockMat);
      rock.scale.set(sx, sy, sz);
      rock.rotation.set(i * 0.5, i * 0.9, i * 0.3);
      rock.position.set(x, y, z);
      grp.add(rock);
    });

    // Branching gnarled driftwood trunks matching real photo arch!
    const woodMat = new THREE.MeshStandardMaterial({ color: 0x4a2f1d, roughness: 0.92 });
    const dwCurves = [
      new THREE.CatmullRomCurve3([new THREE.Vector3(-14.2, 2.9, -2.5), new THREE.Vector3(-9.5, 5.2, -2.2), new THREE.Vector3(-6.2, 8.8, -1.8), new THREE.Vector3(-3.8, 12.6, -1.5)]),
      new THREE.CatmullRomCurve3([new THREE.Vector3(-9.5, 5.2, -2.2), new THREE.Vector3(-12.5, 6.8, -1.0)]),
      new THREE.CatmullRomCurve3([new THREE.Vector3(13.8, 2.9, -2.4), new THREE.Vector3(9.6, 5.8, -2.0), new THREE.Vector3(6.8, 9.8, -1.8), new THREE.Vector3(4.8, 12.2, -1.6)]),
      new THREE.CatmullRomCurve3([new THREE.Vector3(9.6, 5.8, -2.0), new THREE.Vector3(12.2, 8.0, -1.2)]),
    ];
    dwCurves.forEach((cv, i) => {
      const rad = i % 2 === 0 ? 0.58 : 0.32;
      grp.add(new THREE.Mesh(new THREE.TubeGeometry(cv, 16, rad, 8, false), woodMat));
    });

    // Layered leaf-blade aquatic plants (Anubias rosettes on driftwood — NO spheres!)
    const leafMat1 = new THREE.MeshStandardMaterial({ color: 0x22c55e, roughness: 0.58, side: THREE.DoubleSide });
    const leafMat2 = new THREE.MeshStandardMaterial({ color: 0x15803d, roughness: 0.62, side: THREE.DoubleSide });
    const addPlantCluster = (cx, cy, cz, count) => {
      for (let i = 0; i < count; i++) {
        const ang = (i / count) * Math.PI * 2;
        const leaf = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 2.35), i % 2 ? leafMat1 : leafMat2);
        leaf.position.set(cx + Math.cos(ang) * 0.65, cy + 0.6 + (i % 3) * 0.25, cz + Math.sin(ang) * 0.45);
        leaf.rotation.set(0.35 + (i % 3) * 0.18, ang * 0.7, Math.cos(ang) * 0.55);
        grp.add(leaf);
      }
    };
    addPlantCluster(-7.8, 8.4, -1.4, 9);
    addPlantCluster(-2.2, 9.6, -1.2, 7);
    addPlantCluster(6.8,  10.4, -1.2, 7);

    // 10 Sculpted Freshwater Pearl Mussels (三角帆蚌) across the front sand bed
    const musselMat = new THREE.MeshStandardMaterial({ map: makeMusselShellTex(), roughness: 0.42, metalness: 0.08 });
    [
      [-17.4, 2.95, 1.8, 0.18], [-14.2, 2.95, 2.3, -0.14], [-11.0, 2.95, 1.5, 0.22],
      [-7.6,  2.95, 2.2, -0.10], [-4.2,  2.95, 2.4, 0.12], [-0.4,  2.92, 1.8, -0.25],
      [3.4,   2.95, 2.1, 0.16], [7.2,   2.95, 2.3, -0.18], [11.2,  2.95, 1.9, 0.14],
      [15.6,  2.95, 2.2, -0.15],
    ].forEach(([mx, my, mz, ry]) => {
      const m = new THREE.Mesh(new THREE.SphereGeometry(1.0, 14, 10), musselMat);
      m.scale.set(1.65, 0.46, 0.92);
      m.rotation.set(0.18, ry, 0.08);
      m.position.set(mx, my, mz);
      grp.add(m);
    });

    // Small left-side suction thermometer matching real photo
    const therm = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.95, 0.3), new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.3 }));
    therm.position.set(-19.0, 11.4, 5.45);
    grp.add(therm);
    const thermLcd = new THREE.Mesh(new THREE.PlaneGeometry(1.05, 0.62), new THREE.MeshBasicMaterial({ color: 0x0f172a }));
    thermLcd.position.set(-19.0, 11.4, 5.62);
    grp.add(thermLcd);

    // Water volume, meniscus rim & rimless glass edges
    const water = new THREE.Mesh(
      new THREE.BoxGeometry(41.4, 9.8, 10.6),
      new THREE.MeshPhysicalMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.14, roughness: 0.08, depthWrite: false })
    );
    water.position.set(0, 7.6, 0);
    grp.add(water);
    const wlRim = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(41.6, 0.08, 10.8)),
      new THREE.LineBasicMaterial({ color: 0x38bdf8 })
    );
    wlRim.position.set(0, 12.5, 0);
    grp.add(wlRim);
    const tankGlass = new THREE.Mesh(
      new THREE.BoxGeometry(42.0, 12.6, 11.0),
      new THREE.MeshPhysicalMaterial({ color: 0xe0f2fe, transparent: true, opacity: 0.09, roughness: 0.06, depthWrite: false })
    );
    tankGlass.position.set(0, 7.7, 0);
    grp.add(tankGlass);
    const tankRim = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(42.0, 12.6, 11.0)),
      new THREE.LineBasicMaterial({ color: 0x334155 })
    );
    tankRim.position.set(0, 7.7, 0);
    grp.add(tankRim);

    // Twin Black Finned Pendant Clamp Spotlights + soft volumetric warm beams
    const lampMat = new THREE.MeshStandardMaterial({ color: 0x111827, roughness: 0.35, metalness: 0.55 });
    const glowMat = new THREE.MeshBasicMaterial({ color: 0xfef08a });
    const beamMat = new THREE.MeshBasicMaterial({ color: 0xfef9c3, transparent: true, opacity: 0.09, side: THREE.DoubleSide, depthWrite: false });
    [-9.2, 9.2].forEach(lx => {
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 10.0, 10), lampMat);
      pole.position.set(lx, 17.6, -5.2); grp.add(pole);
      const arm = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.55, 5.4), lampMat);
      arm.position.set(lx, 22.3, -2.5); grp.add(arm);
      const head = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.65, 1.7, 18), lampMat);
      head.position.set(lx, 21.4, 0.0); grp.add(head);
      const fin = new THREE.Mesh(new THREE.TorusGeometry(1.58, 0.12, 8, 20), lampMat);
      fin.rotation.x = Math.PI / 2; fin.position.set(lx, 21.4, 0.0); grp.add(fin);
      const lens = new THREE.Mesh(new THREE.CircleGeometry(1.3, 18), glowMat);
      lens.rotation.x = Math.PI / 2; lens.position.set(lx, 20.52, 0.0); grp.add(lens);
      const beam = new THREE.Mesh(new THREE.ConeGeometry(6.8, 11.2, 20, 1, true), beamMat);
      beam.position.set(lx, 14.9, 0.0); grp.add(beam);
    });

    // === 3. Back-Right Inner Glass Wall: 4 Water-Quality Probes on Suction Clips (B32b/c/d) ===
    // Matches Step 4g order LEFT -> RIGHT (1 unit ≈ 3 cm): ① pH -> ≥8cm -> ② TDS -> ≥15cm -> ③ DS18B20 -> ≥8cm -> ④ ORP
    const suctionMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.48, metalness: 0.1 });
    const rearGlassZ = -4.65;
    const waterY = 12.5;
    const probeSpecs = [
      { id: "pH",  label: "① pH",      x: 5.5,  col: 0x2563eb, capCol: 0x1d4ed8, r: 0.34, h: 6.8, cy: 10.6, clipYs: [11.6, 8.8] },
      { id: "TDS", label: "② TDS",     x: 8.8,  col: 0x1e293b, capCol: 0x334155, r: 0.28, h: 6.0, cy: 11.4, clipYs: [12.0, 9.8], sleeve: true },
      { id: "TMP", label: "③ DS18B20", x: 14.6, col: 0x94a3b8, capCol: 0x64748b, r: 0.18, h: 5.6, cy: 9.0,  clipYs: [10.4, 7.6] },
      { id: "ORP", label: "④ ORP",     x: 17.8, col: 0x111827, capCol: 0xbe123c, r: 0.36, h: 6.8, cy: 10.4, clipYs: [11.4, 8.4] },
    ];
    probeSpecs.forEach(p => {
      // Probe shaft (mounted inside rear glass wall so front viewing of mussels is unobstructed!)
      const shaft = new THREE.Mesh(
        new THREE.CylinderGeometry(p.r, p.r * 0.92, p.h, 12),
        new THREE.MeshStandardMaterial({ color: p.col, roughness: 0.30, metalness: p.id === "TMP" ? 0.78 : 0.20 })
      );
      shaft.position.set(p.x, p.cy, rearGlassZ);
      grp.add(shaft);
      // Top cap / protective collar
      const cap = new THREE.Mesh(
        new THREE.CylinderGeometry(p.r * 1.18, p.r * 1.12, 0.95, 12),
        new THREE.MeshStandardMaterial({ color: p.capCol, roughness: 0.36 })
      );
      cap.position.set(p.x, p.cy + p.h / 2 + 0.1, rearGlassZ);
      grp.add(cap);
      // Dual black suction cup clips (B32b/c/d) anchored flat to rear glass wall (z = -5.28)
      p.clipYs.forEach(cy => {
        const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.46, 0.30, 0.42, 12), suctionMat);
        cup.rotation.x = Math.PI / 2;
        cup.position.set(p.x, cy, -5.18);
        grp.add(cup);
        const arm = new THREE.Mesh(new THREE.BoxGeometry(p.r * 2.2, 0.26, 0.56), suctionMat);
        arm.position.set(p.x, cy, -4.92);
        grp.add(arm);
      });
      // TDS black rubber collar strictly ≥2cm ABOVE waterline (y = 12.5)
      if (p.sleeve) {
        const slv = new THREE.Mesh(
          new THREE.CylinderGeometry(0.40, 0.40, 1.35, 12),
          new THREE.MeshStandardMaterial({ color: 0x0f172a, emissive: 0xef4444, emissiveIntensity: 0.32 })
        );
        slv.position.set(p.x, waterY + 1.55, rearGlassZ);
        grp.add(slv);
      }
      const tag = makeTagPlane(p.label, p.sleeve ? "#b91c1c" : "#0f172a", "#f8fafc", 2.9, 0.72);
      tag.position.set(p.x, 16.0, -4.2);
      grp.add(tag);
    });
    // Anti-interference separation indicator between Analog (pH/TDS) and Digital (DS18B20/ORP)
    const sepBar = new THREE.Mesh(new THREE.BoxGeometry(5.6, 0.12, 0.12), new THREE.MeshBasicMaterial({ color: 0xea580c }));
    sepBar.position.set(11.7, 14.3, -4.2);
    grp.add(sepBar);
    const sepTag = makeTagPlane("類比 / 數位隔開 ≥15cm", "#9a3412", "#ffedd5", 5.8, 0.72);
    sepTag.position.set(11.7, 17.2, -4.2);
    grp.add(sepTag);
    const rackTag = makeTagPlane("後缸壁吸盤固定 4 探頭（TDS 黑膠套離水 ≥2cm）", "#0369a1", "#f0f9ff", 14.8, 0.96);
    rackTag.position.set(11.7, 18.6, -4.2);
    grp.add(rackTag);

    // 2× 35cm 24V Magnetic Waterproof LED Bars (B23, 10W×2=20W) snapped under midBeam over Sump bay (NO B28 bracket!)
    const ledHousingMat = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.78, roughness: 0.24 });
    const ledStripMat = new THREE.MeshBasicMaterial({ color: 0xfef9c3 });
    [-14.6, -6.2].forEach(lx => {
      const bar = new THREE.Mesh(new THREE.BoxGeometry(6.8, 0.28, 0.75), ledHousingMat);
      bar.position.set(lx, 0.22, 1.8);
      grp.add(bar);
      const emit = new THREE.Mesh(new THREE.BoxGeometry(6.2, 0.10, 0.45), ledStripMat);
      emit.position.set(lx, 0.06, 1.8);
      grp.add(emit);
      const glow = new THREE.Mesh(
        new THREE.ConeGeometry(3.8, 4.8, 16, 1, true),
        new THREE.MeshBasicMaterial({ color: 0xfef9c3, transparent: true, opacity: 0.06, side: THREE.DoubleSide, depthWrite: false })
      );
      glow.position.set(lx, -2.4, 1.8);
      grp.add(glow);
    });
    const ledBarTag = makeTagPlane("24V 磁吸燈棒 35cm ×2 (10W×2)", "#6d28d9", "#f5f3ff", 9.6, 0.85);
    ledBarTag.position.set(-10.4, -0.55, 5.85);
    grp.add(ledBarTag);

    // === 3b. B42 Waterproof Box (F2: 158×90×60mm IP67) flush-mounted directly on OUTSIDE RIGHT GLASS WALL ===
    // Mounted with 4x 3M Dual-Lock / VHB waterproof pads directly onto outer glass (x=20.75) — zero extra aluminum bracket!
    const b42X = 21.70, b42Y = 10.2, b42Z = -0.6, b42W = 1.85, b42H = 2.8, b42D = 4.6;
    // 4 visible dark-grey 3M Dual-Lock / VHB waterproof pads sandwiched cleanly between right glass (20.72) and B42 back (20.78)
    const padMat3m = new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.72 });
    [[-0.92, -1.65], [-0.92, 1.65], [0.92, -1.65], [0.92, 1.65]].forEach(([dy, dz]) => {
      const pad = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.56, 0.56), padMat3m);
      pad.position.set(20.75, b42Y + dy, b42Z + dz);
      grp.add(pad);
    });
    // Backplate pressed flush against the 3M pads on right outer glass
    const b42Back = new THREE.Mesh(new THREE.BoxGeometry(0.20, b42H, b42D), new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.4 }));
    b42Back.position.set(b42X - b42W / 2 + 0.10, b42Y, b42Z);
    grp.add(b42Back);
    const miniBox = new THREE.Mesh(
      new THREE.BoxGeometry(b42W, b42H, b42D),
      new THREE.MeshPhysicalMaterial({ color: 0x0ea5e9, transparent: true, opacity: 0.24, roughness: 0.14, depthWrite: false })
    );
    miniBox.position.set(b42X, b42Y, b42Z);
    grp.add(miniBox);
    const miniRim = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(b42W + 0.04, b42H + 0.04, b42D + 0.04)),
      new THREE.LineBasicMaterial({ color: 0x0369a1 })
    );
    miniRim.position.set(b42X, b42Y, b42Z);
    grp.add(miniRim);
    // Two transmitter boards mounted 90° VERTICALLY side-by-side inside B42 facing outward (+X)
    const phBoard = new THREE.Mesh(new THREE.BoxGeometry(0.24, 1.55, 1.15), new THREE.MeshStandardMaterial({ color: 0x1d4ed8 }));
    phBoard.position.set(b42X + 0.08, b42Y + 0.1, b42Z - 0.95); grp.add(phBoard);
    const tdsBoard = new THREE.Mesh(new THREE.BoxGeometry(0.24, 1.45, 1.05), new THREE.MeshStandardMaterial({ color: 0x1e293b }));
    tdsBoard.position.set(b42X + 0.08, b42Y + 0.1, b42Z + 0.85); grp.add(tdsBoard);
    // 3 Bottom-only waterproof cable glands pointing straight DOWN (rear M16 pH, middle M12 TDS, front M12 bundle 1)
    const b42GlandMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.4 });
    [b42Z - 1.35, b42Z, b42Z + 1.35].forEach((gz, idx) => {
      const gm = new THREE.Mesh(new THREE.CylinderGeometry(idx === 0 ? 0.22 : 0.17, idx === 0 ? 0.24 : 0.19, 0.40, 10), b42GlandMat);
      gm.position.set(b42X, b42Y - b42H / 2 - 0.18, gz);
      grp.add(gm);
    });
    const miniTag = makeTagPlane("B42 防濺盒 (158×90×60)\\n3M 子母扣貼主缸右外壁 · 底開 3 孔", "#0369a1", "#f0f9ff", 8.4, 1.25);
    miniTag.position.set(b42X + 1.8, b42Y + 3.0, 2.2); grp.add(miniTag);
    gSiteDetails.hasB42MiniBox = true;

    // === 4. LOWER-LEFT BAY: Under-Tank PVC Plumbing + Red Valve + 3-Chamber Sump + 24V Circ Pump + A02YYUW ===
    const pvcMat = new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.48, metalness: 0.18 });
    const drainMat = new THREE.MeshStandardMaterial({ color: 0x111827, roughness: 0.65 });
    const horizPipe = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.45, 16.5, 12), pvcMat);
    horizPipe.rotation.z = Math.PI / 2;
    horizPipe.position.set(-10.8, -1.6, 1.4);
    grp.add(horizPipe);
    // Iconic Red Round Gate Valve matching real photo!
    const valveBody = new THREE.Mesh(new THREE.CylinderGeometry(1.05, 1.05, 0.65, 18), new THREE.MeshStandardMaterial({ color: 0xbe123c, roughness: 0.32 }));
    valveBody.rotation.x = Math.PI / 2;
    valveBody.position.set(-6.8, -2.1, 2.0);
    grp.add(valveBody);
    // Black drain hose into Sump Chamber 1 (Filter Sock)
    const drainCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-17.8, 0.2, 0.8),
      new THREE.Vector3(-17.2, -4.5, 0.8),
      new THREE.Vector3(-16.6, -9.2, 0.8),
    ]);
    grp.add(new THREE.Mesh(new THREE.TubeGeometry(drainCurve, 16, 0.42, 8, false), drainMat));

    // 3-Chamber Glass Sump (x ∈ [-19.8, -1.4], y ∈ [-15.8, -7.0])
    const sumpGlass = new THREE.Mesh(
      new THREE.BoxGeometry(18.4, 8.8, 9.2),
      new THREE.MeshPhysicalMaterial({ color: 0x7dd3fc, transparent: true, opacity: 0.14, roughness: 0.08, depthWrite: false })
    );
    sumpGlass.position.set(-10.6, -11.4, 0); grp.add(sumpGlass);
    const sumpRim = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(18.4, 8.8, 9.2)),
      new THREE.LineBasicMaterial({ color: 0x475569 })
    );
    sumpRim.position.set(-10.6, -11.4, 0); grp.add(sumpRim);
    // Internal glass divider baffles
    [-14.2, -7.4].forEach(bx => {
      const baf = new THREE.Mesh(
        new THREE.BoxGeometry(0.18, 7.2, 8.8),
        new THREE.MeshPhysicalMaterial({ color: 0xbae6fd, transparent: true, opacity: 0.35, roughness: 0.1 })
      );
      baf.position.set(bx, -12.1, 0); grp.add(baf);
    });
    // Chamber 1: White hanging filter sock
    const sock = new THREE.Mesh(
      new THREE.CylinderGeometry(1.15, 0.85, 3.6, 14),
      new THREE.MeshStandardMaterial({ color: 0xf1f5f9, roughness: 0.9 })
    );
    sock.position.set(-16.6, -10.8, 0.8); grp.add(sock);
    // Chamber 2: Black & white bio-media bed
    const bio = new THREE.Mesh(
      new THREE.BoxGeometry(6.4, 4.4, 8.2),
      new THREE.MeshStandardMaterial({ map: makeBioMediaTex(), roughness: 0.78 })
    );
    bio.position.set(-10.8, -13.4, 0); grp.add(bio);
    // Chamber 3 (Return / Evaporation Pump Chamber): Water Volume + Normal/Low Waterlines
    const c3Water = new THREE.Mesh(
      new THREE.BoxGeometry(5.6, 5.4, 8.4),
      new THREE.MeshPhysicalMaterial({ color: 0x0ea5e9, transparent: true, opacity: 0.24, roughness: 0.1, depthWrite: false })
    );
    c3Water.position.set(-4.4, -12.9, 0); grp.add(c3Water);
    // Normal (Green) & Low-Trigger (Red) waterline markers on front glass
    const normalLine = new THREE.Mesh(new THREE.BoxGeometry(5.5, 0.12, 0.12), new THREE.MeshBasicMaterial({ color: 0x16a34a }));
    normalLine.position.set(-4.4, -9.9, 4.65); grp.add(normalLine);
    const lowLine = new THREE.Mesh(new THREE.BoxGeometry(5.5, 0.12, 0.12), new THREE.MeshBasicMaterial({ color: 0xef4444 }));
    lowLine.position.set(-4.4, -11.4, 4.65); grp.add(lowLine);
    const wlTag = makeTagPlane("綠:正常水位 / 紅:低水位補水", "#0f172a", "#fde68a", 8.0, 0.88);
    wlTag.position.set(-4.8, -10.65, 5.1); grp.add(wlTag);

    // Detailed 24V Main Circulation Pump (NC2) inside Sump Chamber 3
    const p2Grp = new THREE.Group();
    const p2Body = new THREE.Mesh(new THREE.BoxGeometry(2.8, 2.1, 2.4), new THREE.MeshStandardMaterial({ color: 0x1d4ed8, roughness: 0.35, metalness: 0.2 }));
    p2Grp.add(p2Body);
    const p2Grate = new THREE.Mesh(new THREE.BoxGeometry(0.4, 1.5, 1.8), new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.6 }));
    p2Grate.position.set(-1.55, -0.1, 0); p2Grp.add(p2Grate);
    const p2Out = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.42, 1.0, 12), new THREE.MeshStandardMaterial({ color: 0x334155 }));
    p2Out.position.set(0.3, 1.3, 0); p2Grp.add(p2Out);
    p2Grp.position.set(-4.6, -14.3, 0.4);
    grp.add(p2Grp);
    const p2Tag = makeTagPlane("24V 主循環泵 (NC2 常閉)\\n斷電續轉保溶氧", "#1e3a8a", "#eff6ff", 8.2, 1.45);
    p2Tag.position.set(-10.6, -17.6, 5.9); grp.add(p2Tag);
    gSiteDetails.hasCircPump = true;

    // Circulation Return Pipe (blue-grey) rising back to main tank + animated upward blue beads
    const circPipeCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-4.3, -13.0, 0.4),
      new THREE.Vector3(-4.3, -6.4, -0.8),
      new THREE.Vector3(-8.8, -1.6, -0.8),
      new THREE.Vector3(-14.6, 2.2, -1.8),
    ]);
    grp.add(new THREE.Mesh(new THREE.TubeGeometry(circPipeCurve, 28, 0.34, 10, false), new THREE.MeshStandardMaterial({ color: 0x3b82f6, transparent: true, opacity: 0.72, roughness: 0.3 })));
    const circBeadGeo = new THREE.SphereGeometry(0.24, 8, 8);
    const circBeadMat = new THREE.MeshBasicMaterial({ color: 0xbae6fd });
    for (let i = 0; i < 6; i++) {
      const bm = new THREE.Mesh(circBeadGeo, circBeadMat);
      grp.add(bm);
      gSiteAnim.circBeads.push({ mesh: bm, phase: i / 6 });
    }
    gSiteAnim.circCurve = circPipeCurve;

    // A02YYUW Black Dual-Ear Waterproof Ultrasonic Sensor mounted directly above Sump Chamber 3 + animated sonar waves!
    const usBracket = new THREE.Mesh(new THREE.BoxGeometry(0.4, 2.2, 3.0), aluMat);
    usBracket.position.set(-3.8, -5.0, 1.2); grp.add(usBracket);
    const usBlkMat = new THREE.MeshStandardMaterial({ color: 0x18181b, roughness: 0.38, metalness: 0.18 });
    const usHead = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.72, 1.45), usBlkMat);
    usHead.position.set(-3.8, -5.9, 1.8); grp.add(usHead);
    [-1.55, 1.55].forEach(ex => {
      const ear = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.38, 0.28, 12), usBlkMat);
      ear.position.set(-3.8 + ex, -5.85, 1.8); grp.add(ear);
    });
    const usCone = new THREE.Mesh(
      new THREE.ConeGeometry(2.15, 3.8, 20, 1, true),
      new THREE.MeshBasicMaterial({ color: 0x06b6d4, transparent: true, opacity: 0.14, side: THREE.DoubleSide, depthWrite: false })
    );
    usCone.position.set(-3.8, -8.1, 1.8); grp.add(usCone);
    for (let i = 0; i < 3; i++) {
      const rm = new THREE.MeshBasicMaterial({ color: 0x22d3ee, transparent: true, opacity: 0.75, side: THREE.DoubleSide });
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.8, 0.06, 8, 22), rm);
      ring.rotation.x = Math.PI / 2;
      ring.position.set(-3.8, -6.5, 1.8);
      grp.add(ring);
      gSiteAnim.sonarRings.push({ mesh: ring, mat: rm, phase: i / 3 });
    }
    const usTag = makeTagPlane("A02YYUW 超聲波測水位\\n判斷蒸發 → 啟動補水", "#0e7490", "#ecfeff", 7.8, 1.45);
    usTag.position.set(-11.6, -5.2, 5.9); grp.add(usTag);
    gSiteDetails.hasUltrasonicSonar = true;

    // Cyan UART1 Signal Cable from A02YYUW -> drops down LEFT of Box B into U-drip loop -> enters Box B BOTTOM!
    const usSigCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-3.8, -5.5, 1.8),
      new THREE.Vector3(2.8, -4.6, 2.2),
      new THREE.Vector3(9.3, -5.4, 2.8),
      new THREE.Vector3(9.4, -13.9, 3.6),
      new THREE.Vector3(10.6, -14.2, 3.6),
      new THREE.Vector3(11.8, -13.9, 3.6),
      new THREE.Vector3(11.8, -12.2, 3.6),
    ]);
    grp.add(new THREE.Mesh(new THREE.TubeGeometry(usSigCurve, 28, 0.12, 6, false), new THREE.MeshBasicMaterial({ color: 0x06b6d4 })));

    // === 5. LOWER-RIGHT BAY: Translucent Smoke-Blue Square Jerrycan + 12V Top-Up Pump (NO1) + Hose + Box B ===
    const jerry = new THREE.Mesh(
      new THREE.BoxGeometry(6.6, 8.2, 5.8),
      new THREE.MeshPhysicalMaterial({ color: 0x3b6088, transparent: true, opacity: 0.34, roughness: 0.22, depthWrite: false })
    );
    jerry.position.set(4.5, -11.8, 0.8); grp.add(jerry);
    const jerryRim = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(6.64, 8.24, 5.84)),
      new THREE.LineBasicMaterial({ color: 0x1e3a8a })
    );
    jerryRim.position.set(4.5, -11.8, 0.8); grp.add(jerryRim);
    // Molded blue screw cap (left) & carry handle (right) matching real photo!
    const jCap = new THREE.Mesh(new THREE.CylinderGeometry(1.15, 1.2, 0.85, 18), new THREE.MeshStandardMaterial({ color: 0x2563eb, roughness: 0.35 }));
    jCap.position.set(2.8, -7.3, 1.0); grp.add(jCap);
    const jHandle = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.65, 1.1), new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.45 }));
    jHandle.position.set(6.0, -7.4, 0.8); grp.add(jHandle);
    // Fresh RO water inside jerrycan
    const jWater = new THREE.Mesh(
      new THREE.BoxGeometry(6.2, 5.8, 5.4),
      new THREE.MeshPhysicalMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.20, roughness: 0.1, depthWrite: false })
    );
    jWater.position.set(4.5, -12.8, 0.8); grp.add(jWater);

    // Detailed 12V Top-Up Pump (NO1) clearly visible inside jerrycan bottom!
    const p1Grp = new THREE.Group();
    const p1Body = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 0.95, 2.1, 14), new THREE.MeshStandardMaterial({ color: 0xea580c, roughness: 0.35 }));
    p1Body.rotation.z = Math.PI / 2;
    p1Grp.add(p1Body);
    const p1Cap = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.36, 0.8, 10), new THREE.MeshStandardMaterial({ color: 0x1f2937 }));
    p1Cap.position.set(-0.5, 0.9, 0); p1Grp.add(p1Cap);
    p1Grp.position.set(4.3, -14.3, 1.2);
    grp.add(p1Grp);
    const p1Tag = makeTagPlane("12V 補水泵 (NO1 常開)\\n低水位自動啟動・斷電停", "#c2410c", "#fff7ed", 8.2, 1.45);
    p1Tag.position.set(4.8, -17.6, 5.9); grp.add(p1Tag);
    gSiteDetails.hasTopupPump = true;

    // Translucent Silicone Top-Up Hose (air-gap above sump waterline — anti-siphon!) + animated orange flow beads
    const topupHoseCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(3.8, -13.4, 1.2),
      new THREE.Vector3(2.8, -6.4, 1.2),
      new THREE.Vector3(0.4, -4.6, 2.0),
      new THREE.Vector3(-2.4, -5.2, 2.2),
      new THREE.Vector3(-2.6, -7.8, 2.2),
    ]);
    grp.add(new THREE.Mesh(new THREE.TubeGeometry(topupHoseCurve, 26, 0.22, 8, false), new THREE.MeshStandardMaterial({ color: 0xf97316, transparent: true, opacity: 0.78, roughness: 0.25 })));
    const topBeadGeo = new THREE.SphereGeometry(0.20, 8, 8);
    const topBeadMat = new THREE.MeshBasicMaterial({ color: 0xfed7aa });
    for (let i = 0; i < 6; i++) {
      const bm = new THREE.Mesh(topBeadGeo, topBeadMat);
      grp.add(bm);
      gSiteAnim.topupBeads.push({ mesh: bm, phase: i / 6 });
    }
    gSiteAnim.topupCurve = topupHoseCurve;
    const hoseTag = makeTagPlane("高位補水軟管 (防虹吸)", "#ea580c", "#ffffff", 6.8, 0.92);
    hoseTag.position.set(4.6, -3.5, 5.9); grp.add(hoseTag);

    // === 6. Detailed Box B Main Control Enclosure (300×300×170mm square proportional!) + LA38 E-Stop + Bottom Glands ===
    const boxB = new THREE.Mesh(new THREE.BoxGeometry(8.6, 8.6, 4.4), new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.45 }));
    boxB.position.set(14.6, -8.9, 2.2); grp.add(boxB);
    const boxFace = new THREE.Mesh(new THREE.PlaneGeometry(8.0, 7.9), new THREE.MeshBasicMaterial({ map: makeBoxBFaceTex() }));
    boxFace.position.set(14.6, -8.9, 4.44); grp.add(boxFace);
    // Visible red LA38 E-Stop mushroom button bezel on lower-left front face
    const estopBase = new THREE.Mesh(new THREE.BoxGeometry(1.1, 1.1, 0.3), new THREE.MeshStandardMaterial({ color: 0xeab308 }));
    estopBase.position.set(12.0, -11.4, 4.5); grp.add(estopBase);
    const estopBtn = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.32, 0.45, 14), new THREE.MeshStandardMaterial({ color: 0xdc2626 }));
    estopBtn.rotation.x = Math.PI / 2; estopBtn.position.set(12.0, -11.4, 4.75); grp.add(estopBtn);
    const bbTag = makeTagPlane("Box B 主控箱\\n(300×300×170 IP65)", "#0284c7", "#ffffff", 7.4, 1.18);
    bbTag.position.set(14.6, -15.4, 5.9); grp.add(bbTag);

    // Probe cables ① pH (~1m coaxial) & ② TDS (83cm waterproof): over rear-right rim -> U-drip loop -> B42 rear & middle bottom glands!
    [
      { px: 5.5,  gz: b42Z - 1.35, col: 0x2563eb, rimY: 14.3, dropY: 7.4, xDrop: 21.35 },
      { px: 8.8,  gz: b42Z,        col: 0xf59e0b, rimY: 14.8, dropY: 7.0, xDrop: 21.70 },
    ].forEach(it => {
      const c1 = new THREE.CatmullRomCurve3([
        new THREE.Vector3(it.px, it.rimY, -4.65),
        new THREE.Vector3(it.px, 15.1, -5.4),
        new THREE.Vector3(21.1, 15.1, -4.8),
        new THREE.Vector3(it.xDrop + 0.6, it.dropY, it.gz - 0.6),
        new THREE.Vector3(b42X, it.dropY, it.gz),
        new THREE.Vector3(b42X, b42Y - b42H / 2 - 0.18, it.gz),
      ]);
      grp.add(new THREE.Mesh(new THREE.TubeGeometry(c1, 28, 0.12, 6, false), new THREE.MeshBasicMaterial({ color: it.col })));
    });
    // Bundle 1 (analog 6-wire orange) exits B42 front bottom gland -> down right stand upright -> U-drip loop -> Box B bottom Hole 1
    const b1Curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(b42X, b42Y - b42H / 2 - 0.18, b42Z + 1.35),
      new THREE.Vector3(b42X, 7.6, b42Z + 1.55),
      new THREE.Vector3(21.9, 5.2, 2.0),
      new THREE.Vector3(21.9, -14.75, 3.6),
      new THREE.Vector3(16.25, -14.75, 3.6),
      new THREE.Vector3(16.25, -13.2, 3.6),
    ]);
    grp.add(new THREE.Mesh(new THREE.TubeGeometry(b1Curve, 28, 0.14, 6, false), new THREE.MeshBasicMaterial({ color: 0xea580c })));

    // ③ DS18B20 (2m) & ④ ORP (5m) BYPASS B42 completely -> rear right corner -> U-drip loops -> Box B bottom Hole 2!
    [
      { px: 14.6, gx: 17.15, col: 0x15803d, xDrop: 20.15, uY: -14.25 },
      { px: 17.8, gx: 17.75, col: 0xbe123c, xDrop: 20.55, uY: -14.55 },
    ].forEach(it => {
      const curve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(it.px, 12.2, -4.65),
        new THREE.Vector3(it.px, 15.0, -5.6),
        new THREE.Vector3(it.xDrop, 15.0, -5.6),
        new THREE.Vector3(it.xDrop, 0.6, -2.5),
        new THREE.Vector3(it.xDrop, it.uY, 3.6),
        new THREE.Vector3(it.gx, it.uY, 3.6),
        new THREE.Vector3(it.gx, -13.2, 3.6),
      ]);
      grp.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 28, 0.13, 6, false), new THREE.MeshBasicMaterial({ color: it.col })));
    });

    // Visible black waterproof cable glands along Box B bottom edge (y = -13.2)
    const siteGlandMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.4 });
    [11.8, 12.8, 13.8, 16.25, 17.15, 17.75].forEach(gx => {
      const sg = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.21, 0.42, 10), siteGlandMat);
      sg.position.set(gx, -13.25, 3.6);
      grp.add(sg);
    });

    // Pump 1 (12V Orange) & Pump 2 (24V Blue) power cables -> raised U-drip loops strictly above bottom shelf -> Box B bottom!
    const p1PwrCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(5.2, -14.0, 1.4),
      new THREE.Vector3(9.4, -14.65, 3.6),
      new THREE.Vector3(12.8, -14.65, 3.6),
      new THREE.Vector3(12.8, -13.2, 3.6),
    ]);
    grp.add(new THREE.Mesh(new THREE.TubeGeometry(p1PwrCurve, 18, 0.14, 6, false), new THREE.MeshBasicMaterial({ color: 0xea580c })));
    const p2PwrCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-3.2, -14.3, 0.8),
      new THREE.Vector3(0.0, -15.05, 3.5),
      new THREE.Vector3(13.8, -15.05, 3.5),
      new THREE.Vector3(13.8, -13.2, 3.5),
    ]);
    grp.add(new THREE.Mesh(new THREE.TubeGeometry(p2PwrCurve, 22, 0.14, 6, false), new THREE.MeshBasicMaterial({ color: 0x2563eb })));

    const dripTag = makeTagPlane("U 型滴水彎（孔1: B42 / 孔2: ORP·TMP）", "#0e7490", "#ecfeff", 11.4, 1.05);
    dripTag.position.set(17.8, -17.4, 5.9); grp.add(dripTag);
    gSiteDetails.hasDripLoops = true;

    return grp;
  }

  function ensureGuideComps() {
    if (gCompsBuilt || !gBoxSceneGroup) return;
    const shared = window.__PEARL_3D_SHARED__;
    if (!shared || !shared.buildComponent3D || typeof DATA === "undefined") return;
    gCompsBuilt = true;

    for (const [cid, c] of Object.entries(DATA.components)) {
      const spec = shared.LAYOUT_3D[cid];
      if (!spec) continue;
      const built = shared.buildComponent3D(cid, c, spec, gPickables, gMaxAniso);
      if (built.hasRealTex) gTexturesLoaded++;

      const rim = new THREE.LineSegments(
        new THREE.EdgesGeometry(new THREE.BoxGeometry(spec.w * 1.10, spec.h * 1.10, spec.d * 1.10)),
        new THREE.LineBasicMaterial({ color: 0x0284c7 })
      );
      rim.visible = false;
      built.group.add(rim);
      built.group.visible = false;
      gBoxSceneGroup.add(built.group);
      gCompMeshes[cid] = { group: built.group, mats: built.mats, rim, spec };
    }
  }

  function ensureGuideWires() {
    if (gWiresBuilt || !gBoxSceneGroup) return;
    const shared = window.__PEARL_3D_SHARED__;
    if (!shared || !shared.computeWire3DPoints || typeof DATA === "undefined") return;
    gWiresBuilt = true;

    DATA.wires.forEach((w, idx) => {
      const ptsRaw = shared.computeWire3DPoints(w, idx, DATA.components, DATA.wires);
      if (!ptsRaw) return;
      const curve = shared.buildStraightOrthoCurve
        ? shared.buildStraightOrthoCurve(ptsRaw, 0.18)
        : new THREE.CatmullRomCurve3(ptsRaw.map(p => new THREE.Vector3(p[0], p[1], p[2])), false, "centripetal", 0.08);
      const rad = w.layer === "power_12v" || w.layer === "light_24v" ? 0.095 : 0.068;
      const geo = (shared.buildSharpOrthoTubeGeometry && curve.curves)
        ? shared.buildSharpOrthoTubeGeometry(curve, rad, 6)
        : new THREE.TubeGeometry(curve, curve.curves ? Math.max(20, Math.min(84, curve.curves.length * 8)) : 24, rad, 6, false);
      const wCol = new THREE.Color(w.color_hex);
      if (wCol.convertSRGBToLinear) wCol.convertSRGBToLinear();
      const mat = new THREE.MeshStandardMaterial({
        color: wCol,
        roughness: 0.28,
        transparent: true,
        opacity: 0.94,
        emissive: 0x000000,
        emissiveIntensity: 0,
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.userData = { kind: "wire", id: w.id };
      mesh.visible = false;
      gBoxSceneGroup.add(mesh);
      gPickables.push(mesh);
      gWireMeshes[w.id] = { mesh, mat, wire: w };
    });
  }

  function buildSensorsMountScene() {
    const grp = new THREE.Group();
    const shared = window.__PEARL_3D_SHARED__;
    const texMap = window.PEARL_PART_TEXTURES || {};
    const texLoader = new THREE.TextureLoader();

    function makeRealPhotoPlane(key, w, h) {
      const uri = texMap[key];
      if (!uri) return null;
      const tx = texLoader.load(uri);
      if (THREE.sRGBEncoding) tx.encoding = THREE.sRGBEncoding;
      tx.anisotropy = gMaxAniso;
      return new THREE.Mesh(
        new THREE.PlaneGeometry(w, h),
        new THREE.MeshBasicMaterial({ map: tx, transparent: true, alphaTest: 0.06, side: THREE.DoubleSide })
      );
    }

    function addWire(pts, colorHex, rad) {
      const curve = new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(p[0], p[1], p[2])));
      grp.add(new THREE.Mesh(
        new THREE.TubeGeometry(curve, Math.max(14, pts.length * 6), rad || 0.12, 8, false),
        new THREE.MeshBasicMaterial({ color: colorHex })
      ));
    }

    // 1. Clean laboratory wall backdrop (behind dry zone)
    const wallBg = new THREE.Mesh(
      new THREE.PlaneGeometry(46, 32),
      new THREE.MeshBasicMaterial({ color: 0xf1f5f9 })
    );
    wallBg.position.set(0.5, 3.0, -4.5);
    grp.add(wallBg);

    // Wall mounting rail behind B42
    const railBar = new THREE.Mesh(
      new THREE.BoxGeometry(38.0, 0.7, 0.5),
      new THREE.MeshStandardMaterial({ color: 0x94a3b8, metalness: 0.6, roughness: 0.35 })
    );
    railBar.position.set(0.5, 11.4, -2.5);
    grp.add(railBar);

    // 2. B42 IP67 Waterproof Box (F2: 158 x 90 x 60 mm, mounted high & dry on top-left)
    const b42X = -8.0, b42Y = 11.6, b42W = 16.4, b42H = 9.4, b42D = 4.6;
    const absMat = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.42, metalness: 0.05 });
    const absDarkMat = new THREE.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.55, metalness: 0.05 });
    const b42Back = new THREE.Mesh(new THREE.BoxGeometry(b42W, b42H, 0.35), absDarkMat);
    b42Back.position.set(b42X, b42Y, -1.5);
    grp.add(b42Back);
    [
      [b42W, 0.38, b42D, b42X, b42Y + b42H / 2, 0.6],
      [b42W, 0.38, b42D, b42X, b42Y - b42H / 2, 0.6],
      [0.38, b42H, b42D, b42X - b42W / 2, b42Y, 0.6],
      [0.38, b42H, b42D, b42X + b42W / 2, b42Y, 0.6],
    ].forEach(([w, h, d, x, y, z]) => {
      const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), absMat);
      m.position.set(x, y, z);
      grp.add(m);
    });
    const b42Lid = new THREE.Mesh(
      new THREE.PlaneGeometry(b42W, b42H),
      new THREE.MeshBasicMaterial({ color: 0x0284c7, transparent: true, opacity: 0.05, depthWrite: false, side: THREE.DoubleSide })
    );
    b42Lid.position.set(b42X, b42Y, 2.95);
    b42Lid.renderOrder = 1;
    grp.add(b42Lid);
    const b42Edges = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(b42W, b42H, b42D)),
      new THREE.LineBasicMaterial({ color: 0x0369a1 })
    );
    b42Edges.position.set(b42X, b42Y, 0.6);
    grp.add(b42Edges);
    const screwMat = new THREE.MeshStandardMaterial({ color: 0x64748b, metalness: 0.85, roughness: 0.25 });
    [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([sx, sy]) => {
      const sc = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.35, 10), screwMat);
      sc.rotation.x = Math.PI / 2;
      sc.position.set(b42X + sx * (b42W / 2 - 0.65), b42Y + sy * (b42H / 2 - 0.65), 2.92);
      grp.add(sc);
    });

    // Two 5V transmitter boards mounted 90° VERTICALLY (sockets facing straight DOWN toward bottom glands!)
    // Exact UV -> World transform for rotation.z = +Math.PI / 2:
    //   worldX = cx + (v - 0.5) * origH,  worldY = cy + (u - 0.5) * origW
    function uvToWorld4g(it, u, v) {
      return [
        it.x + (v - 0.5) * it.origH,
        it.y + (u - 0.5) * it.origW,
      ];
    }
    const phBoard = {
      key: "ph_4502c", x: -12.6, y: 11.4, origW: 5.4, origH: 2.8, rotZ: Math.PI / 2,
      label: "PH-4502C\\n(BNC 朝下)",
      holes: [[0.312, 0.129], [0.314, 0.876], [0.851, 0.119], [0.847, 0.874]],
      pins: { Vplus: [0.96, 0.260], G1: [0.96, 0.345], G2: [0.96, 0.430], Po: [0.96, 0.515], Do: [0.96, 0.600], To: [0.96, 0.685] },
      sock: [0.02, 0.500],
    };
    const tdsBoard = {
      key: "tds_sen0244", x: -6.8, y: 11.4, origW: 4.8, origH: 2.6, rotZ: Math.PI / 2,
      label: "TDS SEN0244\\n(探頭座朝下)",
      holes: [[0.183, 0.101], [0.182, 0.887], [0.753, 0.099], [0.753, 0.885]],
      pins: { GND: [0.96, 0.374], VCC: [0.96, 0.494], A: [0.96, 0.620] },
      sock: [0.02, 0.500],
    };
    const nylonMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.4 });
    [phBoard, tdsBoard].forEach(it => {
      // M2.5 black nylon standoffs placed at the EXACT 4 PCB mounting holes (behind vertical board)
      it.holes.forEach(([hu, hv]) => {
        const [hx, hy] = uvToWorld4g(it, hu, hv);
        const post = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.14, 1.5, 8), nylonMat);
        post.rotation.x = Math.PI / 2;
        post.position.set(hx, hy, -0.2);
        grp.add(post);
      });
      const boardPlane = makeRealPhotoPlane(it.key, it.origW, it.origH);
      if (boardPlane) {
        boardPlane.rotation.z = it.rotZ;
        boardPlane.position.set(it.x, it.y, 0.55);
        boardPlane.renderOrder = 6;
        boardPlane.userData = { kind: "comp", id: it.key };
        grp.add(boardPlane);
        gPickables.push(boardPlane);
      }
      const subTag = makeTagPlane(it.label, "#0f172a", "#e0f2fe", 4.6, 1.15);
      subTag.position.set(it.x, 15.25, 2.98);
      grp.add(subTag);
    });

    // 3 Bottom Cable Glands on B42 (strictly bottom wall y = b42Y - b42H/2 = 6.9)
    const b42BotY = b42Y - b42H / 2;
    const glandMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.35 });
    [
      { x: -12.6, r: 0.46, tag: "M16 (pH)" },
      { x: -6.8,  r: 0.36, tag: "M12 (TDS)" },
      { x: -1.6,  r: 0.42, tag: "M12 (束1出箱)" },
    ].forEach(g => {
      const gm = new THREE.Mesh(new THREE.CylinderGeometry(g.r, g.r * 1.12, 1.1, 12), glandMat);
      gm.position.set(g.x, b42BotY - 0.15, 0.7);
      grp.add(gm);
      const gt = makeTagPlane(g.tag, "#334155", "#f8fafc", 4.0, 0.78);
      gt.position.set(g.x, b42BotY - 1.05, 2.4);
      grp.add(gt);
    });

    // === INTERNAL WIRES INSIDE B42 (PIN-EXACT alignment matching Tab 2 & real PCB silkscreen!) ===
    const phSock = uvToWorld4g(phBoard, phBoard.sock[0], phBoard.sock[1]);
    const phV = uvToWorld4g(phBoard, phBoard.pins.Vplus[0], phBoard.pins.Vplus[1]);
    const phG = uvToWorld4g(phBoard, phBoard.pins.G1[0], phBoard.pins.G1[1]);
    const phPo = uvToWorld4g(phBoard, phBoard.pins.Po[0], phBoard.pins.Po[1]);

    // 1) PH-4502C bottom BNC -> flexible curved coaxial cable (~100cm) through M16 (pH) gland to Probe 1
    const bncCollar = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 0.72, 12), new THREE.MeshStandardMaterial({ color: 0x94a3b8, metalness: 0.85, roughness: 0.25 }));
    bncCollar.position.set(phSock[0], phSock[1] - 0.35, 0.72); grp.add(bncCollar);
    addWire([[phSock[0], phSock[1] - 0.65, 0.72], [-13.15, 7.6, 0.72], [-12.6, b42BotY - 0.4, 0.72], [-13.3, 5.1, 0.65], [-12.15, 4.1, 0.55], [-12.6, 3.2, 0.42]], 0xca8a04, 0.15);
    const phCableTag = makeTagPlane("BNC 同軸軟線 (~100cm)", "#854d0e", "#fef9c3", 4.7, 0.66);
    phCableTag.position.set(-15.6, 4.65, 2.2); grp.add(phCableTag);
    // 2) PH-4502C top 6-pin header (V+ / G / G / Po / Do / To):
    //    Red(5V) -> Pin 1 V+ | Black(GND) -> Pin 2 G | Yellow(PO) -> Pin 4 Po (NEVER To!)
    //    Route strictly vertically up from each pin tip before bending right (zero pin crossing)
    addWire([[phV[0], phV[1], 0.68], [phV[0], phV[1] + 0.56, 0.72], [-1.95, phV[1] + 0.56, 0.72], [-1.95, b42BotY, 0.72]], 0xdc2626, 0.08);
    addWire([[phG[0], phG[1], 0.68], [phG[0], phG[1] + 0.36, 0.74], [-1.68, phG[1] + 0.36, 0.74], [-1.68, b42BotY, 0.74]], 0x1e293b, 0.08);
    addWire([[phPo[0], phPo[1], 0.68], [phPo[0], phPo[1] + 0.16, 0.76], [-1.42, phPo[1] + 0.16, 0.76], [-1.42, b42BotY, 0.76]], 0xeab308, 0.08);

    const tdsSock = uvToWorld4g(tdsBoard, tdsBoard.sock[0], tdsBoard.sock[1]);
    const tdsG = uvToWorld4g(tdsBoard, tdsBoard.pins.GND[0], tdsBoard.pins.GND[1]);
    const tdsV = uvToWorld4g(tdsBoard, tdsBoard.pins.VCC[0], tdsBoard.pins.VCC[1]);
    const tdsA = uvToWorld4g(tdsBoard, tdsBoard.pins.A[0], tdsBoard.pins.A[1]);

    // 3) TDS SEN0244 bottom XH2.54-2P plug -> flexible curved waterproof cable (83cm) through M12 (TDS) gland to Probe 2
    const xhPlug = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.65, 0.42), new THREE.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.4 }));
    xhPlug.position.set(tdsSock[0], tdsSock[1] - 0.32, 0.72); grp.add(xhPlug);
    addWire([[tdsSock[0], tdsSock[1] - 0.60, 0.72], [-7.25, 7.6, 0.72], [-6.8, b42BotY - 0.4, 0.72], [-6.5, 5.2, 0.65], [-5.2, 4.2, 0.55], [-4.6, 3.2, 0.42]], 0x0284c7, 0.14);
    const tdsCableTag = makeTagPlane("XH2.54 防水軟線 (83cm)", "#075985", "#e0f2fe", 4.9, 0.66);
    tdsCableTag.position.set(-8.6, 4.65, 2.2); grp.add(tdsCableTag);
    // 4) TDS SEN0244 top 3-pin header (- / + / A):
    //    Black(GND) -> Pin 1 (-) | Red(5V) -> Pin 2 (+) | Blue(AO) -> Pin 3 (A)
    //    (Previously Red/Black were reversed & Blue crossed pins — now 100% pin-exact!)
    addWire([[tdsG[0], tdsG[1], 0.68], [tdsG[0], tdsG[1] + 0.48, 0.78], [-2.12, tdsG[1] + 0.48, 0.78], [-2.12, b42BotY, 0.78]], 0x1e293b, 0.08);
    addWire([[tdsV[0], tdsV[1], 0.68], [tdsV[0], tdsV[1] + 0.28, 0.80], [-1.82, tdsV[1] + 0.28, 0.80], [-1.82, b42BotY, 0.80]], 0xdc2626, 0.08);
    addWire([[tdsA[0], tdsA[1], 0.68], [tdsA[0], tdsA[1] + 0.12, 0.82], [-1.22, tdsA[1] + 0.12, 0.82], [-1.22, b42BotY, 0.82]], 0x2563eb, 0.08);

    const b42Banner = makeTagPlane("B42 防水箱（F2：158×90×60 mm IP67）\\n變送板 90° 垂直裝盒 · 僅箱底開 3 孔", "#0369a1", "#f0f9ff", 16.4, 1.85);
    b42Banner.position.set(b42X, b42Y + b42H / 2 + 1.35, 1.8);
    grp.add(b42Banner);

    // 3. Top-Right Dry Callout Card (explaining DS18B20 & ORP bypass B42)
    const rightBanner = makeTagPlane("③ DS18B20 ＋ ④ ORP（不入 B42）\\n原裝防水探頭線由缸邊直走束 2 → Box B 孔 2", "#065f46", "#ecfdf5", 16.4, 2.05);
    rightBanner.position.set(10.0, 12.6, 1.4);
    grp.add(rightBanner);
    const rightSub = makeTagPlane("實物：① 可充式 pH 探頭 ｜ ② SEN0244 TDS\\n③ 不鏽鋼 DS18B20 ｜ ④ RS485 工業 ORP", "#334155", "#ffffff", 16.4, 2.05);
    rightSub.position.set(10.0, 9.8, 1.4);
    grp.add(rightSub);

    // 4. Rimless Aquarium Tank Cross-Section & Water Volume (y ∈ [-6.8, +3.2])
    const tankW = 35.6, tankH = 10.0, tankD = 7.6;
    const glassMat = new THREE.MeshPhysicalMaterial({
      color: 0xe0f2fe, transparent: true, opacity: 0.16, roughness: 0.1, depthWrite: false, side: THREE.DoubleSide
    });
    const tankFront = new THREE.Mesh(new THREE.PlaneGeometry(tankW, tankH), glassMat);
    tankFront.position.set(-0.2, -1.8, tankD / 2);
    tankFront.renderOrder = 6;
    grp.add(tankFront);
    const tankBack = new THREE.Mesh(new THREE.PlaneGeometry(tankW, tankH), glassMat);
    tankBack.position.set(-0.2, -1.8, -tankD / 2);
    grp.add(tankBack);
    const tankEdges = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(tankW, tankH, tankD)),
      new THREE.LineBasicMaterial({ color: 0x0284c7, transparent: true, opacity: 0.72 })
    );
    tankEdges.position.set(-0.2, -1.8, 0);
    grp.add(tankEdges);

    // Translucent freshwater volume (waterline at y = +1.0)
    const waterVol = new THREE.Mesh(
      new THREE.BoxGeometry(tankW - 0.3, 7.6, tankD - 0.3),
      new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.16, depthWrite: false })
    );
    waterVol.position.set(-0.2, -2.85, 0);
    grp.add(waterVol);
    const waterTop = new THREE.Mesh(
      new THREE.PlaneGeometry(tankW - 0.3, tankD - 0.3),
      new THREE.MeshBasicMaterial({ color: 0x0ea5e9, transparent: true, opacity: 0.28, depthWrite: false, side: THREE.DoubleSide })
    );
    waterTop.rotation.x = -Math.PI / 2;
    waterTop.position.set(-0.2, 0.95, 0);
    grp.add(waterTop);

    // Waterline bar & label
    const wlBar = new THREE.Mesh(
      new THREE.BoxGeometry(tankW, 0.12, 0.14),
      new THREE.MeshBasicMaterial({ color: 0x0284c7 })
    );
    wlBar.position.set(-0.2, 0.98, tankD / 2 + 0.08);
    grp.add(wlBar);
    const wlTag = makeTagPlane("▲ 最高水位線", "#0284c7", "#ffffff", 4.6, 0.85);
    wlTag.position.set(-15.5, 2.05, tankD / 2 + 0.4);
    grp.add(wlTag);

    // 5. Four REAL PURCHASED PROBE PHOTOS mounted Left -> Right on Aquarium Rim (y = +3.2)
    const clipMat = new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.3, metalness: 0.35 });
    const rimY = 3.2;
    [-12.6, -4.6, 4.4, 12.6].forEach(px => {
      const clip = new THREE.Mesh(new THREE.BoxGeometry(1.7, 0.72, 1.8), clipMat);
      clip.position.set(px, rimY, 0.2);
      grp.add(clip);
    });

    // Spacing callouts between probes (explicit cm distances!)
    [
      { x: -8.6, txt: "← 隔開 ≥8 cm →", w: 4.5, fg: "#334155", bg: "#f8fafc" },
      { x: -0.1, txt: "← 類比/數位隔開 ≥15 cm →", w: 6.4, fg: "#9a3412", bg: "#ffedd5" },
      { x: 8.5,  txt: "← 隔開 ≥8 cm →", w: 4.5, fg: "#334155", bg: "#f8fafc" },
    ].forEach(it => {
      const spTag = makeTagPlane(it.txt, it.fg, it.bg, it.w, 0.80);
      spTag.position.set(it.x, 2.55, 2.6);
      grp.add(spTag);
    });

    // ① pH Real Photo Probe (极客创享 可充式藍頭玻璃探頭, glass bulb submerged, top cap above water)
    const phImg = makeRealPhotoPlane("probe_ph", 1.55, 7.6);
    if (phImg) { phImg.position.set(-12.6, -0.2, 0.55); phImg.renderOrder = 5; phImg.userData = { kind: "comp", id: "ph_4502c" }; grp.add(phImg); gPickables.push(phImg); }

    // ② TDS Real Photo Probe (DFRobot SEN0244 黑色雙針探頭, needles submerged, top collar >=2cm ABOVE water!)
    const tdsImg = makeRealPhotoPlane("probe_tds", 1.15, 7.2);
    if (tdsImg) { tdsImg.position.set(-4.6, -0.35, 0.55); tdsImg.renderOrder = 5; tdsImg.userData = { kind: "comp", id: "tds_sen0244" }; grp.add(tdsImg); gPickables.push(tdsImg); }
    const tdsWarn = makeTagPlane("⚠️ 黑色膠套離水面 ≥2cm", "#b91c1c", "#fef2f2", 5.8, 0.82);
    tdsWarn.position.set(-4.6, 4.55, 2.4);
    grp.add(tdsWarn);

    // ③ DS18B20 Real Photo Probe (不鏽鋼直管全浸)
    const dsImg = makeRealPhotoPlane("probe_ds18b20", 1.05, 7.2);
    if (dsImg) { dsImg.position.set(4.4, -1.2, 0.55); dsImg.renderOrder = 5; dsImg.userData = { kind: "comp", id: "ds18b20" }; grp.add(dsImg); gPickables.push(dsImg); }
    addWire([
      [4.4, 2.35, 0.55], [4.4, 4.3, 0.55], [5.8, 5.2, 0.8],
      [17.8, 5.2, 0.8], [18.5, 4.4, 0.8], [18.5, -8.8, 0.8], [17.4, -9.6, 0.8], [16.6, -8.7, 0.8]
    ], 0x15803d, 0.13);

    // ④ ORP Real Photo Probe (秉晟传感 RS485 工業電極)
    const orpImg = makeRealPhotoPlane("probe_orp", 1.65, 7.6);
    if (orpImg) { orpImg.position.set(12.6, -0.45, 0.55); orpImg.renderOrder = 5; orpImg.userData = { kind: "comp", id: "orp_sensor" }; grp.add(orpImg); gPickables.push(orpImg); }
    addWire([
      [12.6, 3.3, 0.55], [12.6, 4.4, 0.55], [13.8, 4.7, 0.8],
      [18.7, 4.7, 0.8], [19.2, 4.0, 0.8], [19.2, -9.2, 0.8], [17.8, -10.0, 0.8], [17.0, -9.1, 0.8]
    ], 0xbe123c, 0.15);

    // Bundle 1 Outgoing Cable from B42 Right M12 Gland (x = -1.6) -> cleanly outside LEFT of tank -> U-drip loop -> Box B Hole 1
    addWire([
      [-1.6, b42BotY, 0.75], [-1.6, 5.65, 0.9], [-18.6, 5.65, 0.9],
      [-19.2, 4.8, 0.9], [-19.2, -8.8, 0.9], [-17.8, -9.8, 0.9], [-16.6, -8.9, 0.9]
    ], 0xea580c, 0.18);

    // 6. Probe Order Labels (below tank bottom y = -7.85)
    [
      { x: -12.6, txt: "① pH 實物探頭（左）\\n玻璃球浸水 · 直入 B42 左孔", bg: "#eff6ff", fg: "#1d4ed8" },
      { x: -4.6,  txt: "② TDS 實物探頭（中左）\\n雙針浸水 · 直入 B42 中孔", bg: "#f0f9ff", fg: "#0369a1" },
      { x: 4.4,   txt: "③ DS18B20 實物（中右）\\n不鏽鋼全浸 · 不入 B42", bg: "#f0fdf4", fg: "#15803d" },
      { x: 12.6,  txt: "④ ORP 實物電極（右）\\n12V RS485 · 不入 B42", bg: "#fff1f2", fg: "#be123c" },
    ].forEach(it => {
      const t = makeTagPlane(it.txt, it.fg, it.bg, 7.2, 1.45);
      t.position.set(it.x, -7.85, 2.2);
      grp.add(t);
    });

    // 7. Outgoing Bundle Destination Badges (bottom y = -10.45)
    const b1Tag = makeTagPlane("▼ 束 1：類比 6 線（B42 右底孔出）\\n經 U 型滴水彎 → 進 Box B 底孔 1", "#c2410c", "#fff7ed", 15.8, 1.75);
    b1Tag.position.set(-9.2, -10.45, 2.2);
    grp.add(b1Tag);
    const b2Tag = makeTagPlane("▼ 束 2：數位＋12V 7 線（DS18B20/ORP）\\n經 U 型滴水彎 → 進 Box B 底孔 2", "#065f46", "#ecfdf5", 16.4, 1.75);
    b2Tag.position.set(10.0, -10.45, 2.2);
    grp.add(b2Tag);

    return grp;
  }

  function ensureSensorsScene() {
    if (gSensorsBuilt || !gScene) return;
    gSensorsBuilt = true;
    gSensorsGroup = buildSensorsMountScene();
    gSensorsGroup.visible = false;
    gScene.add(gSensorsGroup);
  }

  function ensureSiteScene() {
    if (gSiteBuilt || !gScene) return;
    gSiteBuilt = true;
    gSiteGroup = buildSchoolSiteScene();
    gSiteGroup.visible = false;
    gScene.add(gSiteGroup);
  }

  function initGuide3D() {
    if (gReady || typeof THREE === "undefined") return;
    const shared = window.__PEARL_3D_SHARED__;
    if (!shared) return;

    try {
      gRenderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch (err) {
      container3d.innerHTML = '<div style="padding:20px;color:#475569;font-size:13px;">此環境不支援 WebGL 3D：' + err.message + '</div>';
      return;
    }
    gMaxAniso = gRenderer.capabilities?.getMaxAnisotropy?.() || 4;
    gRenderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    if (THREE.sRGBEncoding) gRenderer.outputEncoding = THREE.sRGBEncoding;
    gRenderer.setSize(container3d.clientWidth || 640, container3d.clientHeight || 420);
    container3d.appendChild(gRenderer.domElement);

    gScene = new THREE.Scene();
    gScene.background = new THREE.Color(0xeef2f6);
    gCam = new THREE.PerspectiveCamera(40, (container3d.clientWidth || 640) / (container3d.clientHeight || 420), 0.1, 420);
    gOrbit.target = new THREE.Vector3(-0.2, 0.2, 1.5);

    gScene.add(new THREE.HemisphereLight(0xffffff, 0xcbd5e1, 0.88));
    const dl = new THREE.DirectionalLight(0xffffff, 0.82);
    dl.position.set(18, 28, 38);
    gScene.add(dl);
    const rimLight = new THREE.DirectionalLight(0xe0f2fe, 0.35);
    rimLight.position.set(-28, -8, 26);
    gScene.add(rimLight);

    // === Group A: Box B unified scene (matches Tab 2 coordinates 1:1!) ===
    gBoxSceneGroup = new THREE.Group();
    gScene.add(gBoxSceneGroup);

    // IP65 Box B Enclosure Shell framing x ∈ [-15.2, +15.2], y ∈ [-14.6, +14.6] (center 0, 0)
    gBoxShellGroup = new THREE.Group();
    const wallMat = new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.52, metalness: 0.08 });
    const backWall = new THREE.Mesh(new THREE.BoxGeometry(31.2, 29.8, 0.45), wallMat);
    backWall.position.set(0.0, 0.0, -0.75);
    gBoxShellGroup.add(backWall);
    [
      [31.2, 0.5, 6.2, 0.0, 14.8, 2.3],
      [31.2, 0.5, 6.2, 0.0, -14.8, 2.3],
      [0.5, 29.8, 6.2, -15.35, 0.0, 2.3],
      [0.5, 29.8, 6.2, 15.35, 0.0, 2.3],
    ].forEach(([w, h, d, x, y, z]) => {
      const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), wallMat);
      m.position.set(x, y, z);
      gBoxShellGroup.add(m);
    });
    const backplate = new THREE.Mesh(
      new THREE.BoxGeometry(29.8, 28.6, 0.24),
      new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.55, metalness: 0.18 })
    );
    backplate.position.set(0.0, 0.0, -0.35);
    gBoxShellGroup.add(backplate);

    // Real 35mm slotted yellow-zinc C45 DIN rail (Step 2a+ shows it; Step 1 hides it!)
    gDinRailGroup = shared.buildDinRail3D
      ? shared.buildDinRail3D(26.8, gMaxAniso)
      : new THREE.Mesh(
          new THREE.BoxGeometry(26.8, 2.2, 0.34),
          new THREE.MeshStandardMaterial({ color: 0xcab058, roughness: 0.30, metalness: 0.72 })
        );
    gDinRailGroup.position.set(0.0, -9.6, -0.02);
    gDinRailRim = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(27.4, 2.65, 0.55)),
      new THREE.LineBasicMaterial({ color: 0x0284c7 })
    );
    gDinRailRim.visible = false;
    gDinRailGroup.add(gDinRailRim);
    gBoxSceneGroup.add(gDinRailGroup);

    // Waterproof cable glands: ALL mounted strictly along Box B BOTTOM wall (y = -14.8)! ZERO top/side glands!
    // Left / Power / Pump / Ultrasonic glands aligned with actual wire xIn positions
    const gMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.4 });
    [-14.60, -13.55, -10.12, -7.32, -4.12, -0.90, 2.15].forEach(gx => {
      const gm = new THREE.Mesh(new THREE.CylinderGeometry(0.46, 0.50, 0.9, 12), gMat);
      gm.position.set(gx, -14.8, 1.8);
      gBoxShellGroup.add(gm);
    });
    // 2 Dedicated, color-coded wide Sensor Gland Ports on Box B bottom wall matching the 2 Top Mini-Boxes!
    // Hole 1 (sky blue): B42 (pH + TDS, 6 wires: xIn ∈ [2.85, 4.15], center 3.50)
    const glandHole1 = new THREE.Mesh(
      new THREE.BoxGeometry(2.05, 0.95, 1.35),
      new THREE.MeshStandardMaterial({ color: 0x0284c7, roughness: 0.32, metalness: 0.15 })
    );
    glandHole1.position.set(3.50, -14.8, 2.05);
    gBoxShellGroup.add(glandHole1);
    const hole1Inner = new THREE.Mesh(new THREE.BoxGeometry(1.65, 1.02, 0.85), gMat);
    hole1Inner.position.set(3.50, -14.8, 2.15);
    gBoxShellGroup.add(hole1Inner);
    const hole1Tag = makeTagPlane("孔1: B42\\n(pH/TDS 6線)", "#0284c7", "#f0f9ff", 4.6, 1.35);
    hole1Tag.position.set(3.50, -13.35, 2.85);
    gBoxShellGroup.add(hole1Tag);

    // Hole 2 (emerald green): DS18B20 + ORP (7 wires: xIn ∈ [13.30, 14.86], center 14.08)
    const glandHole2 = new THREE.Mesh(
      new THREE.BoxGeometry(2.25, 0.95, 1.35),
      new THREE.MeshStandardMaterial({ color: 0x059669, roughness: 0.32, metalness: 0.15 })
    );
    glandHole2.position.set(14.08, -14.8, 2.05);
    gBoxShellGroup.add(glandHole2);
    const hole2Inner = new THREE.Mesh(new THREE.BoxGeometry(1.85, 1.02, 0.85), gMat);
    hole2Inner.position.set(14.08, -14.8, 2.15);
    gBoxShellGroup.add(hole2Inner);
    const hole2Tag = makeTagPlane("孔2: ORP/TMP\\n(7線)", "#059669", "#ecfdf5", 4.8, 1.35);
    hole2Tag.position.set(12.85, -13.35, 2.85);
    gBoxShellGroup.add(hole2Tag);

    const dripShellTag = makeTagPlane("▼ 全部外線經箱底 U 型滴水彎進箱（孔1 / 孔2 分隔） ▼", "#0e7490", "#ecfeff", 20.6, 2.0);
    dripShellTag.position.set(0.0, -23.6, 0.5);
    gBoxShellGroup.add(dripShellTag);
    gBoxSceneGroup.add(gBoxShellGroup);

    // Yellow nylon standoffs under all 7 backplate PCBs (shown Step 3+)
    gStandoffGroup = new THREE.Group();
    const soGeo = new THREE.CylinderGeometry(0.26, 0.26, 0.52, 10);
    soGeo.rotateX(Math.PI / 2);
    const soMat = new THREE.MeshStandardMaterial({ color: 0xf59e0b, emissive: 0xd97706, emissiveIntensity: 0.28, roughness: 0.35 });
    BACKPLATE_IDS.forEach(cid => {
      const p = shared.LAYOUT_3D[cid];
      if (!p) return;
      const dx = p.w * 0.40, dy = p.h * 0.38;
      [[-dx, -dy], [dx, -dy], [-dx, dy], [dx, dy]].forEach(([ox, oy]) => {
        const m = new THREE.Mesh(soGeo, soMat);
        m.position.set(p.x + ox, p.y + oy, 0.02);
        gStandoffGroup.add(m);
      });
    });
    gStandoffGroup.visible = false;
    gBoxSceneGroup.add(gStandoffGroup);

    // Single unified translucent IP65 splashproof box (B42) framing all 4 external top sensors (Step 4f)
    // Cables exit in 2 EMI-separated bundles -> Box B bottom Hole 1 (pH/TDS analog 6w) & Hole 2 (DS18B20/ORP 12V+digital 7w)
    gSensorMiniBoxGroup = new THREE.Group();
    const mbShell = new THREE.Mesh(
      new THREE.BoxGeometry(30.4, 8.6, 2.2),
      new THREE.MeshPhysicalMaterial({ color: 0x0ea5e9, transparent: true, opacity: 0.13, roughness: 0.15, depthWrite: false })
    );
    mbShell.position.set(4.35, 24.3, 0.45);
    gSensorMiniBoxGroup.add(mbShell);
    const mbRim = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(30.48, 8.68, 2.26)),
      new THREE.LineBasicMaterial({ color: 0x0369a1 })
    );
    mbRim.position.set(4.35, 24.3, 0.45);
    gSensorMiniBoxGroup.add(mbRim);
    const mbTag = makeTagPlane("B42 防濺小盒（4 探頭統一收納 · 分孔1/孔2 抗干擾）", "#0369a1", "#f0f9ff", 18.8, 1.25);
    mbTag.position.set(4.35, 29.3, 1.5);
    gSensorMiniBoxGroup.add(mbTag);
    gSensorMiniBoxGroup.visible = false;
    gBoxSceneGroup.add(gSensorMiniBoxGroup);

    // === Full CAD Mouse + Tablet Touch Controls (IDENTICAL to Tab 2) ===
    //   Mouse: Right=Rotate, Middle=Pan, Left=Select, Wheel=Zoom
    //   Touch: 1-finger drag=Rotate, 1-finger tap=Select, 2-finger pinch/drag=Zoom + Pan
    const dom = gRenderer.domElement;
    let gDragging = false, gMoved = false, gDragBtn = -1, lx = 0, ly = 0;
    const gActiveTouches = new Map();
    let gTouchMoved = false, gTouchMultiUsed = false, gLastPinchDist = 0, gLastPinchMidX = 0, gLastPinchMidY = 0;

    function getGuideTouchPair() {
      const pts = Array.from(gActiveTouches.values());
      const dx = pts[1].x - pts[0].x;
      const dy = pts[1].y - pts[0].y;
      return {
        dist: Math.hypot(dx, dy),
        midX: (pts[0].x + pts[1].x) * 0.5,
        midY: (pts[0].y + pts[1].y) * 0.5,
      };
    }

    function handleGuideSelectAt(clientX, clientY) {
      if (GUIDE_STEPS[curStep].mode === "site") return;
      const rect = dom.getBoundingClientRect();
      const mouse = new THREE.Vector2(
        ((clientX - rect.left) / rect.width) * 2 - 1,
        -((clientY - rect.top) / rect.height) * 2 + 1
      );
      const ray = new THREE.Raycaster();
      ray.setFromCamera(mouse, gCam);
      const visTargets = gPickables.filter(o => {
        let cur = o;
        while (cur) { if (!cur.visible) return false; cur = cur.parent; }
        return true;
      });
      const hits = ray.intersectObjects(visTargets, false);
      if (hits.length > 0) {
        const info = hits[0].object.userData;
        if (info.kind === "comp" && typeof showCompInspector === "function") {
          showCompInspector(info.id);
        } else if (info.kind === "wire" && typeof showWireInspector === "function" && typeof DATA !== "undefined") {
          const w = DATA.wires.find(x => x.id === info.id);
          if (w) showWireInspector(w);
        }
      }
    }

    dom.addEventListener("contextmenu", e => e.preventDefault());
    dom.addEventListener("auxclick", e => { if (e.button === 1) e.preventDefault(); });
    dom.addEventListener("mousedown", e => { if (e.button === 1) e.preventDefault(); });
    dom.addEventListener("pointerdown", e => {
      e.stopPropagation();
      if (e.pointerType === "touch") {
        e.preventDefault();
        gActiveTouches.set(e.pointerId, { x: e.clientX, y: e.clientY });
        try { dom.setPointerCapture?.(e.pointerId); } catch (_) {}
        if (gActiveTouches.size === 1) {
          gTouchMoved = false;
          gTouchMultiUsed = false;
        } else if (gActiveTouches.size >= 2) {
          gTouchMultiUsed = true;
          const m = getGuideTouchPair();
          gLastPinchDist = m.dist;
          gLastPinchMidX = m.midX;
          gLastPinchMidY = m.midY;
        }
        return;
      }
      if (e.button === 1) e.preventDefault();
      gDragging = true;
      gMoved = false;
      gDragBtn = e.button;
      lx = e.clientX;
      ly = e.clientY;
      try { dom.setPointerCapture?.(e.pointerId); } catch (_) {}
    });
    dom.addEventListener("pointermove", e => {
      if (e.pointerType === "touch") {
        if (!gActiveTouches.has(e.pointerId)) return;
        e.preventDefault();
        const prev = gActiveTouches.get(e.pointerId);
        const dx = e.clientX - prev.x;
        const dy = e.clientY - prev.y;
        gActiveTouches.set(e.pointerId, { x: e.clientX, y: e.clientY });
        if (gActiveTouches.size === 1 && !gTouchMultiUsed) {
          if (Math.abs(dx) + Math.abs(dy) > 4) gTouchMoved = true;
          gOrbit.theta -= dx * 0.008;
          gOrbit.phi = Math.max(0.25, Math.min(2.85, gOrbit.phi - dy * 0.008));
          gUpdateCam();
        } else if (gActiveTouches.size >= 2) {
          gTouchMultiUsed = true;
          const m = getGuideTouchPair();
          if (gLastPinchDist > 1 && m.dist > 1) {
            gOrbit.radius = Math.max(12, Math.min(170, gOrbit.radius * (gLastPinchDist / m.dist)));
          }
          const panScale = Math.max(0.025, gOrbit.radius * 0.0012);
          gOrbit.target.x -= (m.midX - gLastPinchMidX) * panScale;
          gOrbit.target.y += (m.midY - gLastPinchMidY) * panScale;
          gLastPinchDist = m.dist;
          gLastPinchMidX = m.midX;
          gLastPinchMidY = m.midY;
          gUpdateCam();
        }
        return;
      }
      if (!gDragging) return;
      const dx = e.clientX - lx;
      const dy = e.clientY - ly;
      if (Math.abs(dx) + Math.abs(dy) > 3) gMoved = true;
      lx = e.clientX;
      ly = e.clientY;
      if (gDragBtn === 1) {
        gOrbit.target.x -= dx * 0.06;
        gOrbit.target.y += dy * 0.06;
        gUpdateCam();
      } else if (gDragBtn === 2) {
        gOrbit.theta -= dx * 0.008;
        gOrbit.phi = Math.max(0.25, Math.min(2.85, gOrbit.phi - dy * 0.008));
        gUpdateCam();
      }
    });
    dom.addEventListener("pointercancel", e => {
      if (e.pointerType === "touch") {
        gActiveTouches.delete(e.pointerId);
        if (gActiveTouches.size < 2) gLastPinchDist = 0;
        if (gActiveTouches.size === 0) {
          gTouchMoved = false;
          gTouchMultiUsed = false;
        }
        return;
      }
      gDragging = false;
      gDragBtn = -1;
    });
    dom.addEventListener("pointerup", e => {
      if (e.pointerType === "touch") {
        const wasTap = gActiveTouches.size === 1 && !gTouchMoved && !gTouchMultiUsed;
        gActiveTouches.delete(e.pointerId);
        if (gActiveTouches.size < 2) gLastPinchDist = 0;
        if (gActiveTouches.size === 0) {
          gTouchMoved = false;
          gTouchMultiUsed = false;
        }
        if (wasTap) handleGuideSelectAt(e.clientX, e.clientY);
        return;
      }
      const btn = e.button;
      gDragging = false;
      gDragBtn = -1;
      if (gMoved || btn !== 0) return;
      handleGuideSelectAt(e.clientX, e.clientY);
    });
    dom.addEventListener("wheel", e => {
      e.preventDefault();
      e.stopPropagation();
      gOrbit.radius = Math.max(12, Math.min(170, gOrbit.radius + e.deltaY * 0.035));
      gUpdateCam();
    }, { passive: false });

    gReady = true;
    applyStepTo3D(curStep);
    if (gRenderer && gScene && gCam) gRenderer.render(gScene, gCam);

    // Pre-build shared 38 components silently right after Frame 1 paints
    requestAnimationFrame(() => setTimeout(() => {
      ensureGuideComps();
      if (curStep >= 1 && GUIDE_STEPS[curStep].mode !== "site") applyStepTo3D(curStep);
    }, 16));

    (function loop() {
      requestAnimationFrame(loop);
      if (stage.classList.contains("active") && gRenderer && gScene && gCam) {
        if (gSiteGroup && gSiteGroup.visible) {
          gSiteAnim.t += 0.016;
          gSiteAnim.sonarRings.forEach(r => {
            r.phase = (r.phase + 0.008) % 1.0;
            r.mesh.position.y = -6.3 - r.phase * 3.5;
            const s = 0.45 + r.phase * 1.95;
            r.mesh.scale.set(s, s, 1);
            r.mat.opacity = (1.0 - r.phase) * 0.85;
          });
          if (gSiteAnim.circCurve) {
            gSiteAnim.circBeads.forEach(b => {
              b.phase = (b.phase + 0.0065) % 1.0;
              b.mesh.position.copy(gSiteAnim.circCurve.getPointAt(b.phase));
            });
          }
          if (gSiteAnim.topupCurve) {
            gSiteAnim.topupBeads.forEach(b => {
              b.phase = (b.phase + 0.0075) % 1.0;
              b.mesh.position.copy(gSiteAnim.topupCurve.getPointAt(b.phase));
            });
          }
        }
        gRenderer.render(gScene, gCam);
      }
    })();
    window.addEventListener("resize", gResize);
  }

  function applyStepTo3D(idx) {
    if (!gReady) return;
    const st = GUIDE_STEPS[idx];
    const isSite = st.mode === "site";
    const isSensors = st.mode === "sensors_mount";
    const isBox = !isSite && !isSensors;
    if (isSite) {
      ensureSiteScene();
    } else if (isSensors) {
      ensureSensorsScene();
    } else if (st.showComps && st.showComps.length > 0) {
      ensureGuideComps();
    }
    if (isBox && st.showWires && st.showWires.length > 0) {
      ensureGuideWires();
    }

    if (gBoxSceneGroup) gBoxSceneGroup.visible = isBox;
    if (gBoxShellGroup) gBoxShellGroup.visible = isBox && gShowBoxShell;
    if (gSiteGroup) gSiteGroup.visible = isSite;
    if (gSensorsGroup) gSensorsGroup.visible = isSensors;
    gCurrentNewWiresCount = st.newWires ? st.newWires.length : 0;

    if (isBox) {
      const showSet = new Set(st.showComps || []);
      const hlSet = new Set(st.highlightComps || []);
      Object.entries(gCompMeshes).forEach(([cid, obj]) => {
        const vis = showSet.has(cid);
        obj.group.visible = vis;
        obj.rim.visible = vis && hlSet.has(cid);
        const isEspRemoved = st.espRemoved && cid === "esp32_s3";
        obj.mats.forEach(m => {
          if (!m.alphaTest) {
            if (!cid.startsWith("wago_")) {
              m.transparent = isEspRemoved;
              m.opacity = isEspRemoved ? 0.25 : 1.0;
            } else {
              m.opacity = isEspRemoved ? 0.14 : 0.44;
            }
          } else {
            m.opacity = isEspRemoved ? 0.28 : 1.0;
          }
        });
      });
      if (gDinRailGroup) gDinRailGroup.visible = !!st.showDinRail;
      if (gDinRailRim) gDinRailRim.visible = !!st.highlightDinRail;
      if (gStandoffGroup) gStandoffGroup.visible = !!st.showStandoffs;
      if (gSensorMiniBoxGroup) gSensorMiniBoxGroup.visible = !!st.showMiniBox;

      const showW = new Set(st.showWires || []);
      const newW = new Set(st.newWires || []);
      Object.entries(gWireMeshes).forEach(([wid, obj]) => {
        const vis = showW.has(wid);
        obj.mesh.visible = vis;
        if (vis) {
          const isNew = newW.has(wid);
          obj.mat.opacity = isNew ? 0.98 : 0.22;
          obj.mat.emissive.set(isNew ? obj.mat.color.clone() : new THREE.Color(0x000000));
          obj.mat.emissiveIntensity = isNew ? 0.24 : 0;
        }
      });
    }

    gOrbit.theta = st.cam.theta;
    gOrbit.phi = st.cam.phi;
    gOrbit.radius = st.cam.radius;
    gOrbit.target.set(st.cam.tx, st.cam.ty, st.cam.tz);
    gUpdateCam();
    gResize();
    if (gRenderer && gScene && gCam) gRenderer.render(gScene, gCam);
  }

  function renderUI() {
    const st = GUIDE_STEPS[curStep];
    const tot = totalChecks();
    const dn = doneChecks();
    progPill.textContent = "進度 " + dn + " / " + tot;
    barFill.style.width = (tot ? Math.round((dn / tot) * 100) : 0) + "%";

    stepperEl.innerHTML = GUIDE_STEPS.map((item, i) => {
      const allDone = item.checks.every((_, ci) => !!checkedMap[i + "_" + ci]);
      const cls = "guide-step-chip" + (i === curStep ? " active" : "") + (allDone ? " done" : "");
      return '<button type="button" class="' + cls + '" data-gstep="' + i + '">'
        + '<span class="gsc-num">Step ' + item.code + (allDone ? ' ✓' : '') + '</span>'
        + '<span class="gsc-label">' + item.short + '</span>'
        + '</button>';
    }).join("");
    stepperEl.querySelectorAll("[data-gstep]").forEach(btn => {
      btn.addEventListener("click", () => {
        curStep = Number(btn.getAttribute("data-gstep"));
        renderUI();
      });
    });

    visualTitleEl.textContent = st.mode === "site"
      ? "學校實景 3D 珍珠缸（右上方四探頭＋下方 Box B）"
      : st.mode === "sensors_mount"
      ? "上方 4 探頭＋B42 防水箱實體安裝與排序專圖"
      : "3D 裝箱即時預覽（100% 共用 Tab 2 座標與走線）";
    badgeEl.textContent = "Step " + st.code + "（" + (curStep + 1) + "/" + GUIDE_STEPS.length + "）｜" + st.short;
    capEl.textContent = st.caption;
    titleEl.textContent = st.title;
    wireStatWrap.innerHTML = st.wireNote ? '<span class="guide-wire-stat">' + st.wireNote + '</span>' : "";
    metaEl.textContent = "第 " + (curStep + 1) + " / " + GUIDE_STEPS.length + " 步";

    chkEl.innerHTML = st.checks.map((label, ci) => {
      const key = curStep + "_" + ci;
      const ck = !!checkedMap[key];
      return '<label class="guide-check-item' + (ck ? ' checked' : '') + '">'
        + '<input type="checkbox" data-gchk="' + key + '"' + (ck ? ' checked' : '') + '>'
        + '<span class="guide-step-num">' + (ci + 1) + '.</span>'
        + '<span>' + label + '</span></label>';
    }).join("");
    chkEl.querySelectorAll("[data-gchk]").forEach(inp => {
      inp.addEventListener("change", () => {
        const k = inp.getAttribute("data-gchk");
        if (inp.checked) checkedMap[k] = true;
        else delete checkedMap[k];
        saveProgress();
        renderUI();
      });
    });

    if (notesEl) {
      notesEl.innerHTML = '<strong>⚠️ 注意事項與提示</strong><ul>'
        + (st.notes || []).map(n => '<li>' + n + '</li>').join("")
        + '</ul>';
    }
    if (reasonEl) {
      reasonEl.innerHTML = '<strong>💡 原因：</strong>' + (st.reason || "");
    }

    btnPrev.disabled = curStep === 0;
    btnNext.disabled = curStep === GUIDE_STEPS.length - 1;
    applyStepTo3D(curStep);
  }

  btnPrev.addEventListener("click", () => { if (curStep > 0) { curStep--; renderUI(); } });
  btnNext.addEventListener("click", () => { if (curStep < GUIDE_STEPS.length - 1) { curStep++; renderUI(); } });

  if (btnToggleBox) {
    btnToggleBox.addEventListener("click", () => {
      gShowBoxShell = !gShowBoxShell;
      btnToggleBox.classList.toggle("active", gShowBoxShell);
      btnToggleBox.textContent = gShowBoxShell ? "箱體外框：開" : "箱體外框：關";
      if (gBoxShellGroup) gBoxShellGroup.visible = gShowBoxShell;
      if (gRenderer && gScene && gCam) gRenderer.render(gScene, gCam);
    });
  }

    container3d.parentElement.querySelectorAll("[data-gcam]").forEach(btn => {
    btn.addEventListener("click", () => {
      const m = btn.getAttribute("data-gcam");
      const mode = GUIDE_STEPS[curStep].mode;
      const isSite = mode === "site";
      const isSensors = mode === "sensors_mount";
      if (m === "front") {
        gOrbit.theta = 0.01; gOrbit.phi = 1.52;
        gOrbit.radius = isSensors ? 56 : (isSite ? 72 : 112);
        gOrbit.target.set(isSensors ? 0.5 : (isSite ? 0.8 : -10.5), isSensors ? 2.2 : (isSite ? 0.5 : 2.2), isSensors ? 0 : (isSite ? 0 : 1.5));
      } else if (m === "angle") {
        gOrbit.theta = 0.36; gOrbit.phi = 1.24;
        gOrbit.radius = isSensors ? 60 : (isSite ? 80 : 102);
        gOrbit.target.set(isSensors ? 0.5 : (isSite ? 0.8 : -10.5), isSensors ? 2.2 : (isSite ? 0.5 : 2.2), isSensors ? 0 : (isSite ? 0 : 1.5));
      } else {
        applyStepTo3D(curStep);
        return;
      }
      gUpdateCam();
      if (gRenderer && gScene && gCam) gRenderer.render(gScene, gCam);
    });
  });

  document.getElementById("btnGuideExport").addEventListener("click", () => {
    const payload = { version: 2, key: STORAGE_KEY, exportedAt: new Date().toISOString(), curStep, checkedMap };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = "pearl-tank-guide-progress.json";
    document.body.appendChild(a); a.click(); a.remove();
    URL.revokeObjectURL(url);
  });

  const fileInput = document.getElementById("guideImportFile");
  document.getElementById("btnGuideImport").addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", () => {
    const f = fileInput.files && fileInput.files[0];
    if (!f) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const obj = JSON.parse(String(reader.result || "{}"));
        if (obj && typeof obj.checkedMap === "object") {
          checkedMap = obj.checkedMap;
          if (typeof obj.curStep === "number") curStep = Math.max(0, Math.min(GUIDE_STEPS.length - 1, obj.curStep));
          saveProgress();
          renderUI();
        }
      } catch (e) { alert("匯入失敗：JSON 格式不正確。"); }
      fileInput.value = "";
    };
    reader.readAsText(f, "utf-8");
  });

  document.getElementById("btnGuideReset").addEventListener("click", () => {
    checkedMap = {}; curStep = 0; saveProgress(); renderUI();
  });

  window.pearlGuideEnsureReady = function() {
    if (!gReady) initGuide3D();
    else { gResize(); applyStepTo3D(curStep); }
  };

  window.pearlGuideGoStep = function(idx) {
    if (typeof idx === "number" && Number.isFinite(idx)) {
      curStep = Math.max(0, Math.min(GUIDE_STEPS.length - 1, Math.round(idx)));
      if (!gReady) initGuide3D();
      renderUI();
    }
  };

  window.__PEARL_GUIDE_DEBUG__ = {
    get step() { return curStep; },
    get totalSteps() { return GUIDE_STEPS.length; },
    get ready3d() { return gReady; },
    get texturesLoaded() { return gTexturesLoaded; },
    get compsBuilt() { return gCompsBuilt; },
    get wiresBuilt() { return gWiresBuilt; },
    get siteBuilt() { return gSiteBuilt; },
    get siteSceneVisible() { return !!(gSiteGroup && gSiteGroup.visible); },
    get sensorsBuilt() { return gSensorsBuilt; },
    get sensorsSceneVisible() { return !!(gSensorsGroup && gSensorsGroup.visible); },
    get siteDetails() { return Object.assign({}, gSiteDetails); },
    focusSiteCam(theta, phi, radius, tx, ty, tz) {
      gOrbit.theta = theta; gOrbit.phi = phi; gOrbit.radius = radius;
      gOrbit.target.set(tx, ty, tz);
      gUpdateCam();
      if (gRenderer && gScene && gCam) gRenderer.render(gScene, gCam);
    },
    get visibleComps() { return Object.values(gCompMeshes).filter(x => x.group.visible).length; },
    get visibleWires() { return Object.values(gWireMeshes).filter(x => x.mesh.visible).length; },
    get newWiresCount() { return gCurrentNewWiresCount; },
    get standoffsVisible() { return !!(gStandoffGroup && gStandoffGroup.visible); },
    get miniBoxVisible() { return !!(gSensorMiniBoxGroup && gSensorMiniBoxGroup.visible); },
    mouseControls: { select: "left", rotate: "right", pan: "middle", zoom: "wheel" },
    touchControls: { tap: "select", oneFinger: "rotate", twoFinger: "pinch-zoom+pan" },
    goStep: window.pearlGuideGoStep,
    ensureComps: ensureGuideComps,
  };

  renderUI();
})();
"""
