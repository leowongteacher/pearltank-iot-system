#!/usr/bin/env python3
"""
Reusable offline Spotlight Product Tour (dimmed backdrop + glowing target cutout
+ anchored step popover) for all 6 tabs of docs/interactive-wiring-guide.html.

Zero external dependencies, responsive on desktop / tablet / mobile (touch target >= 40px),
persists seen state per tab in localStorage.
"""

from __future__ import annotations

TOUR_CSS = """
  /* ---- Per-Tab Spotlight Product Tour ---- */
  .nav-tour-btn {
    position: relative;
    flex: 0 0 auto;
    padding: 6px 12px;
    border-radius: 999px;
    border: 1.5px solid #0284c7;
    background: #e0f2fe;
    color: #0369a1;
    font-size: 11.8px;
    font-weight: 800;
    white-space: nowrap;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }
  .nav-tour-btn:hover {
    background: #0284c7;
    color: #ffffff;
  }
  .nav-tour-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #f59e0b;
    box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.28);
    display: inline-block;
  }
  .nav-tour-btn.seen .nav-tour-dot { display: none; }

  .tour-layer {
    position: fixed;
    inset: 0;
    z-index: 9990;
    display: none;
    pointer-events: auto;
  }
  .tour-layer.active { display: block; }
  .tour-backdrop-click {
    position: fixed;
    inset: 0;
    background: rgba(15, 23, 42, 0.01);
  }
  .tour-spotlight {
    position: fixed;
    border-radius: 10px;
    border: 2.5px solid #2dd4bf;
    box-shadow:
      0 0 0 4px rgba(45, 212, 191, 0.35),
      0 0 22px rgba(45, 212, 191, 0.55),
      0 0 0 9999px rgba(15, 23, 42, 0.68);
    pointer-events: none;
    transition: top 0.22s ease, left 0.22s ease, width 0.22s ease, height 0.22s ease;
    animation: tourPulse 1.6s ease-in-out infinite;
    z-index: 9991;
  }
  @keyframes tourPulse {
    0%, 100% { border-color: #2dd4bf; box-shadow: 0 0 0 4px rgba(45, 212, 191, 0.35), 0 0 22px rgba(45, 212, 191, 0.55), 0 0 0 9999px rgba(15, 23, 42, 0.68); }
    50%      { border-color: #facc15; box-shadow: 0 0 0 6px rgba(250, 204, 21, 0.35), 0 0 26px rgba(250, 204, 21, 0.55), 0 0 0 9999px rgba(15, 23, 42, 0.68); }
  }
  .tour-popover {
    position: fixed;
    z-index: 9992;
    width: min(340px, calc(100vw - 24px));
    background: #ffffff;
    color: #0f172a;
    border: 1.5px solid #0f766e;
    border-radius: 14px;
    padding: 14px 15px 12px;
    box-shadow: 0 18px 42px rgba(15, 23, 42, 0.36);
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .tour-pop-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .tour-step-badge {
    font-size: 11px;
    font-weight: 800;
    color: #0f766e;
    background: #ccfbf1;
    border-radius: 999px;
    padding: 2px 9px;
    font-family: var(--font-mono);
  }
  .tour-skip-btn {
    border: none;
    background: transparent;
    color: #64748b;
    font-size: 12px;
    font-weight: 700;
    padding: 4px 8px;
    min-height: 32px;
    cursor: pointer;
  }
  .tour-skip-btn:hover { background: #f1f5f9; color: #0f172a; }
  .tour-title {
    margin: 0;
    font-size: 15px;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.35;
  }
  .tour-desc {
    margin: 0;
    font-size: 12.8px;
    color: #334155;
    line-height: 1.55;
  }
  .tour-actions {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 8px;
    margin-top: 4px;
  }
  .tour-btn {
    min-height: 40px;
    padding: 7px 14px;
    border-radius: 9px;
    font-size: 12.8px;
    font-weight: 700;
    border: 1px solid #cbd5e1;
    background: #f8fafc;
    color: #0f172a;
    cursor: pointer;
  }
  .tour-btn.primary {
    background: #0f766e;
    border-color: #0f766e;
    color: #ffffff;
  }
  .tour-btn.primary:hover { background: #0d625b; border-color: #0d625b; color: #ffffff; }
  .tour-btn:disabled { opacity: 0.4; cursor: not-allowed; }
  @media (max-width: 640px) {
    .nav-tour-btn { padding: 6px 10px; font-size: 11.2px; }
    .tour-popover {
      left: 12px !important;
      right: 12px !important;
      width: auto;
      padding: 14px 15px;
    }
    .tour-btn { min-height: 44px; flex: 1 1 0; justify-content: center; }
  }
"""

