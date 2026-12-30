<div align="center">

# 🦪 Pearl Tank IoT System｜淡水珍珠養殖缸 IoT 系統

**香港浸信會呂明才中學（Baptist Lui Ming Choi Secondary School）· 淡水珍珠養殖缸水質監測、水泵安全控制與學生報到系統**

*SSOT-Driven Hardware Engineering · Offline-First 2D/3D/Wokwi Interactive Guide · Deterministic Electrical Safety Verification*

<br>

[![開啟線上互動工程手冊](https://img.shields.io/badge/🚀_開啟線上互動工程手冊_｜_Open_Live_Interactive_Guide-0f766e?style=for-the-badge&logo=githubpages&logoColor=white)](https://leowongteacher.github.io/pearltank-iot-system/)

<br>

[![SSOT](https://img.shields.io/badge/SSOT-38%20Components%20%7C%2073%20Wires-0f172a?style=flat-square)](hardware/wiring.yaml)
[![Full Audit](https://img.shields.io/badge/Full%20Audit-7%2F7%20PASS-16a34a?style=flat-square)](docs/SAFETY_AUDIT_REPORT.md)
[![Real-Chrome E2E](https://img.shields.io/badge/Real--Chrome%20E2E-7%2F7%20PASS-0284c7?style=flat-square)](scripts/test_browser_e2e.py)
[![Offline-First](https://img.shields.io/badge/Docs-100%25%20Offline%20%7C%20Zero%20CDN-6d28d9?style=flat-square)](docs/index.html)
[![Budget](https://img.shields.io/badge/Budget-HK%244%2C241.89%20%2F%20HK%245%2C000-d97706?style=flat-square)](hardware/bom_public_snapshot.json)

<br>

**[繁體中文](#-繁體中文導覽)** &nbsp;·&nbsp; **[English](#-english-overview)** &nbsp;·&nbsp; **[安全覆核報告](docs/SAFETY_AUDIT_REPORT.md)** &nbsp;·&nbsp; **[腳位核對報告](docs/DATASHEET_PINOUT_AUDIT.md)**

</div>

---

## 🇭🇰 繁體中文導覽

本專案以 **[`hardware/wiring.yaml`](hardware/wiring.yaml) 作為唯一真相來源（SSOT）**，結合確定性電氣規則驗證、12 項負向故障注入自測、原生 `ngspice` DC 算壓驗算，以及一鍵自動生成之 **100% 離線 6 分頁互動工程手冊**（零外部 CDN，直接支援 GitHub Pages 與本機雙擊開啟）。

### ✨ 線上互動工程手冊（6 大分頁）

> 👉 **立即體驗**：**[https://leowongteacher.github.io/pearltank-iot-system/](https://leowongteacher.github.io/pearltank-iot-system/)**（本地亦可直接開啟 [`docs/index.html`](docs/index.html)）

| 分頁 | 名稱 | 核心功能亮點 |
| :---: | :--- | :--- |
| **Tab 0** | 🛒 **採購清單 (BOM)** | 全港幣（`HK$`）公開去敏採購快照（64 項有效物料，總預算 `HK$4,241.89` 含集運預留）；附預算儀表板、可折疊合規備註、防連結失效「一鍵複製搜尋詞」及本機收貨勾選匯出／匯入。 |
| **Tab 1** | 📐 **2D 工程原理圖** *(預設)* | 38 元件 / 73 連線 CAD 級純 90° 正交原理圖；支援圖層篩選、游標中心縮放、點擊高亮迴路與 W 表裝箱勾選。 |
| **Tab 2** | 📦 **3D 實體裝箱圖 (Three.js)** | `300×300×170 mm` 盒 B 混合模式裝箱視圖；33 張實物去背 WebP 貼圖、像素級端子對位、`CMK420` 20 孔分排走線與 3 種防呆故障動畫。 |
| **Tab 3** | 🛡️ **電阻、保護與安全指南** | 電氣隔離域、`10kΩ + 10kΩ` 分壓保護、`1N5408` 續流二極管極性與 6 步萬用表零炸板上電 SOP。 |
| **Tab 4** | ⚡ **離線 Wokwi 模擬器** | 內嵌互動畫布與即時終端機；驗證 ESP32-S3 開機預設、`GPIO35–37` 禁區、`NO1 / NC2` 水泵斷電 Fail-Safe 與急停連動。 |
| **Tab 5** | 🔧 **13 步互動施工導覽** | 共用 3D 引擎漸進式裝箱教學（DIN 導軌拆細裝配、探頭乾區佈置、U 型滴水彎與魚缸實景 3D）。 |

### 🛡️ 核心硬體安全設計（零妥協紅線）

- **5 個獨立電氣隔離域**：24V 獨立燈光、12V 主電源／ORP、`DDR-15G-5` 隔離 5V＋板載 3.3V 邏輯、12V 補水泵、24V 主循環泵。
- **防 5V 倒灌保護**：所有邏輯周邊（`ADS1115`、`DS3231`、`DS18B20`、`A02YYUW`、`TTL TO RS485 (C)`）一律由 ESP32-S3 板載 `3V3` 共地供電；`pH-4502C` 類比輸出必經 `10kΩ + 10kΩ`（2:1）分壓至 `≤ 2.50V` 再進 `ADS1115 AIN0`。
- **水泵生物安全 Fail-Safe**：自動補水泵接 **`NO1` 常開**（斷電停泵防淹水，串接 `LA38` 急停）；主循環泵接 **`NC2` 常閉**（斷電續轉防缺氧，嚴禁串接急停）；兩泵均反向並聯 `1N5408` 續流二極管。
- **香港法例合規**：220V 火牛全數採用香港正規代理 Class II（BS 1363），並配合 30 mA RCD 插座；所有資料留駐校內受控設備。

### 📊 目前專案進度（2026-12-30）

- **Phase 0–4（SSOT 驗證、SPICE 算壓、互動工程手冊）**：✅ `DONE`（`run_full_audit.py` **7/7 PASS**、`test_browser_e2e.py` **7/7 PASS**）
- **Phase 5（採購收尾與公開發布）**：🔄 `IN_PROGRESS` — 淘寶 **57 / 57** 項已付款待發貨；香港 e絡盟 **4 / 5** 項已下單（僅餘 `A6` 螢幕 PD 火牛併單、`B35` 校準液及 1 粒 `CR2032`）；GitHub Pages 公開互動手冊已上線。
- **Phase 6（正式控制韌體與盒 A）**：⏳ `PENDING` — 依規劃留待硬體到貨後啟動正式控制狀態機與 Raspberry Pi 5 Kiosk 開發。

### 📁 專案架構與治理文件

| 路徑 | 說明 |
| :--- | :--- |
| [`hardware/wiring.yaml`](hardware/wiring.yaml) | ★ **工程單一真相來源（SSOT）** — 38 元件、73 連線、引腳耐壓、接地域與鎖定腳位 |
| [`hardware/bom_public_snapshot.json`](hardware/bom_public_snapshot.json) | 公開去敏全港幣 BOM 快照（無訂單編號，支援無 Excel 環境直接重建網頁） |
| [`docs/`](docs/) | GitHub Pages 靜態網站根目錄（`index.html`、`interactive-wiring-guide.html`、離線貼圖與稽核報告） |
| [`scripts/`](scripts/) | 確定性規則驗證、SPICE 驗算、2D/3D/BOM/Wokwi/導覽渲染與真實 Chrome E2E 腳本 |
| [`firmware/`](firmware/) & [`wokwi/`](wokwi/) | 自動生成之 `board_pins.h`、ESP32-S3 開機自檢韌體與 Wokwi 模擬配置 |
| [`AGENTS.md`](AGENTS.md) / [`PROJECT_SPEC.md`](PROJECT_SPEC.md) | AI 協作安全紅線、鎖定腳位表、硬體契約與交付閘門 |
| [`DESIGN.md`](DESIGN.md) / [`PROGRESS.md`](PROGRESS.md) | 電氣隔離架構、SPICE 模型與跨回合進度交接紀錄 |
| [`proposal/08-decisions.md`](proposal/08-decisions.md) | 已鎖定法例、校方安全與硬體決策紀錄 |

> **隱私保護**：為保護校方文件與個人採購紀錄，`.gitignore` 已自動排除 `proposal/*.docx`、`*.xlsx`、`archive/`、`backups/` 及 `firmware/**/build/`。

### 🧪 本地驗證與一鍵重建指令

```powershell
# 1. 一鍵執行 7 項確定性覆核（規則驗證 / 12 項負向自測 / ngspice / 生成 / 2D / 3D / Wokwi）
python scripts/run_full_audit.py

# 2. 真實 Chrome 隔離式端對端驗證（7/7：BOM / 2D / 3D / 安全 / Wokwi / 13 步導覽 / 0 Console 錯誤）
python scripts/test_browser_e2e.py

# 3. 編譯 ESP32-S3 開機自檢韌體
python scripts/build_wokwi_firmware.py
```

<details>
<summary><strong>🛠️ 選用本機工具安裝（Windows：ngspice &amp; wokwi-cli）</strong></summary>

- **ngspice（Scoop，推薦）**：`scoop bucket add extras; scoop install ngspice`（未安裝時 `run_spice_check.py` 會自動以純 Python 解析式 MNA 求解器完成等效 DC 驗算）。
- **wokwi-cli**：`iwr https://wokwi.com/ci/install.ps1 -useb | iex`（需自行設定 `WOKWI_CLI_TOKEN` 環境變數）。

</details>

---

## 🌐 English Overview

**Pearl Tank IoT System** is a school-based freshwater pearl aquaculture monitoring, fail-safe pump control, and student check-in platform designed for **Baptist Lui Ming Choi Secondary School (Hong Kong)**.

To eliminate wiring errors and AI hallucination across schematics, firmware, and documentation, the entire hardware stack is driven by a **Single Source of Truth ([`hardware/wiring.yaml`](hardware/wiring.yaml))** and verified by deterministic scripts before generating any downstream artifact.

### 🚀 Live Interactive Engineering Guide

Open the 100% offline-capable, zero-CDN web handbook directly on GitHub Pages:

👉 **[https://leowongteacher.github.io/pearltank-iot-system/](https://leowongteacher.github.io/pearltank-iot-system/)**

- **Tab 0 — Purchasing BOM (`HK$`)**: Publicly sanitized 64-item HKD bill of materials (`HK$4,241.89` incl. shipping reserve) with KPI budget dashboard, collapsible compliance notes, link-rot-proof copyable search keywords, and local receipt tracking.
- **Tab 1 — 2D CAD Schematic**: Orthogonal 38-component / 73-wire engineering diagram with layer filtering, cursor-anchored zoom/pan, and wire-by-wire assembly checklist.
- **Tab 2 — 3D Enclosure Wiring (Three.js)**: True-scale `300×300×170 mm` IP65 enclosure with 33 real-photo RGBA WebP textures, pin-accurate 90° orthogonal routing, `CMK420` dual-row busbar fanout, and 3 interactive fault-simulation modes.
- **Tab 3 — Protection & Power-On SOP**: Resistor/divider matrix, flyback diode polarity checks, and a 6-step multimeter power-on procedure.
- **Tab 4 — Offline Wokwi Simulator**: Built-in ESP32-S3 simulator validating boot defaults, `GPIO35–37` PSRAM lockouts, `NO1/NC2` fail-safe relays, and E-stop cutoffs.
- **Tab 5 — 13-Step Assembly Walkthrough**: Progressive 3D guided build from DIN rail mounting to tank-side drip loops and probe zoning.

### 🔐 Key Electrical & Safety Guarantees

- **5 Galvanically Isolated Domains**: 24V lighting, 12V main/ORP, isolated `DDR-15G-5` 5V + onboard 3.3V logic, 12V top-up pump, and 24V circulation pump.
- **Zero 5V Backfeed**: All logic peripherals run on ESP32-S3 onboard `3.3V`; `pH-4502C` analog output passes through a `10kΩ + 10kΩ` (2:1) divider (`2.4988 V` verified in `ngspice` vs `3.3 V` ADC limit).
- **Biological Fail-Safe Pumps**: Top-up pump wired to **`NO1`** (power loss → stops pumping, prevents flooding; wired through `LA38` E-stop); main circulation pump wired to **`NC2`** (power loss → stays running, prevents hypoxia; never routed through E-stop). Both pumps have reverse-parallel `1N5408` flyback diodes.

### ✅ Deterministic Verification Pipeline

```powershell
python scripts/run_full_audit.py     # 7/7 gates: electrical rules, 12/12 fault-injection self-tests, ngspice DC, SSOT codegen, 2D/3D/Wokwi tests
python scripts/test_browser_e2e.py   # 7/7 gates: isolated real-Chrome CDP E2E across all 6 tabs (0 console/WebGL/asset errors)
```