TOUR_HTML = r"""
<div class="tour-layer" id="tourLayer" role="dialog" aria-modal="true" aria-labelledby="tourTitle">
  <div class="tour-backdrop-click" id="tourBackdrop"></div>
  <div class="tour-spotlight" id="tourSpotlight"></div>
  <div class="tour-popover" id="tourPopover">
    <div class="tour-pop-head">
      <span class="tour-step-badge" id="tourStepBadge">1 / 3</span>
      <button type="button" class="tour-skip-btn" id="tourSkipBtn">略過導覽 ✕</button>
    </div>
    <h3 class="tour-title" id="tourTitle">導覽標題</h3>
    <p class="tour-desc" id="tourDesc">導覽說明</p>
    <div class="tour-actions">
      <button type="button" class="tour-btn" id="tourPrevBtn">← 上一步</button>
      <button type="button" class="tour-btn primary" id="tourNextBtn">下一步 →</button>
    </div>
  </div>
</div>
"""

TOUR_JS = r"""
(function initSpotlightTour() {
  const TOUR_KEY = "pearl_tank_tour_seen_v1";
  const layer = document.getElementById("tourLayer");
  const spotlight = document.getElementById("tourSpotlight");
  const popover = document.getElementById("tourPopover");
  const stepBadge = document.getElementById("tourStepBadge");
  const titleEl = document.getElementById("tourTitle");
  const descEl = document.getElementById("tourDesc");
  const prevBtn = document.getElementById("tourPrevBtn");
  const nextBtn = document.getElementById("tourNextBtn");
  const skipBtn = document.getElementById("tourSkipBtn");
  const backdrop = document.getElementById("tourBackdrop");
  const navTourBtn = document.getElementById("btnStartPageTour");
  const obTourBtn = document.getElementById("btnObTour");

  if (!layer || !spotlight || !popover) return;

  let seenMap = {};
  try { seenMap = JSON.parse(localStorage.getItem(TOUR_KEY) || "{}") || {}; } catch (_) {}
  function saveSeen() {
    try { localStorage.setItem(TOUR_KEY, JSON.stringify(seenMap)); } catch (_) {}
  }

  const TOURS = {
    bom: {
      label: "1. 採購清單",
      steps: [
        { sel: "#bomKpiGrid", title: "預算與採購進度總覽", desc: "一眼睇清全計劃 HK$ 總預算、盒 A / 盒 B 分項、已下單數同到貨百分比。" },
        { sel: ".bom-toolbar", title: "搜尋與分類篩選", desc: "輸入關鍵字（例如 B14、ESP32、GST25B12），或點選盒別／渠道／狀態膠囊快速篩選。" },
        { sel: "#bomBtnExport", title: "收貨勾選與備份", desc: "勾選已收貨零件會自動存於瀏覽器，並可匯出 / 匯入 JSON 進度檔避免換機遺失。" },
      ],
    },
    "2d": {
      label: "2. 2D 原理圖",
      steps: [
        { sel: ".primary-nav", title: "主分頁導覽列（1 → 6）", desc: "全部 6 個功能分頁都在最頂，照著數字順序操作最快上手。" },
        { sel: "#layerFilters", title: "按迴路篩選電線", desc: "點選 24V 燈光、12V 電源、邏輯或水泵，只顯示你想查的那一組線。" },
        { sel: "#svgStage", title: "互動縮放與點選零件", desc: "手機單指拖曳平移、雙指捏合縮放；點任何零件或電線即可查看耐壓與簡單說明。" },
        { sel: "#sideChecklistPanel", title: "W 表裝箱勾選清單", desc: "逐條駁好線就勾選記錄進度，底部支援搜尋及匯出／匯入備份。" },
      ],
    },
    "3d": {
      label: "3. 3D 裝箱圖",
      steps: [
        { sel: ".hud-3d", title: "3D 視角與層級控制", desc: "可一鍵切換總覽、隱藏線束、或顯示真實位置；平板／手機用單指拖曳旋轉、雙指捏合縮放。" },
        { sel: "#stage3d", title: "實物擺位與端子對位", desc: "點一下零件或端子會彈出說明卡與精準線色，方便對照控制箱實物接線。" },
        { sel: ".hud-3d-lab", title: "安全故障模擬實驗", desc: "試按斷保險絲、反接二極管或斷電測試，直觀睇到保護機制點樣動作。" },
      ],
    },
    safety: {
      label: "4. 安全核對",
      steps: [
        { sel: "#safetyStatusBar", title: "到貨核對進度與備份", desc: "頂部列出 30 mA RCD 與副校批准狀態；勾選進度自動保存，亦可匯出 / 匯入 JSON 紀錄或重設。" },
        { sel: "#safetyUnboxList", title: "打剔＋按需展開方法與原因", desc: "7 項開箱核對直接打剔；唔明點做先撳「？方法與原因」展開簡短解說，平時收起夠清爽。" },
        { sel: "#safetyPowerList", title: "未插 ESP32 空載試電與萬用表入門", desc: "步驟 1–5 切記先不插主板，填低實測數值再打剔；上方收起咗萬用表 2 檔位 30 秒入門。" },
      ],
    },
    guide: {
      label: "5. 施工導覽",
      steps: [
        { sel: "#guideStage, .guide-stage-3d", title: "3D 同步裝箱預覽", desc: "每一步都會自動標示要裝嘅元件同接線；手機單指旋轉、雙指捏合縮放。" },
        { sel: ".guide-steps, #guideStepList, #sideGuidePanel", title: "逐步裝箱與驗收清單", desc: "跟住順序逐件完成並勾選，避免漏裝隔離柱、冷壓端子或滴水彎。" },
        { sel: ".primary-nav", title: "最後去 Tab 6 模擬測試", desc: "完成閱讀後可切換至「6 模擬測試」驗證開關同斷電保護邏輯。" },
      ],
    },
    wokwi: {
      label: "6. 模擬測試",
      steps: [
        { sel: ".wk-sim-btns", title: "模擬控制與開關", desc: "按「⟳」重跑開機自檢，或點「K1 補水」「K2 停循環」「模擬斷電」測試保護。" },
        { sel: ".wk-tune-bar", title: "感測器滑桿與保險絲", desc: "拖曳 pH、TDS、水位滑桿，並點選 24V/12V Fuse 與 LA38 急停觀察斷路反應。" },
        { sel: ".wk-term", title: "即時終端機輸出", desc: "每次操作都會即時顯示電壓、分壓與 NO1/NC2 狀態（確認無 NaN 或誤動作）。" },
        { sel: "#wkCheckList", title: "8 步互動測試清單", desc: "跟住逐項做，按「找按鈕」會閃爍提示目標，按「▶ 示範」自動幫你演一次。" },
      ],
    },
  };

  let curTab = "2d";
  let curSteps = [];
  let curIdx = 0;
  let activeEl = null;

  function findTarget(selCsv) {
    const sels = String(selCsv || "").split(",").map(s => s.trim()).filter(Boolean);
    for (const s of sels) {
      const el = document.querySelector(s);
      if (el) {
        const r = el.getBoundingClientRect();
        if (r.width > 0 && r.height > 0) return el;
      }
    }
    return null;
  }

  function updateTourDot() {
    if (!navTourBtn) return;
    const isSeen = Boolean(seenMap[activeViewTab || "2d"]);
    navTourBtn.classList.toggle("seen", isSeen);
  }

  function positionSpotlight() {
    if (!layer.classList.contains("active")) return;
    const target = activeEl;
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    if (!target) {
      spotlight.style.left = (vw / 2) + "px";
      spotlight.style.top = (vh / 2) + "px";
      spotlight.style.width = "0px";
      spotlight.style.height = "0px";
      popover.style.left = Math.max(12, (vw - popover.offsetWidth) / 2) + "px";
      popover.style.top = Math.max(12, (vh - popover.offsetHeight) / 2) + "px";
      return;
    }

    const r = target.getBoundingClientRect();
    const pad = 4;
    const left = Math.max(2, r.left - pad);
    const top = Math.max(2, r.top - pad);
    const right = Math.min(vw - 2, r.right + pad);
    const bottom = Math.min(vh - 2, r.bottom + pad);
    const width = Math.max(12, right - left);
    const height = Math.max(12, bottom - top);

    spotlight.style.left = left + "px";
    spotlight.style.top = top + "px";
    spotlight.style.width = width + "px";
    spotlight.style.height = height + "px";

    const popW = popover.offsetWidth || Math.min(340, vw - 24);
    const popH = popover.offsetHeight || 170;
    const spaceBelow = vh - (top + height);
    const spaceAbove = top;

    let popTop;
    if (vw <= 640) {
      // On mobile, dock popover safely at bottom or top away from target center
      popTop = (top + height / 2 > vh * 0.5)
        ? 14
        : Math.max(14, vh - popH - 18);
      popover.style.left = "12px";
      popover.style.top = popTop + "px";
      return;
    }

    if (spaceBelow >= popH + 18) {
      popTop = top + height + 14;
    } else if (spaceAbove >= popH + 18) {
      popTop = top - popH - 14;
    } else {
      popTop = Math.max(12, Math.min(vh - popH - 12, (vh - popH) / 2));
    }
    const popLeft = Math.max(12, Math.min(vw - popW - 12, left + width / 2 - popW / 2));
    popover.style.left = popLeft + "px";
    popover.style.top = popTop + "px";
  }

  function renderStep() {
    if (!curSteps.length) { closeTour(); return; }
    const s = curSteps[curIdx];
    const tMeta = TOURS[curTab];
    stepBadge.textContent = `${tMeta.label} · ${curIdx + 1} / ${curSteps.length}`;
    titleEl.textContent = s.title;
    descEl.textContent = s.desc;
    prevBtn.disabled = curIdx === 0;
    nextBtn.textContent = curIdx === curSteps.length - 1 ? "完成 ✓" : "下一步 →";

    activeEl = findTarget(s.sel);
    if (activeEl) {
      const pos = getComputedStyle(activeEl).position;
      if (pos !== "sticky" && pos !== "fixed") {
        try {
          activeEl.scrollIntoView({ behavior: "auto", block: "center", inline: "nearest" });
        } catch (_) {}
      }
    }
    positionSpotlight();
    requestAnimationFrame(positionSpotlight);
    setTimeout(positionSpotlight, 120);
  }

  function startTour(tabId) {
    const tab = tabId || activeViewTab || "2d";
    const def = TOURS[tab];
    if (!def) return;
    curTab = tab;
    curSteps = def.steps.filter(s => Boolean(findTarget(s.sel)) || true);
    curIdx = 0;
    layer.classList.add("active");
    renderStep();
  }

  function closeTour() {
    layer.classList.remove("active");
    seenMap[curTab] = true;
    saveSeen();
    updateTourDot();
  }

  prevBtn.addEventListener("click", () => {
    if (curIdx > 0) { curIdx -= 1; renderStep(); }
  });
  nextBtn.addEventListener("click", () => {
    if (curIdx < curSteps.length - 1) { curIdx += 1; renderStep(); }
    else closeTour();
  });
  skipBtn.addEventListener("click", closeTour);
  backdrop.addEventListener("click", closeTour);

  if (navTourBtn) navTourBtn.addEventListener("click", () => startTour(activeViewTab || "2d"));
  if (obTourBtn) obTourBtn.addEventListener("click", () => startTour(activeViewTab || "2d"));

  window.addEventListener("resize", positionSpotlight);
  window.addEventListener("scroll", positionSpotlight, true);
  document.addEventListener("keydown", e => {
    if (!layer.classList.contains("active")) return;
    if (e.key === "Escape") closeTour();
    else if (e.key === "ArrowRight") nextBtn.click();
    else if (e.key === "ArrowLeft") prevBtn.click();
  });

  window.pearlStartPageTour = startTour;
  window.pearlUpdateTourDot = updateTourDot;
  updateTourDot();
})();
"""
