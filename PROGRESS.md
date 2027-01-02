# PROGRESS.md — 實作追蹤表與 Session Handoff Ledger

> **給 AI Agent 的指引：**
> 1. 請先閱讀 [`AGENTS.md`](./AGENTS.md) 與 [`.agents/rules/project-safety.md`](./.agents/rules/project-safety.md)。
> 2. 在所有強制驗證指令零錯誤通過前，**不可**將階段標記為 `DONE`。
> 3. 結束重要工作回合前，請於檔案底部附加一筆精簡 Session Handoff Log（2026-12-25 至 2026-12-26 17:26 完整歷史紀錄已封存於 `archive/PROGRESS_history_20261225.md`）。

---

## Master Phase Status Table

| Phase | 標題 | 狀態 | 主要檔案 | 驗證指令 |
| :--- | :--- | :--- | :--- | :--- |
| **0** | 專案目錄歸檔、決策鎖定與治理文件整併 | `DONE` | `AGENTS.md`, `PROJECT_SPEC.md`, `DESIGN.md`, `PROGRESS.md`, `README.md`, `.agents/rules/project-safety.md` | 相對路徑連結稽核 |
| **1–2** | SSOT `hardware/wiring.yaml`（38 元件 / 73 連線）與規則驗證器 | `DONE` | `hardware/wiring.yaml`, `scripts/verify_wiring.py` | `verify_wiring.py` + `--self-test` (12/12) |
| **3** | 原生 `ngspice` DC 物理電路驗算 | `DONE` | `scripts/run_spice_check.py`, `hardware/sim/pearl_tank_dc_check.cir` | `run_spice_check.py` (5/5) |
| **4** | 6 分頁離線互動工程手冊（含公開去敏 BOM / 2D / 3D / 安全 / Wokwi / 13 步導覽） | `DONE` | `docs/index.html`, `docs/interactive-wiring-guide.html`, `hardware/bom_public_snapshot.json`, `firmware/*`, `wokwi/*` | `run_full_audit.py` (7/7) + `test_browser_e2e.py` (7/7) + `wokwi-cli` (6/6) |
| **5** | **採購收尾（淘寶 57/57 已付、e絡盟 4/5 已單）與 GitHub Pages 公開整理** | `IN_PROGRESS` | `hardware/bom_public_snapshot.json`, `docs/interactive-wiring-guide.html`, `docs/DATASHEET_PINOUT_AUDIT.md` | `run_full_audit.py` + `test_browser_e2e.py` + `deploy-check.mjs` |
| **6** | **正式控制韌體邏輯調整**（等淘寶到貨後啟動）與盒 A 開發 | `PENDING` | `firmware/*`, `server/backend/*`, `server/kiosk/*` | 實機上電驗收＋72h 測試 |

---

## Current Checkpoint（2026-12-30）

- **工程單一真相來源**：`hardware/wiring.yaml`（**38 元件 / 73 連線**，SHA-256 `b2d1cd7e9a99`）＋ `hardware/bom_public_snapshot.json`（公開去敏全港幣 BOM，64 項有效物料）。
- **公開 GitHub 與 Pages 就緒**：
  - 入口頁：[`docs/index.html`](./docs/index.html) → [`docs/interactive-wiring-guide.html`](./docs/interactive-wiring-guide.html)（6 分頁、33 張實物去背 WebP 貼圖、零外部 CDN、零訂單編號）。
  - `.gitignore` 已排除校方 `.docx`、內部 `.xlsx`、`archive/`、`backups/` 及 `firmware/**/build/`；3 份舊採購草稿已移至 `archive/procurement_20261226/`。
- **採購狀態（全港幣 `HK$4,241.89` 含集運預留，距 `HK$5,000` 門檻餘 `HK$758.11`）**：
  - 淘寶：**57 / 57** 項已付款待發貨；香港 e絡盟：**4 / 5** 項已下單（`A4`/`A5`/`B11`/`B12`）。
  - 待辦小項：跟進 **`A6`**（14 吋螢幕黑色 27W PD 火牛 `SC1154` 併單）、本地採購 **`B35`**（ORP 468mV / 3M KCl 校準液）與 1 粒 `CR2032` 電池。
  - **校方場地安全核實**：5 樓走廊插座已確認具 **`30 mA RCD`**，**副校長已批准**使用。
- **正式控制韌體邏輯**：**延後至硬體到貨後啟動**（Phase 6）；現階段 `firmware/selftest/selftest.ino` 僅作開機與 GPIO 煙霧測試。

---

## Session Handoff Log（近期）

### [2026-12-26 17:45] Checkpoint 文件整併與淘寶採購規範更新 — Antigravity — DONE
- **已完成**：
  - 將 `AGENT.md` 硬體紅線與規範整併至 [`AGENTS.md`](./AGENTS.md)，移除冗餘 `AGENT.md`。
  - 將 `PROCESS.md` 工作流程整併至 [`PROJECT_SPEC.md`](./PROJECT_SPEC.md)（同步修正 38 元件 / 73 連線 / 28 貼圖 / 最新驗證門檻），並寫入「先完成淘寶下單核對、正式控制韌體邏輯留待淘寶到貨後再調整」與「`B13` 港版 BS 1363 → C7 八字頭電源線對應 `GST25B12-P1J` / `GST36B24-P1J`」規範，移除冗餘 `PROCESS.md`。
  - 封存舊 `PROGRESS.md`（98.7 KB）至 `archive/PROGRESS_history_20261225.md`，主檔瘦身為精簡 Checkpoint。
  - 將已結案之 `audit/` 資料夾封存至 `archive/audit_20261225/`。
  - 更新 [`.agents/rules/project-safety.md`](./.agents/rules/project-safety.md) 與 [`README.md`](./README.md) 之交叉連結，確認無斷鏈。
- **下一步（Phase 5 — 淘寶下單前準備）**：
  1. 依 `archive/procurement_20261226/TAOBAO_ORDER_CHECKLIST.md`（已封存） 完成最終核對（`B13` BS 1363 → C7 八字尾插、`B12` 燈棒瓦數、`B2`/`B25`/`B29`/`B31`/`B32` SKU、R24 集運費與 `HK$5,000` 兩間報價門檻）。
  2. 核實 5 樓走廊插座具 `30 mA RCD` 並取得校長書面批核。

### [2026-12-26 21:58] 實價核對同步寫回正式 Excel BOM（Batch 1 確認 + Batch 2 已開） — Antigravity — DONE
- **已完成**：已成功寫回正式主檔 `proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護）（同步備份於 `Pearl_Tank_BOM_Updated_20261226_live.xlsx`）：
  - **Batch 1 實價更新**：`A1` 官方标配 **`¥460`**、`A10` / `A11` 各 **`¥24.9`**、`A9` **`¥14.9`（＋內地運費 `¥7`）**、`A7` 標記原店 `¥111.9` 太貴（維持預算 `¥40` 改買大牌卡）、**`A4` 改香港 e絡盟 `Pi 5 4GB`（~`HK$903.75`，較淘寶省 ~`HK$436`）**、`B25` 改 **`300×300×170 透明蓋+底板 ¥105`**。
  - **Batch 2 進度**：第 11–20 個分頁（`B10, B19, B23, B31, B32, B1, B14, B15, B16, B17`）已全部於 Chrome 開啟，並將解析之 `B31`（ID `21097604936`）與 `B32`（ID `41412400263`）寫入備註。
- **最新精算總額（匯率 1.09，已含 R24 集運費 HK$250）**：淘寶 45 項 `¥2,190.61 / HK$2,387.76` ＋ 香港 6 項 `¥1,464.28 / HK$1,596.07` ＋ 集運 `HK$250.00` ＝ **`HK$4,233.83`**（距 HK$5,000 門檻尚餘 **`HK$766.17`**）。
- **未完成**：待確認是否對 Batch 2（Tab 19–30）揀選 SKU 及開啟 Batch 3（第 21–30 項）；並待使用者決定是否清理暫存 `v2.xlsx` / `20261226_live.xlsx` / `TAOBAO_ORDER_CHECKLIST.md`。

### [2026-12-26 23:12] 第二輪實價與已購買狀態同步（A4/B1/B10/B14/B15/B16/B23/B25/B29/B31） — Antigravity — DONE
- **已完成（全部直接寫入 `proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - **`A4` Raspberry Pi 5 4GB**：`/browser` 實測 e絡盟香港 `RPI5-4GB-SINGLE`（`4255998`）現貨 17,767 件、`HK$903.75`（**免運費**），已更新正式網址與備註。
  - **`B25` 防水箱**：原瑞亦達「此地區暫不可購買」，已改為天貓迎欣旗艦店 `YX-AT-303017-F` **`300*300*170mm透明门+底板` ¥88**（內部 `280×280×160 mm`、底板一體、勿代開孔）。
  - **`B1` ESP32-S3**：芯世纪 `【向下焊】Type-C口+Type-c线` **`¥35.8`**（另大陸運費 `¥1.80`）。
  - **`B10` 5V 2 路繼電器**：极承君瑞 `2路（红板）+ 5V` **`¥6.4`**（撥至 H 高電平觸發）。
  - **`B14` DDR-15G-5**：明纬科瑞专卖店 **`¥102`**。
  - **`B15` 帶線 DC 轉接頭**：`10个 5.5×2.1 公母头线（0.5mm² 纯铜芯）` **`¥9.9`**。
  - **`B16` LA38 急停按鈕**：**`☑ 已購買`**（一佳 `YJ139-LA38-11ZS` 60mm「一常开一常闭触点」，`¥12.2 + 支架 ¥1.45`）。
  - **`B23` 24V 防水 LED 燈棒**：**`☑ 已購買`**（海翔led照明 **`24V双排强磁防水【35CM】` ×2，`¥27/支`**，底濾照明低瓦數，輕鬆配合 `GST36B24-P1J` 36W）。
  - **`B29` Waveshare TTL TO RS485 (C)**：更新官方英文站 SKU `27479` 實價 **`US$6.99`**（≈`HK$54.52 / ¥50.02 @1.09`，留意國際運費／淘寶官方店比價）。
  - **`B31` 航空插頭套裝**：原手機端分享頁無法開啟，已轉為電腦版直連 `https://item.taobao.com/item.htm?id=21097604936`。
- **最新精算總額（匯率 1.09，已含 HK 件與 R24 集運 `HK$250`）**：淘寶+微雪小計約 **`¥2,187.88 / HK$2,384.79`**，全案預估總額約 **`HK$4,230.85`**（距 `HK$5,000` 門檻尚餘 **`HK$769.15`**）。
- **待核實／下一步**：
  - `B17` 保險絲座（圖 2 為 `RT18-32X 2P` 銅件＋帶 2A 熔芯）：建議買 **`1P × 2`** 方便中間隔開 `24V 指示燈`（若買 `2P × 1` 需確認附齊 2 顆 2A 熔芯且兩路標籤分明）。
  - 淘寶到貨後再同步更新 `hardware/wiring.yaml` 箱體尺寸（`300×300×170`）與啟動正式控制韌體邏輯調整。

### [2026-12-26 23:43] 第 3 批實價寫入 BOM ＋ 12V 綠色指示燈 ＋ 官方 Waveshare RS485 實拍貼圖 — Antigravity — DONE
- **BOM 更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - 同步 `淘寶下單清單` 與 `盒B_物料清單` 共 10 項實價：`B18`（12V 綠色＋24V 紅色，¥7.02×2）、`B20`（¥2.50）、`B21`（¥3.40×2，另大陸運費 ¥4.50）、`B22`（¥6.60×2）、`B24`（¥7.00）、`B26`（改 `国标钢导轨厚1MM【25公分】` 免裁切，¥1.90）、`B27`（¥3.63）、`B28`（¥27.90，僅支架不含魔術貼）、`B3`（已焊接，¥8.90）、`B30`（`221-415-10只装`，¥78.91，另大陸運費 ¥7.18）。
  - **最新精算總額（匯率 1.09，已含 HK 直購 `HK$1,280.79` 與 R24 集運 `HK$250`）**：`¥2,377.93`（`HK$2,591.94`）＋ `HK$1,280.79` ＋ `HK$250.00` ＝ **`HK$4,122.73`**（距 `HK$5,000` 門檻尚餘 **`HK$877.27`**）。
- **HTML / 2D / 3D / Wokwi 視覺與貼圖更新**：
  - **`12V` 導軌指示燈改為綠色**：同步更新 `scripts/pack_part_textures.py`（`din_ind_12v`）、`scripts/render_3d_tab.py`、`scripts/render_schematic.py`、`scripts/render_guide_tab.py` 與 `scripts/generate_all.py`（Wokwi LED）。
  - **`TTL TO RS485 (C)` 改用官方實拍圖**：從 `waveshare.com` 下載 `ttl-to-rs485-c-5.jpg`（絲印面：左 `GND/RXD/TXD/VCC`、右 `PE/B-/A+`），保留舊圖於 `backups/raw_part_textures/rs485_mod_old_backup.jpg`，覆寫打包 `rs485_mod` 並校正 `PIN_UV_MAP` 與 `scripts/test_threejs_3d.py` Check 7 針序斷言。
- **驗證結果**：`pack_part_textures.py` 28/28、`run_full_audit.py` **7/7 ALL PASS**、`test_browser_e2e.py` **6/6 ALL PASS**（0 Console / JS / 貼圖錯誤）；已實看 `_e2e_zone2_esp32.png`、`_e2e_zone1_din.png`、`_e2e_tab2_3d_clean.png`、`_e2e_tab1_2d.png` 確認實拍貼圖與焊盤對位零誤差。
- **下一步**：核對並開啟第 4 批剩餘元件（`B33, B34, B36–B42, B5–B8` ＋ 搜尋項 `B13, B2, B9`），以及確認 `B18` 實價頁有無 12V 綠色庫存。

### [2026-12-27 00:09] 取消 B28 燈架並整理手機淘寶直連連結清單 — Antigravity — DONE
- **BOM 更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - **`B28` 亞克力魚缸燈支架**：已於 `淘寶下單清單`（標記 `✕`／`¥0`）及 `盒B_物料清單`（狀態改為 **`已取消`**，備註：改將燈條黏貼於現有鋁架）移除計價，再省 **`¥27.90`**（≈`HK$30.41`）。
  - `淘寶下單清單` 有效項目：**45 項**（預算公式小計由 `¥2,194.44` → **`¥2,166.54`**）；`盒B_物料清單` 淘寶小計 **`¥1,324.81`**（`HK$1,444.04`）。
  - 釐清 `B27`（M12 防水透氣閥，**1 個**）與 `B37`（M12/M16 IP68 防水接頭／格蘭頭，**10 個**）屬不同配件。
- **待手機淘寶下單核對連結（共 16 項，電腦網頁因自動開多頁觸發登入驗證，改用手機 App 逐項選購）**：
  - **直連（6 項）**：`B33` https://e.tb.cn/h.jwAgCNCxpyHQH30 ｜`B34` https://e.tb.cn/h.jHiHCfXvoxNu1ve ｜`B5` https://e.tb.cn/h.jHiMUMB7KJY2S5j ｜`B6` https://e.tb.cn/h.jub9c35IbNayQDU ｜`B7` https://e.tb.cn/h.jHR9u0skpsrmrhg ｜`B8` https://e.tb.cn/h.jtMstJFQt8v3Vqx
  - **搜尋關鍵字（10 項）**：`B13`（BS1363 英規三腳 轉 C7 八字尾插 認證 ×2）、`B2`（ESP32-S3 DevKitC-1 44P 螺絲端子擴展板）、`B9`（在線 ORP 感測器 RS485 Modbus 12V 工業級，預算 ¥400）、`B36`（35mm 導軌式 零排 16孔 黃銅）、`B37`（M12 M16 防水接頭 格蘭頭 IP68 尼龍 ×10）、`B38`（RVSP 2x0.3 屏蔽雙絞線 ＋ 20/22/24AWG 矽膠線 分色）、`B39`（管型冷壓端子 盒裝 E0508 E1508 TE0508）、`B40`（M2.5 M3 尼龍隔離柱 5mm 10mm 盒裝）、`B41`（25x25 PVC 開槽行線槽 ＋ 熱縮套管 盒裝）、`B42`（IP65 防水接線盒 115x90x55 ABS 帶膠圈）。
- **下一步**：用手機淘寶 App 核實上述 16 項實價與運費後，回填 Excel 即可完成 Phase 5 淘寶下單前核對。

### [2026-12-28 15:40] 核實 B13 / B2 實價並將 6 條失效短網址改為電腦版直連 — Antigravity — DONE
- **BOM 更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - **`B13` 港版合規 BS 1363 → C7 電源線**：選「黑色英标/C7八字尾直头」（2×0.75mm² 250V/3A，包郵到港），建議 **`1.5m` `¥19.98 × 2 = ¥39.96`**（短距可改 `1.0m` `¥17.98`）。
  - **`B2` ESP32-S3 44P 螺絲端子擴展板**：核實為 **`ESP32-S3-44P` 工業擴展板**，**`¥14.90`**（包郵到港）。
  - 將失效 `e.tb.cn` 短網址（`B33, B34, B5, B6, B7, B8`）全數替換為 `item.taobao.com/item.htm?id=...` 電腦版直連。
  - **更新後小計**：`淘寶下單清單`（有效 45 項）**`¥2,169.90`**；`盒B_物料清單` 淘寶小計 **`¥1,328.17`**（`HK$1,447.71`）。
- **下一步**：用上方直連連結／搜尋詞核實剩餘 `B33, B34, B5–B8, B9, B36–B42` 實價。

### [2026-12-29 11:26] 定案 B5（2米進口＋端子模組）與 B7（A02YYUW）實價 — Antigravity — DONE
- **BOM 更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - **`B5` DS18B20 防水溫度探頭**：定案合計 **`¥17.68`**（均標記 `✓`、賣家直送免運寄新界沙田）：
    - 探頭：`华北传感器仪表工厂店` 不鏽鋼直管＋三芯屏蔽線 **`2米 進口`** **`¥16.00`**（`id=20182609144&skuId=3804462622348`）。
    - 轉接模組：`深圳市创捷思电子` **`DS18B20单独模块`** **`¥1.68`**（PCB 印 `472` = 內建 `4.7kΩ` 上拉電阻，支援 `3.3V`）。
  - **`B7` A02YYUW 超聲波液位感測器**：`深圳市腾威环保科技` **`UART自动`**，實價 **`¥75.00`**（較原下架 `¥99` 省 `¥24`，免運寄新界沙田）。
  - **更新後小計**：`淘寶下單清單` 預算合計 **`¥2,158.33`**；`盒B_物料清單` 淘寶小計 **`¥1,356.13`**（≈`HK$1,478.18` @1.09）。
- **下一步**：完成 `B5` 兩件下單後，即可進行 Phase 5 收尾（核對 `HK$5,000` 門檻、校方批核）與等待到貨後啟動 Phase 6 正式控制韌體開發。

### [2026-12-29 11:41] 定案 B6 / B33（刪 222 膠） / B34（pH 粉各 1 包）實價 — Antigravity — DONE
- **BOM 更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - **`B6` pH 測試模組 + BNC 探頭**：`极客创享` `PH测试模块+可充探头` **`¥53.00`**（免運，已標記 `✓`）。
  - **`B33` 可剝離絕緣防水膠（704T）**：`胶水工厂企业店` `【可拆卸粘力好】☆704T☆100ml` **`¥14.00`**（免運，已標記 `✓`）；**已刪除 `222 低強度螺絲防鬆膠`**。
  - **`B34` pH 校準粉 + EC/TDS 校準液**：pH 粉改選 `欣迈仪器科技` **`PH4.00/6.86/9.18各1包` `¥5.70`**（免運，取代 30 包 `¥48`），另保留 `EC 1413 µS/cm 25mL` 暫估 `¥13.20`（合計 **`¥18.90`**，待買 EC 液並索取 SDS）。
  - **`B8` TDS 感測器**：仍標記為 **`未買`**（預算 `¥78`）。
  - **更新後小計**：`淘寶下單清單` 預算合計 **`¥2,157.41`**；`盒B_物料清單` 淘寶小計 **`¥1,355.21`**（≈`HK$1,477.18` @1.09）。
- **下一步**：補齊 **`B8`（TDS）**、`B34` 的 **`EC 1413 µS/cm` 校準液**，及核對 `B9` / `B36–B42` 與香港 6 項正式報價（`A4–A6, B11–B12, B35`）。

### [2026-12-29 12:01] 確認購買 B8 / B9 / B34 並建立學校化學室調配指南 — Antigravity — DONE
- **BOM 更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - **`B8` TDS 感測器**：`☑ 已購買` — DFRobot Gravity `SEN0244` **`¥78.00`**（免運）。
  - **`B9` 在線 ORP 電極（RS485）**：`☑ 已購買` — 秉晟传感 `【数字ORP电极】5米无温补 RS485` **`¥441.00`**（機身標示 `12–24VDC`、自帶 5m 線；待向客服索取 Modbus-RTU 暫存器表及線色定義）。
  - **`B34` pH 校準緩衝粉**：`☑ 已購買` — 欣迈仪器科技 `PH4.00/6.86/9.18各1包` **`¥5.70`**（免運）；`EC 1413 µS/cm` 因賣家無 SDS 改由學校化學室以 `0.01 M KCl` 配製（HK$0）。
  - **`B35` 補充備註**：標註 `3 M KCl`、`EC 1413 µS/cm` 與 `ORP` 核對液可評估由化學室按指南配製。
  - **更新後小計**：`淘寶下單清單` 預算合計 **`¥2,185.21`**；`盒B_物料清單` 淘寶小計 **`¥1,383.01`**（≈`HK$1,507.48` @1.09）。
- **新增文件**：[`docs/LAB_SOLUTIONS_PREP_GUIDE.docx`](./docs/LAB_SOLUTIONS_PREP_GUIDE.docx)（A4 橫向可列印 Word 委託單，供實驗室技術員配製 pH 4.00/6.86/9.18、EC 1413 µS/cm、3M KCl 保存液、飽和苯醌 ORP 核對液及沖洗瓶；已全面移除內部編號 `B6/B8/B9` 並改用正式科學專有名詞）。
- **下一步**：核對淘寶輔材批 **`B36–B42`**（7 項）＋ **`A7` Micro SD 卡**，及香港 6 項正式報價（`A4–A6, B11–B12, B35`）。

### [2026-12-29 12:30] 已購買 B36（CMK420 免螺絲導軌排）與 B38（RVSP 屏蔽線） — Antigravity — DONE
- **BOM 更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - **`B36` DIN 導軌式 GND 端子排**：`☑ 已購買` — `CMK420蓝色10只 ¥15 + 连接条10位-10只 ¥18 + 固定件5只 ¥5` 共 **`¥38.00`**（免運；0.08–2.5mm² 軟線免壓端子直夾，20 個 GND 孔）。
  - **`B38` 屏蔽線＋分色導線**：RS485 屏蔽線已買 `恒光线缆 RVSP 2×0.3mm² × 2m` **`¥4.80`**（免運）；仍待補 `22/24AWG 矽膠分色線`（暫估 `¥30.20`）。
  - **更新後小計**：`淘寶下單清單` 預算合計 **`¥2,208.21`**；`盒B_物料清單` 淘寶小計 **`¥1,406.01`**（≈`HK$1,532.55` @1.09）。
- **下一步**：補齊 `B38` 矽膠分色線、`B37`（M12/M16 格蘭頭，已確認 `WTREES`）、`B39–B42` 及 **`A7` Micro SD 卡**，加上香港 6 項正式報價。

### [2026-12-29 12:38] 完成 B38 矽膠分色線採購並將 22AWG 配色標準寫入 HTML — Antigravity — DONE
- **BOM 更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - **`B38` 分色矽膠導線 + RS485 屏蔽線**：`☑ 已購買` — 合計 **`¥43.55`**（`RVSP 2×0.3mm² × 2m ¥4.80` ＋ `22AWG 特軟矽膠線五色各10m 黑/白/紅/藍/黃 ¥38.75`，`id=758830769174`）。
  - **更新後小計**：`淘寶下單清單` 預算合計 **`¥2,216.76`**；`盒B_物料清單` 淘寶小計 **`¥1,414.56`**（≈`HK$1,541.87` @1.09）。
- **HTML 更新**：於 `scripts/render_schematic.py`（Tab 1/2 解說面板）與 `scripts/render_guide_tab.py`（Tab 5 施工檢核面板）新增「🎨 箱內駁線配色標準（22AWG 矽膠軟線）」5 色對照卡。
  - `python scripts/run_full_audit.py`：**7/7 ALL PASS**（HTML `415,718 B`）。
  - `python scripts/test_browser_e2e.py`：**6/6 ALL PASS**（已實看 `_e2e_tab1_2d.png` 與 `_e2e_tab5_3d_step9_all.png`）。
- **下一步**：核對最後 4 件輔材 **`B39–B42`**、`B37`（確認 `WTREES` M12×6 + M16×4 已買否）、**`A7` Micro SD 卡**及香港 6 項正式報價（`A4–A6, B11–B12, B35`）。

### [2026-12-29 14:23] Tab 5 新增 Step 4g（上方 4 探頭＋B42 防水箱實體安裝與排序專圖） — Antigravity — DONE
- **HTML / 3D 導覽更新（[`scripts/render_guide_tab.py`](./scripts/render_guide_tab.py) & [`scripts/test_browser_e2e.py`](./scripts/test_browser_e2e.py)）**：
  - 於 Tab 5 新增 **Step 4g（第 10/11 步）** 專屬 3D 實體安裝視圖（`mode: "sensors_mount"`），隱藏 Box B 與水泵，純粹展示 **上方 4 探頭＋`B42` 防水箱（F2：`158×90×60 mm`）** 的實體排序與安裝方法：
    - `B42` 盒內展示實拍貼圖之 `PH-4502C` 與 `TDS SEN0244`（墊 M2.5 尼龍柱）及箱底 3 個格蘭頭（`M16 pH`、`M12 TDS`、`M12 束1出箱`）。
    - 右上展示實拍貼圖之 `DS18B20` 與 `ORP RS485`（標明不入 `B42`、直走束 2）。
    - 魚缸上緣由左至右依序夾固 **① pH → ② TDS（標示黑色膠套高於最高水位 ≥2 cm）→ ③ DS18B20（不鏽鋼直管全浸）→ ④ ORP（遠離 TDS 防干擾）**，左右兩側以獨立 U 型滴水彎輸出 **束 1（類比 6 線 → Box B 孔 1）** 與 **束 2（數位＋12V 7 線 → Box B 孔 2）**。
  - 同步於 Step 4a 更新 `E0508` / `E1508` 壓接建議，並將 `B41` 線槽（`高25×寬25 1米`，`¥4.20`）寫入 BOM。
- **驗證結果**：
  - `python scripts/run_full_audit.py`：**7/7 ALL PASS**（HTML `434,726 B`）。
  - `python scripts/test_browser_e2e.py`：**6/6 ALL PASS**（11 步導覽全過，已實看 `_e2e_tab5_3d_step4g_sensors.png` 確認文字無裁切、走線零穿越缸面、標籤零重疊）。
- **下一步**：核對並確認 `B37 / B39 / B40 / B41（熱縮管＋線號貼）/ B42（F2 158×90×60 mm）` 與 `A7` Micro SD 卡及香港 6 項正式報價。

### [2026-12-29 14:25] 更新 B37（已買 WTREES 格蘭頭）與 A7（沿用原連結 ¥111.9） — Antigravity — DONE
- **BOM 更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - **`B37` IP68 尼龍防水接頭**：`☑ 已購買` — `WTREES`（`M12*1.5 黑色 ¥0.14/個起 ×6 ＋ M16*1.5 黑色 ×4`，估總約 **`¥2.00`**，`id=546470227747`）。
  - **`A7` Micro SD 記憶卡（64GB）**：依指示沿用原連結實價 **`¥111.90`**。
  - **全案最新預算總覽（@1.09，含香港 6 項與 R24 集運 `HK$250`）**：淘寶 **`¥2,278.66`（`HK$2,483.74`）** ＋ 香港 6 項預估 **`HK$1,596.07`** ＋ 集運 **`HK$250.00`** ＝ **`HK$4,329.81`**（距 `HK$5,000` 門檻尚餘 **`HK$670.19`**）。
- **下一步**：確認 `B39`（`¥16.9` 端子＋鉗）、`B40`（`¥24.55` M2.5 尼龍柱）、`B41`（熱縮管＋線號貼）、`B42`（`F2 158×90×60 mm`）已買實價，即可完成淘寶批並轉進香港 6 項報價。

### [2026-12-29 14:45] Step 4g 全面升級為已購買型號實物圖＋90° 垂直裝板＋盒內接線＋面板去重 — Antigravity — DONE
- **實物探頭貼圖（[`scripts/pack_part_textures.py`](./scripts/pack_part_textures.py) → `docs/vendor/part_textures.js` 32 張離線 WebP）**：
  - 新增 4 張已購買型號去背實物直立探頭圖：`probe_ph`（极客创享可充藍頭 BNC）、`probe_tds`（DFRobot 官方 SEN0244 黑色雙針探頭）、`probe_ds18b20`（不鏽鋼直管）、`probe_orp`（秉晟传感 RS485 工業電極）。
- **Tab 5 Step 4f / 4g 與面板優化（[`scripts/render_guide_tab.py`](./scripts/render_guide_tab.py)）**：
  - Step 4g 4 支探頭全改為上述實物去背圖；`B42` 內 `PH-4502C` 與 `TDS SEN0244` 旋轉 **90° 垂直朝下**直對箱底 `M16`/`M12` 格蘭頭，並畫出盒內分色電線匯至右底孔（束 1）。
  - 明確分工右側檢核面板：**Step 4f** 集中 Box B 至感測器跨箱接線；**Step 4g** 集中變送板入 `B42` 盒內安裝與 4 探頭水位定位。
  - 移除 `#sideGuidePanel` 重複的「🎨 箱內駁線配色標準（22AWG 矽膠軟線）」（全站統一僅於下方 `#sideInspectorPanel` 顯示一次）。
- **驗證結果**：`pack_part_textures.py` 32/32、`run_full_audit.py` **7/7 ALL PASS**（HTML `431,015 B`）、`test_browser_e2e.py` **6/6 ALL PASS**（已實看 `_e2e_tab5_3d_step4g_sensors.png` 與 `_e2e_tab5_3d_step9_all.png` 確認零裁切、零重疊）。

### [2026-12-29 14:52] 淘寶購物車 51 件唯讀總稽核＋全面重整同步 BOM 四分頁 — Antigravity — DONE
- **購物車稽核發現（`world.taobao.com/cart/cart.htm`，51 件中 47 件屬本專案、4 件為個人物品）**：
  - **🚨 必修正（立省 `¥198–203`）**：
    1. `B36` `CMK420蓝色10只` 數量誤撳 **`10`**（=100只 `¥150`）→ 必改回 **`1`**（`¥15`），**立省 `¥135`**。
    2. `B23` 24V LED 燈棒重複加入 **35CM ×2（`¥54`）** 與 **50CM ×2（`¥63`）** → 刪走 50CM，**立省 `¥63`**。
    3. `B41` PVC 線槽 25×25 加入 2 米（`¥10`），1 米（`¥5`）已足（可選省 `¥5`）。
  - **❌ 漏買／缺半件（7 項）**：`B5` 2米進口不鏽鋼 DS18B20 探頭（車內只有 `¥1.68` 模組）、`B19` `10kΩ 1%` 分壓電阻（車內只有 `1N5408`）、`B42` `F2 158×90×60 mm` 防水箱、`B41` 熱縮套管包＋防水線號貼、`B27` M12 防水透氣閥、`B32` 魚缸 4 探頭固定夾／吸盤（車內只有扎帶）、`B31` 航空插頭（可選取消）。
- **BOM 全面重整（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - 同步 `A7` Micro SD 卡實價 **`¥106.90`** 及全數購物車優惠實價回寫 `盒A_物料清單`、`盒B_物料清單`、`總覽摘要`，並將 `淘寶下單清單` 依 `A1..A11 → B1..B42` 整齊重排（綠底 35 項已入車／黃底 9 項待補或調整，移走香港 `A4`）。
  - **最新全案總計（@1.09，連香港 6 項＋R24 集運 `HK$250`）**：淘寶 44 項 **`¥2,170.86`（`HK$2,366.24`）** ＋ 香港 6 項 **`HK$1,596.07`** ＋ 集運 **`HK$250.00`** ＝ **`HK$4,212.30`**（距 `HK$5,000` 門檻尚餘 **`HK$787.70`**）。
- **下一步**：喺淘寶購物車改走 `CMK420` 數量與刪走 50CM 燈棒、補齊上述漏件，並跟進香港 6 項正式報價。

### [2026-12-29 16:02] BOM 拆獨立列＋更新 B27/B42/B41b/B41c/B19c 實價＋取消 B31 — Antigravity — DONE
- **BOM 結構與實價更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - 將重疊產品拆為獨立列：`B5a/B5b`、`B19a/B19b/B19c`、`B32a/B32b`、`B36a/B36b/B36c`、`B38a/B38b`、`B41a/B41b/B41c`。
  - 更新實價與連結：`B19c` 洞洞板 `¥3.20`、`B27` M12 透氣閥 `¥3.50`（平頭 5.5mm 牙長，備註壁厚 3–4mm 可評估 7–10mm 牙長）、`B41b` 熱縮套管 150 片透明 `¥14.27`、`B41c` 防水線號貼 5 色 150 貼 `¥5.80`、`B42` 恒长远 F2 `158×90×60mm` `¥4.40`。
  - 取消 `B31` 航空插頭套裝（`¥17.41`），改由 `B37` IP68 格蘭頭直出。
  - **最新全案總計（@1.09，連香港 6 項＋R24 集運 `HK$250`）**：淘寶 52 有效列（46 綠 / 6 黃）**`¥2,154.49`（`HK$2,348.39`）** ＋ 香港 6 項 **`HK$1,596.07`** ＋ 集運 **`HK$250.00`** ＝ **`HK$4,194.46`**（距 `HK$5,000` 門檻尚餘 **`HK$805.54`**）。
- **下一步**：確認 `B5a` 探頭、`B19b` 10K 實價、`B32b` 探頭夾尺寸（勿全買 20–25mm），並於購物車修正 `B36a`/`B23`/`B41a` 數量。

### [2026-12-29 16:22] 淘寶下單前核對 100% 完成（54/54 綠燈齊車）＋完整保留 Human review — Antigravity — DONE
- **BOM 最終同步（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - 全數補齊實價並轉綠燈：`B5a` DS18B20 2米探頭 `¥16.00`、`B19b` 10K 1/4W 1% 電阻 `¥0.87`、`B19c` 5×7cm 洞洞板 `¥3.20`、`B32b` `6mm` 吸盤（4個）`¥4.90`、`B32c` `12mm` 吸盤（4個）`¥5.90`、`B32d` `20–25mm` 強力吸盤夾（2個）`¥3.90`（提醒購物車目前 qty 2，若只夾 1 支 ORP 可改 1 省 `¥3.90`）。
  - 已確認修正數量／刪重複：`B36a`（`10 → 1`）、`B23`（刪 `50CM`）、`B41a`（`2 → 1`）。
  - **完整保留 `Human review` 欄**：盒 A 8 項／盒 B 36 項／淘寶清單 43 項。
  - **最新全案總計（@1.09，連香港 6 項＋R24 集運 `HK$250`）**：淘寶 54 項 **`¥2,158.46`（`HK$2,352.72`）** ＋ 香港 6 項 **`HK$1,596.07`** ＋ 集運 **`HK$250.00`** ＝ **`HK$4,198.78`**（距 `HK$5,000` 門檻尚餘 **`HK$801.22`**）。
- **下一步**：淘寶結帳（順手檢查 `光年爪` qty 與底部 4 件個人物品未勾選）；接著處理**香港 6 項正式報價**（e絡盟 `A4/A5/B11/B12`、PD 火牛 `A6`、ORP 校正液 `B35`）與呈交校長批核。

### [2026-12-29 16:38] 淘寶購物車 56 件最終唯讀覆核 ALL PASS＋整理盒 A＋B35 紫底標示 — Antigravity — DONE
- **淘寶購物車最終唯讀稽核（`world.taobao.com/cart/cart.htm`）**：
  - **56 / 56 件全數有效且有貨**（＝BOM 54 項淘寶獨立列＋`B18` 雙色燈＋`B37` 雙規格格蘭頭）；**0 件個人物品**、**0 件缺貨／失效**、**0 件重複 `(itemId, skuId)`**。
  - 逐項核對 PASS：`B36a` CMK420 qty=1、`B23` 僅 35CM×2（`10W×2=20W`，配 `GST36B24 36W` 負載 55.6%）、`B41a` 線槽 qty=1、`B32d` 光年爪 qty=1、`B27` 圆头 `M12×1.5` **7mm** 牙長、`B5a` 2m、`B19b` 10K `¥0.87`、`B32b/c` 6mm & 12mm。
- **Excel BOM（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - `盒A_物料清單` 已整齊排序（`A4/A5/A6` 藍底 → `A1/A2/A3/A7/A9/A10/A11` 綠底 → `A8/A12` 灰底），完整保留 `Human review`。
  - `B35` ORP 校準液定案香港購買並標**紫底（`#E6E0F8`）**；同步更新 `B12/B23` 瓦數與 `B27` 7mm 牙長。
- **下一步**：淘寶一鍵結帳；跟進**香港 6 項正式報價**（e絡盟 `A4/A5/B11/B12`、PD 火牛 `A6`、ORP 校正液 `B35`）。

### [2026-12-29 16:46] 正式納入 B4 DS3231 RTC 時鐘模組（SSOT＋HTML＋BOM 全同步） — Antigravity — DONE
- **`hardware/wiring.yaml`（新 SHA-256: `2a122c00080a`）**：將 `ds3231` 由 `optional: true` 轉為正式納入 `DS3231 RTC 時鐘模組`（共用 `GPIO8/9` I²C `0x68` ＋ `3V3` 共地，零煩惱防反向充電風險），移除 `W38/W39/W48/W49` `（可選）` 標記。
- **驗證與重新生成**：`run_full_audit.py` **7/7 ALL PASS**（HTML `431,512 B`）；`test_browser_e2e.py` 執行中（結果見下回合通知）。
- **Excel BOM（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：將 `B4` 由已取消轉回 `待補入車`（暫估 `¥10.00`），同步加入 `淘寶下單清單`（有效 **55 項**）。
  - **最新全案總計（@1.09）**：淘寶 55 項 **`¥2,168.46`（`HK$2,363.62`）** ＋ 香港 6 項 **`HK$1,596.07`** ＋ 集運 **`HK$250.00`** ＝ **`HK$4,209.68`**（距 `HK$5,000` 門檻尚餘 **`HK$790.32`**）。

### [2026-12-29 16:59] 高對比電線配色（深藍/普通藍＋自動化測試）＋修復 Step 4g pH-4502C 消失與點擊 — Antigravity — DONE
- **配色修正與自動化測試（`hardware/wiring.yaml` 新 SHA-256: `cb241e2c233f`）**：
  - `W47` / `W49`（I²C `SCL`）由低對比「藍白 `#60a5fa`」改為高對比 **「深藍 `#1e3a8a`」**（`SDA` 保留普通藍 `#2563eb`）；同步修正 `scripts/generate_all.py`、`scripts/render_guide_tab.py`、`scripts/render_wokwi_tab.py`。
  - 在 [`scripts/test_html_schematic.py`](./scripts/test_html_schematic.py) 新增 **Check 7**（禁止低對比 `藍白` / `#60a5fa` 殘留）。
- **Step 4g 3D Bug 修復（[`scripts/render_guide_tab.py`](./scripts/render_guide_tab.py)）**：
  - `b42Lid` 補設 `depthWrite: false` + `renderOrder = 1`，解決旋轉至右側角度時透明蓋遮蔽 `pH-4502C` 變送板之問題。
  - 為 `pH-4502C`、`TDS SEN0244` 變送板（`renderOrder = 6`）及 4 支實物探頭補掛 `userData: { kind: "comp", id }` 並加入 `gPickables`，現可直接點擊查閱資訊。
- **驗證**：`run_full_audit.py` **7/7 ALL PASS**（HTML 2D 7/7、3D 8/8、Wokwi 7/7）；`test_browser_e2e.py` 執行中。

### [2026-12-29 17:09] Step 4g 針腳級接線精準修正（修好 TDS 正負極反接＋pH 誤接 To）＋香港 e絡盟開頁回報 — Antigravity — DONE
- **Step 4g 3D 接線精準修正（[`scripts/render_guide_tab.py`](./scripts/render_guide_tab.py)）**：
  - 新增 `uvToWorld4g(it, u, v)`（精確對應 `rotation.z = +Math.PI/2`），以實測像素座標定位：
    - **`PH-4502C`**：紅線（5V）→ 第 1 針 **`V+`**、黑線（GND）→ 第 2 針 **`G`**、黃線（PO）→ 第 4 針 **`Po`**（修正原誤接 `To`）。
    - **`TDS SEN0244`**：**修正正負極反接** — 黑線（GND）→ 第 1 針 **`-`**、紅線（5V）→ 第 2 針 **`+`**、藍線（AO）→ 第 3 針 **`A`**（垂直拉出不交叉）。
    - **M2.5 黑色尼龍柱**：改對齊兩塊變送板實測四角安裝孔（無懸空外露）。
- **貼圖盤點**：`docs/vendor/part_textures.js` 32 張貼圖均為 WebP（18 張實拍去背 / 14 張標記清晰之工作室合成圖），3D 畫面已無元件 SVG。
- **香港 e絡盟（`hk.element14.com`）開頁回報**：內建瀏覽器受站方安全檢查攔截（商品／搜尋頁回報 HTTP 403），已保留 4 個分頁並整理 `A4/A5/B11/B12` 直達連結與官方 `Trade Account` / `+852 2268 9888` 學校出數資料；`A6`（30W–45W UK Plug USB-C PD）於 e絡盟 HK 無明顯現貨。
- **驗證**：`run_full_audit.py` **7/7 ALL PASS**（HTML `433,921 B`）；`test_browser_e2e.py` **6/6 ALL PASS**；已實看 `_e2e_tab5_3d_step4g_sensors.png` 確認針腳完全對正。

### [2026-12-29 17:38] 同店整合 e絡盟 A6＋全倉過時規格清零＋實物貼圖升級＋Step 5 實景空間重構 — Antigravity — DONE
- **BOM `A6` 更新與本機 Chrome 開頁**：
  - `proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護） `盒A_物料清單` R07（`A6`）已改為同店 e絡盟 **Raspberry Pi SC1154 黑色 27W USB-C PD（`dp/4263041`，`HK$98.60` / `¥90.46`）**，與白色 `A5` 顏色區分並省 `HK$51.39`（5 件香港貨全數同店 e絡盟下單）；已確認全部 `Human review` 欄位 100% 完整保留（盒A=9、盒B=48、淘寶=55）。
  - 已改用使用者本機 Chrome（非 sandbox browser）開啟 `dp/4263041`（`A6` 推薦）、`dp/3929198`（`A6` 60W 備選）、`dp/4263036`（`A5`）、`dp/2815882`（`B11`）、`dp/2815897`（`B12`）。
- **全倉過時規格嚴格審查與 SSOT 同步（`hardware/wiring.yaml` 新 SHA-256: `fb994c94c560`, `rev 2026-12-29`）**：
  - `led_bar_1/2`：`50cm` → **`35cm`（`10W×2=20W`，`r_eq_ohm: 57.6`）**，**`[WARN][PSU_DERATING]` 警告完全清零**（24V 負載率降至 `56.2%`）。
  - 箱體：`300×250×130` → **`300×300×170 mm`** IP65 透明門防水箱（同步修正 `render_schematic.py` 標題欄、`render_3d_tab.py`、`render_guide_tab.py`、`generate_all.py`、`DESIGN.md`、`proposal/08-decisions.md`）。
  - GND 匯流排：`12 孔` → **`CMK420 GND (20孔)`**（`max_ports: 20`，20 實孔，11 條 GND 線均勻分配）。
  - 導軌指示燈：`24V 紅色`、`12V 綠色`；`B13` 已確認散買；`DS3231` 移除「可選」標記；`TE0508` 註解更新為 **`E1508` 雙壓取代**；`DESIGN.md` `GST60B24/B12` → `GST36B24-P1J/GST25B12-P1J`；`test_threejs_3d.py` 新增 `50cm`/`50CM`/`核實燈棒≤14W`/`300×250×130` 防回歸禁用字詞檢查。
- **實物貼圖升級與端子像素校準（`docs/vendor/part_textures.js` 32 張 WebP，`602,226 B`）**：
  - 新增高解析實物照：`ads1115`（單排底部 10 針）、`fuse_rt18`（`CHYSN RT18-32X` 紅窗）、`din_ind_24v`（紅燈）、`din_ind_12v`（綠燈，HSV 同款色相校準）、`lxw20_sw`（`STIDELE LXW20-11` 原廠實物裁切＋右側 COM/NO 黃銅端子）；沿用實拍 `a02yyuw`。
  - 因 `gemini-nano-banana-3` 伺服器 HTTP 503 容量上限，其餘 2 組改為高精準正投影工作室繪製：`din_gnd_busbar`（**京红 CMK420 藍色 20 孔** 10 只×2 孔＋10 位短接條＋端擋）、`led_bar_24v`（**35cm 雙排強磁 10W** SMD 2835 鋁槽）；並更新 `psu_gst36b24` 銘牌。
  - 重測像素 `(u, v)` 並更新 `PIN_UV_MAP` 與 20 孔 `DIN_GND_SLOT_U`（均勻分散 11 條 GND 線）。
- **Tab 5 Step 5 實景空間重構（[`scripts/render_guide_tab.py`](./scripts/render_guide_tab.py)）**：
  - 移除懸空 B42 與未購買亞克力架；4 支探頭以黑色吸盤固定於**後缸壁右側**（順序與間距對齊 Step 4g，不擋正面觀賞）。
  - `B42`（`158×90×60` 等比例）以鋁合金支架**實體吊裝於下層右側鋁架上方乾區（Box B 正上方）**，內置 90° 垂直兩板、**僅底開 3 孔**；`① pH / ② TDS` 翻後沿→U 型滴水彎→入 B42 底孔，`③ DS18B20 / ④ ORP` 直下→U 型滴水彎→入 Box B 孔 2。
  - 新增 **2× `35cm` 24V 磁吸燈棒**吸於底濾上方鋁架橫樑（免 `B28` 燈架）；Box B 調為 `300×300×170` 正方比例＋紅 24V / 綠 12V LED。
- **驗證結果**：
  - `python scripts/run_full_audit.py`：**7/7 ALL PASS**（`verify_wiring.py` 0 錯誤且 0 `PSU_DERATING`、`--self-test` 12/12、原生 `ngspice` 5/5、`test_html_schematic.py` 7/7、`test_threejs_3d.py` 8/8、`test_wokwi_diagram.py` 7/7）。
  - `python scripts/test_browser_e2e.py`：**6/6 ALL PASS**（真實 Chrome，Console / JS / 離線資源 / 貼圖警告均為 0）。
  - 已透過 `read_file` 實看 `_contact_sheet.jpg`、`_pin_alignment_check.jpg`、`_e2e_zone0_lighting.png`、`_e2e_zone1_din.png`、`_e2e_zone2_esp32.png`、`_e2e_tab5_3d_step10_site.png`、`_e2e_tab5_3d_step10_sump.png`、`_e2e_tab5_3d_step10_boxb.png`。
- **下一步**：確認 `B4 DS3231` 已補入淘寶購物車並結帳；透過使用者已開啟之 e絡盟 5 個分頁申請 `Trade Account`（或致電 `+852 2268 9888`）一次出齊 `A4/A5/A6/B11/B12` 正式報價。

### [2026-12-29 18:48] 實物貼圖全面升級＋全站去牌子＋NC/ZXL-H12/CMK420/C45/B42 定案與 BOM 同步 — Antigravity — DONE
- **BOM 更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - 更新 `B21`（藍色 `LXW20-11M` 常閉 NC `22+`/`21-` 接法）、`B22`（`ZXL-H12` 四檔緩啟動器，底部 4 線左→右 V-/V+/V+/V-）、`B42`（主缸右側上方乾區，側離水面 ≥10 cm，底開 3 孔，預留 TDS 83cm 校準餘量）。
  - 新增 `B21b`（`6.3mm` 帶護套母插簧端子 1 包，暫估 `¥3.00`，狀態「待加購物車」），修復 `淘寶下單清單` 合計公式（`=SUM(H5:H60)`，涵蓋 `B42` 與 `B21b`）並擴大 `總覽摘要` `SUMIFS`/`COUNTIFS` 至 R62；全部 `Human review` 欄位 100% 完整保留（盒A=8、盒B=47、淘寶=54）。
- **實物貼圖重製與全站去牌子化（`docs/vendor/part_textures.js` 33 張 WebP，`590,315 B`）**：
  - 替換真實圖片並去除牌子字樣：`lxw20_sw`（藍色雙磁鐵 `LXW20-11M`，移除紅字廠商名，底部新增 4 支 6.3mm 銀色扁插片與 `21(-)`/`22(+)` 標記）、`soft_start_24v`（白色 `ZXL-H12` 實物裁切去背，移除品牌與二維碼，保留按鍵與底部 4 條引線）、`a02yyuw`（黑色雙耳防水款，平滑淡除中央字樣）；移除 `fuse_rt18`（`CHYSN`）、`rs485_mod`（`Waveshare`）、`ddr_15g_5`（`MW`）、`relay_2ch`（`SONGLE`）、`psu_gst*`（`Mean Well`）標記。
  - 重繪真實結構：`din_gnd_busbar`（**CMK420 20 孔** 灰色單體＋上下藍色手柄＋`1–10` 白條＋中央紅色 10 位連接條＋兩端灰色固定件）與 `din_rail_c45`（**35mm 黃鋅開槽 C45 鋼導軌**）。
  - `hardware/wiring.yaml`（新 SHA-256: `b2d1cd7e9a99`）、`render_schematic.py`、`render_safety_tab.py`、`render_3d_tab.py`、`render_guide_tab.py` 全數去除使用者可見之牌子名稱，`test_threejs_3d.py` 新增自動防回歸檢查。
- **3D DIN 導軌／CMK420 雙排／微動開關／Tab 5 13 步拆細與 B42 上移**：
  - 修正 Tab 2 附圖 1：移除紅／綠指示燈上方多餘浮球，改為貼合燈罩淡色圓片；保險絲／指示燈入線改為頂／底垂直接線口（`z=0.15`）；`W35` 改走 CMK420 上排孔經 `y=-5.65`（高於導軌）；`W64/W68/W69` 改走最左側垂直線槽（避開保險絲與指示燈縫隙）。
  - 啟用真實 `buildDinRail3D` 黃鋅開槽 C45 導軌＋`B20` 黑護套；CMK420 啟用真實上下雙排（7 條箱內線出上排、4 條外線出下排）；`sw_light_1/2` 改接底部 NC `22(+)`/`21(-)`；2D 原理圖同步改為 NC 符號。
  - Tab 5 Step 2 拆細為 **2a（鎖導軌與保護套）→ 2b（5 件保護／降壓）→ 2c（CMK420 拼裝特寫）**（共 13 步）；Step 4g 明示 BNC（~100cm）與 XH2.54-2P（83cm）柔性軟線；Step 5 `B42` 上移至**主缸右側上方乾區支架**並升級黑色雙耳 `A02YYUW`。
- **驗證結果**：
  - `python scripts/run_full_audit.py`：**7/7 ALL PASS**（`verify_wiring.py` 0 錯誤、`--self-test` 12/12、原生 `ngspice` 5/5、`test_html_schematic.py` 7/7、`test_threejs_3d.py` 8/8 含 NC/ZXL-H12/CMK420 雙排與零牌子名檢查、`test_wokwi_diagram.py` 7/7）。
  - `python scripts/test_browser_e2e.py`：**6/6 ALL PASS**（真實 Chrome，0 Console / JS / 離線資源 / 貼圖警告，Tab 5 即時啟動 257ms）。
  - 已透過 `read_file` 實看 `_contact_sheet.jpg`、`_pin_alignment_check.jpg`、`_e2e_zone0_lighting.png`、`_e2e_zone1_din.png`、`_e2e_tab2_3d_wago.png`、`_e2e_tab5_3d_step2c_cmk420.png`、`_e2e_tab5_3d_step4g_sensors.png`、`_e2e_tab5_3d_step10_site.png`。
- **下一步**：確認 e絡盟訂單狀態（先前轉圈結帳頁），並在淘寶補齊 `B4 DS3231` 與新增之 `B21b 6.3mm 母插簧端子` 後一併結帳。

### [2026-12-29 19:07] e絡盟訂單 Ref: `[已去敏]` 同步＋A02YYUW／高清 ZXL-H12／寫實 CMK420／銳利 90° 走線升級 — Antigravity — DONE
- **e絡盟已下單資訊同步至 BOM（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - 依訂單確認截圖（**Ref: `[已去敏]`**、`PO: `[已去敏]`、`Trade Account`、`Dec 29, 2026`、`Standard delivery`、合計 **`HK$1,246.06` 免運費**）將 **`A4`**（`4255998` RPi 5 4GB）、**`A5`**（`4263036` SC1149 White 27W）、**`B11`**（`2815882` GST25B12-P1J）、**`B12`**（`2815897` GST36B24-P1J）狀態改為 **`已下單（e絡盟）`** 並保留 100% `Human review` 欄位（淘寶=115、盒A=25、盒B=110 非空儲存格完全不變）與 56 格 `總覽摘要` 公式。
  - **重要提醒**：**`A6`**（14 吋螢幕專用黑色 27W PD 火牛 `SC1154` `4263041`，`HK$98.60`）**未在訂單 `[已去敏]` 內**，暫維持「待正式報價」等候使用者確認是否沿用現有 USB-C PD 火牛或補單。
- **3 項實物貼圖高清／寫實升級（[`scripts/pack_part_textures.py`](./scripts/pack_part_textures.py) → `docs/vendor/part_textures.js` 33 張 WebP，`653,319 B`）**：
  - **`a02yyuw`（`472×440 RGBA`）**：改用使用者提供之正面實拍圖（保留舊 `a02yyuw_black.jpg` 備份），清透雙耳鎖孔與盤線內洞（保護白色 4-pin JST 插座），縮緊 `slabOverrides.a02yyuw` 至上方雙探頭長方殼體後，零裁角、零灰框外露。
  - **`soft_start_24v` / `ZXL-H12`（`348×680 RGBA`, `quality=92`）**：升解析度至 680px 高後全區覆寫正面面板（僅保留黑色圓形微動按鍵），徹底清除殘餘 `"手册"` 字樣與右側刻度雜點，並重繪高 DPI 繁中文字與底部 `進線/出線` 標記。
  - **`din_gnd_busbar` / `CMK420`（`1040×410 RGBA`, `quality=92`）**：高解析寫實 PA66 模壓灰殼漸層、立體天藍弧形扳手、凹槽金屬簧片反光、清晰 `1`–`10` 白條、立體陰影紅色 10 位連接條與金屬十字螺絲固定件；新增 `slabOverrides.wago_gnd_logic` 收斂底盒零外露。
- **銳利 90° 管線幾何與 CMK420 零交叉整線（[`scripts/render_3d_tab.py`](./scripts/render_3d_tab.py)、[`scripts/render_guide_tab.py`](./scripts/render_guide_tab.py)）**：
  - 新增並共用 Bishop frame `buildSharpOrthoTubeGeometry` 取代均勻取樣的 `THREE.TubeGeometry`，徹底消除長電線 90° 轉角切弦斜線（同步套用至 Tab 2 主線、選線光暈與 Tab 5 導覽線）。
  - 修正 CMK420 上排 7 條與下排 4 條 GND 線均於 `s0/s1` 先完成 Z 層轉換再走水平／垂直階梯軌道（上排 `-7.25..-5.75`、下排 `-12.00..-12.80`），完全零斜線零交叉。
  - 將「箱內中下排 221-415 與 DIN 電源」深藍分區標牌由 CMK420 上方線道遷移至左上開闊空區（`x=-10.3, y=0.55`），零壓線遮擋。
- **驗證結果**：
  - `python scripts/pack_part_textures.py`：**PASS**（33 張 WebP，`653,319 B`）。
  - `python scripts/run_full_audit.py`：**7/7 ALL PASS**（`verify_wiring.py` 0 錯誤、`--self-test` 12/12、原生 `ngspice` 5/5、`generate_all.py` HTML `456,191 B`、`test_html_schematic.py` 7/7、`test_threejs_3d.py` 8/8、`test_wokwi_diagram.py` 7/7）。
  - `python scripts/test_browser_e2e.py`（沙盒外）：**6/6 ALL PASS**（真實 Chrome，Console / JS / 離線資源 / 貼圖警告均為 0，Tab 5 即時啟動 `143ms`）。
  - 已透過 `read_file` 實看 `_contact_sheet.jpg`、`_pin_alignment_check.jpg`、`_e2e_zone0_lighting.png`、`_e2e_zone1_din.png`、`_e2e_tab2_3d_wago.png`、`_e2e_zone4_pumps_ext.png`、`_e2e_tab5_3d_step2c_cmk420.png`。
- **下一步**：確認 **`A6`（14 吋螢幕 PD 火牛 `SC1154` `4263041`）** 是否補單或沿用現有 PD 火牛、確認 **`B21b`（6.3mm 母插簧端子）** 採購或改焊錫，並完成淘寶 `B4 DS3231` 結帳。

### [2026-12-29 21:06] A02YYUW 直出四線零交叉修正＋Tab 5 B42 外貼右玻璃＋BOM A6 待補單與本機 Chrome 開頁 — Antigravity — DONE
- **`A02YYUW` 實拍頭＋直出四線接線修正（[`scripts/pack_part_textures.py`](./scripts/pack_part_textures.py)、[`scripts/render_3d_tab.py`](./scripts/render_3d_tab.py)）**：
  - `gemini-nano-banana-3` 伺服器 HTTP 503 容量上限，改採 **方案 B**：保留使用者正面雙耳雙探頭實拍頭部與防折尾套（清透雙耳鎖孔），合成至 `520×320 RGBA` 高清畫布並接出立體陰影黑色防水電纜、熱縮分線套與 **4 條水平直出分色線（紅 `VCC`／黃 `TX`／白 `RX`／黑 `GND`）及鍍錫線頭**。
  - 更新 `PIN_UV_MAP.a02yyuw`（`u=0.055`, `v=[0.54, 0.65, 0.76, 0.87]`）、`LAYOUT_3D.a02yyuw` 與 `slabOverrides.a02yyuw`（底盒精準收於黑色雙探頭殼體後），並將 `W42/W51/W52/W43` 重排為 **100% 零交叉嵌套 L 型階梯走線**，實測 4 條 3D 線精準對接 4 支實線頭。
- **Tab 5 Step 5 `B42` 平貼主缸右外壁（[`scripts/render_guide_tab.py`](./scripts/render_guide_tab.py)）**：
  - 移除未購之鋁合金延伸支架，將 `B42`（`158×90×60mm`）改以 4 塊 **3M 防水子母扣／VHB** 直接平貼於**主缸右側玻璃外壁乾區**（底開 3 孔朝下、pH/TDS 90° 垂直朝外，保留 U 型滴水彎與束 1 沿右側立柱入 Box B 底孔 1），同步更新 Step 5 步驟說明。
- **BOM 與本機 Chrome（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - **`A6`**（`SC1154` 黑色 27W UK Plug，`4263041`，`HK$98.60`）更新狀態為 **`待補單（e絡盟）`**（註明可致電 `+852 2268 9888` 報 `Ref: `[已去敏]` 嘗試合併原單）；`B42` 補充 3M 子母扣直貼右外壁備註。**100% 保留所有 `Human review` 儲存格**與 56 格公式；已於使用者本機 Chrome 開啟 `4263041` 商品頁。
- **驗證結果**：
  - `python scripts/pack_part_textures.py`：**PASS**（33 張 WebP，`651,023 B`）。
  - `python scripts/run_full_audit.py`：**7/7 ALL PASS**（`verify_wiring.py` 0 錯誤、`--self-test` 12/12、原生 `ngspice` 5/5、HTML `456,433 B`、`test_html_schematic.py` 7/7、`test_threejs_3d.py` 8/8、`test_wokwi_diagram.py` 7/7）。
  - `python scripts/test_browser_e2e.py`（沙盒外）：**6/6 ALL PASS**（真實 Chrome，0 Console / JS / 離線資源 / 貼圖警告，Tab 5 即時啟動 `149ms`）。
  - 已透過 `read_file` 實看 `_contact_sheet.jpg`、`_e2e_zone4_pumps_ext.png`、`_e2e_tab5_3d_step10_site.png` 確認無誤。
- **下一步**：確認 e絡盟補單 `A6`（`4263041`），以及淘寶 `B21b` 改選 **`6.3MM插簧+护套（100套）`**（**勿買錯截圖現選之無護套款**）並完成 `B4 DS3231` 與分單結帳。

### [2026-12-29 21:18] B21b 已購更新＋安裝教學寫入 HTML＋3M 魔術貼與 A6 免運建議 — Antigravity — DONE
- **BOM 更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：`B21b` 更新為 **`6.3MM插簧+护套（100套）`**（盛鼎汇，`¥9.60`，狀態 **`已購買`**，已寫入連結與免購 `SN-48B` 備註）；**100% 保留所有 `Human review` 儲存格**。
- **HTML 安裝教學更新（[`scripts/render_guide_tab.py`](./scripts/render_guide_tab.py) → `docs/interactive-wiring-guide.html` `456,642 B`）**：Step `4b`（24V 燈光）已加入 `B21b` 尖嘴鉗捲緊銅翼（可補點焊錫）＋拉扯測試後套透明護套之施工提示。
- **驗證結果**：`python scripts/run_full_audit.py` **7/7 ALL PASS**（0 錯誤、0 警告回歸）。
- **下一步**：向 e絡盟客服（`+852 2268 9888`）查詢以 **`Ref: `[已去敏]`** 合併補入 `A6`（`4263041`）免 `HK$75` 運費；於天貓加購 3M 魔術貼（建議省錢選 `5×10cm` 或 `2.5×10cm` 皆足夠固定 `B42`）。

### [2026-12-29 21:24] B42b（3M 防水子母扣）已購寫入 BOM＋草擬 e絡盟併單 Email — Antigravity — DONE
- **BOM 更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - 於 `盒B_物料清單` 第 57 列（`B21b` 之後、`B28` 已取消項之前）新增 **`B42b`**（`盒B-防水`、`3M 強力背膠魔術貼（防水子母扣）`、天貓 `3m网威专卖店`、`skuId: 5339598576012`、實價 **`¥14.00`**［優惠前 `¥15.00`］、狀態 **`已購買`**，附 24 小時靜置固化提示與完整連結）。
  - 同步將 `總覽摘要` 第 14–23 列（共 30 格公式）及 `盒B_物料清單` `合計` 列（第 64 列）範圍由 `$5:$62` 延伸至 `$5:$63`。
- **驗證結果**：重讀核對 0 格 `#REF!`；`總覽摘要` **56 格公式**完整；**`Human review` 100% 保留**（`淘寶下單清單` K 欄 55 格、`盒A_物料清單` N 欄 9 格、`盒B_物料清單` N 欄 48 格）。
- **下一步**：寄出 e絡盟併單 Email（`Ref: `[已去敏]` 補入 `4263041` `SC1154` `HK$98.60`）以省 `HK$75` 運費；待淘寶餘下 `B4 DS3231` 等分單結帳後進入收貨與正式韌體階段。

### [2026-12-29 21:50] B18 替換為 JD9 單迴路實拍指示燈（BOM + 3D 底部雙孔並排對位） — Antigravity — DONE
- **BOM 更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：`B18`（`盒B_物料清單` 第 23 列）替換無貨舊店，改為家锐低压五金工具店 `JD9`（`18×84.4×68mm`、`AC/DC 24V` 紅色 ×1 ＋ `AC/DC 12V` 綠色 ×1、`¥6.50 × 2 = ¥13.00`，大陸段免運，註明 `1(+)` 左下 / `2(−)` 右下雙孔並排）；**100% 保留所有 `Human review` 儲存格**（55 / 9 / 48）。
- **貼圖與 3D/導覽同步（`backups/raw_part_textures/manifest.json`（本地備份）、[`scripts/render_3d_tab.py`](./scripts/render_3d_tab.py)、[`scripts/render_guide_tab.py`](./scripts/render_guide_tab.py)、[`scripts/test_threejs_3d.py`](./scripts/test_threejs_3d.py)）**：
  - 依實拍圖去背裁切並去除牌子字樣與底部標註線，產出高清無品牌 `din_ind_24v_jd9.jpg`（`AC/DC 24V` 紅燈）與 `din_ind_12v_jd9.jpg`（`AC/DC 12V` 綠燈）。
  - 將 `led_ind_24v` / `led_ind_12v` 之 `PIN_UV_MAP` 與 `PIN_3D_OFFSETS` 由上下改為 **`JD9` 底部雙孔並排**（`POS 1+`: `u=0.288, v=0.853`、`NEG 2−`: `u=0.720, v=0.852`），更新 `W73/W03/W18/W19` 為底部直進／直出正交走線，並同步更新 Tab 5 導覽提示與 `test_threejs_3d.py` Check 7 斷言。
- **驗證結果**：`pack_part_textures.py` 33/33（`656,339 B`）、`run_full_audit.py` **7/7 ALL PASS**、`test_browser_e2e.py`（沙盒外）**6/6 ALL PASS**（真實 Chrome，Console / JS / 貼圖 0 錯誤，Tab 5 啟動 `164ms`）；已透過 `read_file` 實看 `_e2e_zone1_din.png` 與 `_e2e_tab2_3d_wago.png` 確認底部雙孔像素級對位無誤。
- **下一步**：寄出 e絡盟 `A6` 併單 Email，並完成淘寶 `B18`（紅 24V ＋ 綠 12V）及 `B4 DS3231` 分單結帳。

### [2026-12-29 23:08] 全面同步「淘寶下單清單」與「盒B_物料清單」實單核對結果 — Antigravity — DONE
- **BOM 跨表同步（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：
  - 補齊 `淘寶下單清單` 之前未同步之 6 項（有效 **57 項**，`合計` 列移至第 62 列 `=SUM(H5:H61)`）：
    - `B4`（DS3231）：`¥15.04`（`贝科姆旗舰店`，**不帶電池**，自備 CR2032）→ **`購物車待結帳`**。
    - `B18`（JD9）：`¥6.50 × 2 = ¥13.00`（註明與待付款 #45 `VANEAIMS ¥10.04` 二選一）→ **`重複二選一`**。
    - `B21b`（6.3mm 母插簧＋護套）：`¥9.60`（Order `[已去敏]`）→ **`待付款`**。
    - `B42b`（3M 魔術貼）：新增列，實測規格 `黑色【宽2.5厘米*长10厘米10片勾面+10片毛面】`、`¥14.00`（Order `[已去敏]`）→ **`待付款`**。
    - `B41c`（防水線號貼）：更新為待付款實付 **`¥6.80`**（Order `[已去敏]`）。
    - `B32a`（黑色尼龍扎帶）：待付款與購物車均無 → **`漏單待補買`**。
- **驗證結果**：重讀確認 **0 格 `#REF!`**；**`Human review` 100% 保留**（`淘寶下單清單` 55、`盒A_物料清單` 9、`盒B_物料清單` 48）。
- **下一步**：完成淘寶待付款結帳（含 `B4`、`B32a` 確認）與 e絡盟 `A6` 併單 Email，收貨後進入正式控制韌體開發。

### [2026-12-29 23:48] 淘寶 57 項實付單價與「已付款待發貨」全面寫回 BOM — Antigravity — DONE
- **背景**：使用者取消了最後一次瀏覽器覆核（可能自行完成處理），改以 23:14 實時查核紀錄為基準全面寫回 `proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護）。
- **BOM 更新（跨 3 張分頁全同步，100% 保留 `Human review`）**：
  - **`55 / 57` 項**標記為 **`已付款待發貨`**（綠底），同步寫入 11 項實付單價差異（`A1` ¥391、`A2` ¥38.5、`A7` ¥119.9、`B1` ¥35.8、`B5a` ¥18、`B19c` ¥3.3、`B24` ¥7、`B33` ¥15、`B38a` ¥40.75、`B40` ¥26.55、`B42b` ¥15）及 `B4`/`B18`/`B21b`/`B32a`/`B41c`/`B42b` 正式訂單編號。
  - **`B14`（`DDR-15G-5`）** 與 **`B6`（`pH 測試模組 + BNC 探頭`）** 暫標 **`待覆核實單`**（黃底），提醒收貨前確認賣家發貨為 **`DDR-15G-5`** 及 `极客创享` 已在待發貨（故待發貨預期為 53 筆訂單／59 行商品）。
  - 提示 **25 筆重複「待付款」舊單切勿再付**。
- **驗證結果**：`淘寶下單清單` 57 項、`盒A+B` 57 項全數同步；**0 格 `#REF!`**；**`Human review` 100% 保留**（55 / 9 / 48）。
- **下一步**：① 收貨前核實 `B14` = **`DDR-15G-5`** 與 **`B6 pH`**；② 處理 e絡盟 `A6`（`SC1154`）併單 Email 與香港 `B35`（ORP/KCl 校準液）；③ 淘寶到貨後啟動正式控制韌體邏輯調整。

### [2026-12-29 23:51] 淘寶最終覆核結案：57 / 57 項全齊（53 筆待發貨 / 59 行商品 / 0 重複） — Antigravity — DONE
- **最終唯讀核實結果（`buyertrade.taobao.com`）**：
  - **`待發貨` 總計**：**`53` 筆訂單（`53` 間獨立店舖，`0` 重複）｜`59` 行商品**，全數正確。
  - **`B14`（`DDR-15G-5`）**：✅ **`[已去敏]`**（`明纬科瑞专卖店`、`DDR-15G-5 |9~36V转5V`、`¥99.00` 免運）；舊 `DDR-15G-12` 不在待發貨（僅未付於待付款，切勿付款）。
  - **`B6`（`pH 測試模組＋可充探頭`）**：✅ **`[已去敏]`**（`极客创享`、`¥53.00 + 運 ¥2.50 = ¥55.50`）。
- **BOM 更新（`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護））**：`B14` 與 `B6` 已轉為綠底 **`已付款待發貨`**，**57 / 57 項淘寶物料全數核實齊全**；**100% 保留 `Human review`**（55 / 9 / 48）。
- **下一步**：① 跟進 e絡盟 `A6`（`SC1154` `4263041`）併單 Email 與香港 `B35`（ORP/KCl 校準液）；② 到貨後同步啟動正式控制韌體邏輯調整。

### [2026-12-30 00:18] HTML 新增「採購清單 (BOM)」分頁（Tab 1 前、全港幣、連結防失效、私隱保護） — Antigravity — DONE
- **已新增／修改**：
  - [`scripts/render_bom_tab.py`](./scripts/render_bom_tab.py)：建置時以 `openpyxl(data_only=False)` 自動讀取 `proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護）（僅讀 `cell.value`，避開 `盒A_物料清單` 舊錯位 `hyperlink.target`），排除已取消項目與 `Human review` 欄；全表一律以 **`HK$`** 計價（`1 CNY = 1.09 HKD`，總計 **`HK$4,241.89`**＝盒 A `HK$1,970.89`＋盒 B `HK$2,021.00`＋集運預留 `HK$250.00`，距 `HK$5,000` 門檻餘 **`HK$758.11`**）；內建每項「備用搜尋詞」＋ **`📋 複製搜尋詞`** 防連結失效按鈕、訂單號預設隱藏切換（`#bomToggleOrders`）、即時搜尋與盒別／渠道／狀態篩選、本機到貨勾選進度（`localStorage` + 成對匯出／匯入 JSON）與捲動固定表頭（sticky `thead`）。
  - [`scripts/render_schematic.py`](./scripts/render_schematic.py)：將 `🛒 採購清單 (BOM)` 置於最左邊（Tab 1 `2D 工程原理圖` 之前），保留原 Tab 1–5 編號不變且預設仍開啟 **2D 工程原理圖**；切至 BOM 時自動滿版全寬隱藏右側欄。
  - [`scripts/test_html_schematic.py`](./scripts/test_html_schematic.py)：Check 6 加嚴檢查零外部 `<img>`/`<link>`，新增 **Check 8**（Excel ↔ HTML 筆數與港幣總額一致性、0 已取消／`Human review`／`¥`／`#REF!`、外連 `target="_blank" rel="noopener noreferrer"`、分頁順序）。
  - [`scripts/test_threejs_3d.py`](./scripts/test_threejs_3d.py)：Check 7 將既有「無品牌名」規則精確限定於 Tab 1–5 接線區（保留 BOM 依 Q5 顯示店家／品牌型號），並維持 `stale_terms` 全頁嚴查（已同步清除 `B23` 備註過時 `50CM` 字樣）。
  - [`scripts/test_browser_e2e.py`](./scripts/test_browser_e2e.py)：新增 **1b. Tab 0 — 採購清單 (BOM)** 真實 Chrome 實測（64 項展開、全 `HK$`、訂單號遮蔽切換、零橫向溢位、搜尋重置、複製搜尋詞、到貨勾選持久化）及 `_e2e_tab0_bom_top.png` / `_e2e_tab0_bom_scrolled.png` 截圖。
- **驗證結果**：
  - `python scripts/run_full_audit.py`：**7/7 套件全數 PASS**（HTML `8/8`、`531,125 B`；Three.js 3D `8/8`；Wokwi `7/7`；ngspice `5/5`；self-test `12/12`；wiring `38/73`）。
  - `python scripts/test_browser_e2e.py`：**7/7 ALL PASS**（真實 Chrome，Console / JS / 離線資源 / 貼圖 0 錯誤與警告，Tab 5 即時啟動 `264ms`）；已透過 `read_file` 實看兩張截圖確認排版、全港幣金額、表頭 sticky 捲動固定與 `A5` 關鍵字清晰無誤。
- **下一步**：① 寄出 e絡盟 `A6`（`SC1154`）併單 Email、處理香港 `B35`（ORP/KCl）與 1 粒 `CR2032`；② 待淘寶收貨後使用新分頁勾選到貨並進入正式控制韌體邏輯調整。

### [2026-12-30] 整理全專案文件、公開去敏與 GitHub Pages 發布前就緒 — Antigravity — DONE
- **已封存過時草稿**：將 `TAOBAO_ORDER_CHECKLIST.md`、`Pearl_Tank_Taobao_Bookmarks.html`、`BOM_Audit_Report.md` 移至 `archive/procurement_20261226/`（保留未刪）。
- **隱私與版控設定（Public Repo）**：
  - [`.gitignore`](./.gitignore) 新增 `firmware/selftest/build/`、`~$*`、`proposal/*.docx`、`*.xlsx`、`archive/`。
  - [`scripts/render_bom_tab.py`](./scripts/render_bom_tab.py) 徹底移除 `order_ref`／`#bomToggleOrders`／`.bom-order-badge`，並自動匯出公開去敏 JSON 快照 [`hardware/bom_public_snapshot.json`](./hardware/bom_public_snapshot.json)（供無本地 Excel 之 Clone 重建）。
  - [`scripts/test_html_schematic.py`](./scripts/test_html_schematic.py)（Check 8）、[`scripts/test_browser_e2e.py`](./scripts/test_browser_e2e.py)（Check 1b）及 [`scripts/run_full_audit.py`](./scripts/run_full_audit.py) 加入公開去敏防洩漏與本機路徑脫敏檢查。
  - `PROGRESS.md` 已全面去敏所有淘寶 Order ID 與 e絡盟 Ref/PO。
- **GitHub Pages 與文件同步**：
  - 新增根目錄與 `docs/.nojekyll` 及入口跳轉頁 [`docs/index.html`](./docs/index.html)（相對路徑、零外部 CDN）。
  - 全面同步 [`README.md`](./README.md)、[`PROJECT_SPEC.md`](./PROJECT_SPEC.md)、[`DESIGN.md`](./DESIGN.md)、[`AGENTS.md`](./AGENTS.md)、[`proposal/08-decisions.md`](./proposal/08-decisions.md)（6 分頁、`38/73`、`300×300×170 mm`、33 張 WebP、最新採購狀態）。
- **驗證結果**：見隨後交付報告（`run_full_audit.py`、`test_browser_e2e.py`、`deploy-check.mjs` 與公開斷鏈／私隱掃描）。

### [2026-12-30 14:20] 雙向同步 ai-skills PR #12 ＋ 互動工程手冊現代化 UI/BOM 重設計 ＋ 雙語 README 發布 — Antigravity — DONE
- **ai-skills 雙向同步（`leowongteacher/ai-skills`）**：
  - 本機 `~/.gemini/config/skills/` 已補齊 GitHub 端缺少的 **14 個 skills**。
  - 開分支 `add-electronics-and-pages-skills` 發起 **PR #12**（推送新增之 `electronics-ssot-safety-qa`、`threejs-electronics-qa`、`offline-html-guide-qa` 及去敏更新之 `deploy-gh-pages`、`update-ai-skills`，同步註冊於 `README.md` 與 `AGENTS.md`，`validate_skills.py` **19/19 OK**）。
- **公開檔案二次私隱稽核**：
  - 掃描 `git ls-files` 全數 **81 個**追蹤檔，確認 0 訂單號／PO／Ref／token／私密檔案；並將 [`scripts/render_wokwi_tab.py`](./scripts/render_wokwi_tab.py) 內僅餘的一處本機使用者路徑改為 `%USERPROFILE%\.wokwi\bin\wokwi-cli.exe`。
- **互動工程手冊現代化 UI 與 BOM 排版（[`scripts/render_schematic.py`](./scripts/render_schematic.py)、[`scripts/render_3d_tab.py`](./scripts/render_3d_tab.py)、[`scripts/render_bom_tab.py`](./scripts/render_bom_tab.py)）**：
  - 頂部 Header 瘦身為精簡漸層單行導覽列；將「圖層篩選與縮放工具列」收歸僅於 **2D / 3D** 分頁顯示（切至 BOM / 安全 / Wokwi / 導覽自動隱藏並釋放全視窗高度）。
  - 升級現代潔淨工程風格（柔和層次陰影、膠囊式分頁切換列、改善右側解說與清單面板間距與輸入框聚焦質感）。
  - 重整 BOM 分頁：強化頂部 4 張預算儀表卡（彩色頂線、盒 A／B 雙欄分卡、預算百分比進度）、將 >64 字長採購備註折疊為原生 `<details>` 展開詳情（保留全文即時搜尋），提升掃讀效率。
- **雙語現代化 [`README.md`](./README.md)**：新增顯眼 GitHub Pages 線上互動網頁按鈕、狀態徽章、繁體中文與 English 雙語導覽及架構總覽。
- **驗證結果**：
  - `python scripts/run_full_audit.py`：**7/7 ALL PASS**（HTML `533,842 B`、0 警告）。
  - `python scripts/test_browser_e2e.py`：**7/7 ALL PASS**（0 Console / JS / 離線資源 / 貼圖警告；已實看 `_e2e_tab0_bom_top.png`、`_e2e_tab0_bom_scrolled.png`、`_e2e_tab1_2d.png`、`_e2e_tab2_3d_clean.png`、`_e2e_tab3_safety.png`、`_e2e_tab4_wokwi.png`）。
  - `node deploy-check.mjs`（`docs/`）：**PASS**（0 缺失／大小寫錯誤、0 絕對路徑、`assets/` 0.47 MB、`.nojekyll: true`）。
- **下一步**：① 跟進香港 e絡盟 `A6`（`SC1154`）併單與本地 `B35` 校準液／`CR2032`；② 待淘寶到貨後啟動 Phase 6 正式控制韌體與盒 A 開發。

### [2027-01-02 15:48] 修復 Tab 2 與 Tab 5 平板手指觸控操作 — Antigravity — DONE
- **問題根因**：Tab 2（[`scripts/render_3d_tab.py`](./scripts/render_3d_tab.py)）與 Tab 5（[`scripts/render_guide_tab.py`](./scripts/render_guide_tab.py)）原本僅實作桌面 CAD 滑鼠操作（右鍵旋轉／中鍵平移／滾輪縮放），且 Tab 2 缺少 `touch-action: none`，導致平板／iPad 手指觸控（`pointerType === "touch"`、`button === 0`）無法旋轉、縮放或平移。
- **修正內容**：
  - **CSS**：`.stage-3d`、`.stage-3d canvas`、`.callout-3d .c3d-head`、`.guide-stage-3d`、`.guide-stage-3d canvas` 補齊 `touch-action: none` 與 `user-select: none`（含 `-webkit-` 前綴）。
  - **觸控手勢（保留桌面滑鼠行為不變）**：單指拖曳＝旋轉、單指輕點＝選取零件／端子錨點／電線、雙指捏合／移動＝縮放與平移，並補上 `pointercancel` 清理、`try/catch` 保護 `setPointerCapture`（避免 Safari / 多指切換拋出 `NotFoundError`）及防誤觸 guard；更新兩分頁 HUD 操作提示文案。
- **驗證結果**：
  - `python scripts/run_full_audit.py`：**7/7 ALL PASS**（HTML `541,246 B`）。
  - `python scripts/test_browser_e2e.py`（真實 Chrome）：**7/7 ALL PASS**（0 Console / JS / 離線資源 / 貼圖警告）。
  - 真實 Chrome 觸控手勢實測（`1024×768`）：Tab 2 與 Tab 5 均確認 `touch-action: none`、單指拖曳與雙指捏合均改變畫面像素，且 `EXCEPTIONS: []`、`CONSOLE_ERRORS: []`。
- **下一步**：① 於實體平板／iPad 開啟 [GitHub Pages](https://leowongteacher.github.io/pearltank-iot-system/) 實機確認手感；② 待淘寶到貨後啟動 Phase 6 正式控制韌體與盒 A 開發。

### [2027-01-02 16:26] 全 6 分頁三尺寸 RWD（電腦／平板／手機）＋ 2D 觸控手勢升級 — Antigravity — DONE
- **跨裝置 RWD 斷點完整覆蓋（電腦 `≥1440px`、平板 `≤1120px`、手機 `≤640px`）**：
  - [`scripts/render_schematic.py`](./scripts/render_schematic.py)：修復 CSS 媒體查詢級聯順序（消除手機 2D 卡片底部多餘留白）；手機版頂部 `.view-tabs` 與 `.toolbar` 改為單行橫向滑動並於切頁時自動將目前分頁置中捲入；補齊 **Tab 1（2D 原理圖）單指拖曳平移＋雙指捏合縮放** 及 `touch-action: none`。
  - [`scripts/render_3d_tab.py`](./scripts/render_3d_tab.py) 與 [`scripts/render_guide_tab.py`](./scripts/render_guide_tab.py)：手機版 3D 浮動按鈕組與 13 步導覽條改為橫向可滑動精簡條；`resize()`／`gResize()` 於直向窄螢幕（`aspect < 1`）自動微調 FOV，使 5 區 3D 裝箱圖於 `390×844` 直向手機完整入鏡不裁切。
  - [`scripts/render_bom_tab.py`](./scripts/render_bom_tab.py)：手機版 KPI 預算卡改為單欄、篩選膠囊橫向滑動、`≤1360px` 表格鎖定 `min-width: 1320px` 橫向捲動，徹底解決平板第 5 欄文字遭壓縮重疊問題。
  - [`scripts/render_safety_tab.py`](./scripts/render_safety_tab.py) 與 [`scripts/render_wokwi_tab.py`](./scripts/render_wokwi_tab.py)：補齊平板／手機內距、表格橫向捲動、Wokwi 畫布高度與滑桿全寬適配。
- **驗證結果**：
  - `python scripts/run_full_audit.py`：**7/7 ALL PASS**（HTML `552,526 B`）。
  - `python scripts/test_browser_e2e.py`（真實 Chrome）：**7/7 ALL PASS**（0 Console / JS / 貼圖錯誤）。
  - 三尺寸實機 Chrome 檢查（`1920×1080` / `768×1024` / `390×844` × 6 分頁）：**18/18 零水平溢位（`overflowX: false`）**、手機 2D 觸控平移與捏合縮放 PASS、`EXCEPTIONS: []`、`CONSOLE_ERRORS: []`，並已實看電腦／平板／手機截圖確認無裁切重疊。
- **下一步**：① 經使用者確認後 `git commit & push` 至 GitHub Pages；② 待淘寶到貨後啟動 Phase 6 正式控制韌體與盒 A 開發。

### [2027-01-02 17:00] 新手導覽、主分頁層級提升、2D 原理圖防重疊與手機卡片化大改版 — Antigravity — DONE
- **依使用者實機截圖與回饋全面修復 6 大 UX／排版問題**：
  1. **主分頁置頂顯眼化**（[`scripts/render_schematic.py`](./scripts/render_schematic.py)）：將 `.view-tabs` 由卡片內移至 `<header>` 正下方獨立 `<nav class="primary-nav">`（置於 `#mainToolbar` 之上），加入 **1–6 步驟編號圓章**與高亮當前分頁，解決使用者先看到圖層按鈕而找不到分頁的問題。
  2. **新手友善 6 步導覽條**（[`scripts/render_schematic.py`](./scripts/render_schematic.py)）：新增可收合（記憶於 `localStorage`）的「👋 第一次使用？照著 1 → 6 順序看最快上手」導覽列，清楚標示每個分頁用途與「由第 1 步開始 →」按鈕；收合後右上角出現 `？新手導覽` 可隨時重開。
  3. **2D SVG 文字重疊清零**（[`scripts/render_schematic.py`](./scripts/render_schematic.py)）：`DS18B20`（及含底部徽章元件）副標題改為單行截斷（懸停顯示完整型號），徹底消除 `內置 4.7kΩ 上拉` 重疊；`WAGO 221`／`CMK420` 匯流排移除蓋在文字中央的接點圓點並加白色光暈描邊；`2:1 電阻分壓器` 底部紅字加上白色描邊光暈避免垂直 `GND` 線穿字。
  4. **BOM 清單消除空白並於手機／直向平板改為卡片排版**（[`scripts/render_bom_tab.py`](./scripts/render_bom_tab.py)）：`≤768px` 將 11 欄表格轉為緊湊卡片網格（零水平捲動、零空白拉高），折疊備註改為單行省略。
  5. **安全核對分頁零溢出**（[`scripts/render_safety_tab.py`](./scripts/render_safety_tab.py)）：移除 `.safety-card` 的 `overflow-x: auto`，改為僅包裹 `<table class="safety-table">` 的 `.safety-table-wrap`，使標題、內文與紅色警告框在手機 100% 寬度內正常換行不裁切。
  6. **Wokwi 分頁文字精簡清爽化**（[`scripts/render_wokwi_tab.py`](./scripts/render_wokwi_tab.py)）：精簡頂列、畫布提示、右側重點清單（5 項快覽）與 8 步測試描述，並將長 Windows CLI 指令收折為可展開 `<details>`。
- **驗證結果**：
  - `python scripts/run_full_audit.py`：**7/7 ALL PASS**（HTML `565,939 B`）。
  - `python scripts/test_browser_e2e.py`（真實 Chrome）：**7/7 ALL PASS**（0 Console / JS / 貼圖錯誤；實看 `_e2e_tab1_2d.png`、`_e2e_tab4_wokwi.png`）。
  - 三尺寸實機 Chrome 檢查（`1920×1080` / `768×1024` / `390×844` × 6 分頁）：**18/18 零水平溢位（`overflowX: false`）**、手機 2D 觸控平移與捏合縮放 PASS、`EXCEPTIONS: []`、`CONSOLE_ERRORS: []`，實看 `mobile_bom.png`、`mobile_2d.png`、`tablet_bom.png` 確認排版整齊清晰。
- **下一步**：① 待使用者確認後 `git commit & push` 至 GitHub Pages（`leowongteacher.github.io` 需 push 後才會更新為新版）；② 待淘寶到貨後啟動 Phase 6 正式控制韌體與盒 A 開發。

### [2027-01-02 17:32] 修復 Tab 6 手機版重疊／觸控熱區＋新增全 6 分頁 Spotlight Tour 聚光燈導覽 — Antigravity — DONE
- **Tab 6（Wokwi 模擬測試）手機版修復**（[`scripts/render_wokwi_tab.py`](./scripts/render_wokwi_tab.py)）：
  - 於 `@media (max-width: 1120px)` 重設 `.side-wokwi-panel { flex: 0 0 auto; height: auto; overflow: visible; }` 與 `.side-wokwi-panel .wk-guide-body { max-height: none; overflow-y: visible; }`，徹底消除 `<footer>` 疊加在「建議測試步驟」標題上的問題與手機巢狀捲動（Nested Scroll）。
  - 放大手機版觸控熱區（Touch Target）：`.wk-mini-btn`（`找按鈕` / `▶ 示範`）提升至 `min-height: 42px`、`checkbox` 放大至 `22×22px`、`.wk-toggle` 提升至 `min-height: 40px`、加大步驟卡片與按鈕間距。
- **全 6 分頁 Spotlight Tour 聚光燈導覽**（新增 [`scripts/render_tour.py`](./scripts/render_tour.py) 並整合至 [`scripts/render_schematic.py`](./scripts/render_schematic.py)）：
  - 零外部相依、100% 離線可用；提供 **半透明遮罩＋目標鏤空發光脈動框＋浮動步驟氣泡卡（`1/3`、`← 上一步`、`下一步 →`、`略過導覽 ✕`）**，覆蓋全部 6 個分頁（每頁 3–4 步），並支援鍵盤 `←/→/Esc` 與 `localStorage` 記憶已看狀態。
  - 頂部主導覽列新增常駐 **`？本頁導覽`**（未讀分頁顯示提示圓點），點擊即啟動當頁教學；新手導覽條亦新增 **`✨ 高亮教我點撳`** 按鈕。
  - 實測修正 `scrollIntoView` 平滑捲動造成高亮框飄移問題（改為 `behavior: "auto"` + `requestAnimationFrame` 即時鎖位），並將範例搜尋詞 `明緯` 去牌子化改為型號 `GST25B12` 以通過 `test_threejs_3d.py` Check 7。
- **驗證結果**：
  - `python scripts/run_full_audit.py`：**7/7 ALL PASS**（HTML `582,061 B`）。
  - `python scripts/test_browser_e2e.py`（真實 Chrome）：**7/7 ALL PASS**（Console / JS / 貼圖 0 錯誤）。
  - 手機 `390×844` 實機 Chrome 檢查（`verify_tab6_and_tour.py`）：`btnHeight: 42px`、`footerOverlapsPanel: false`（`panelBottom: 812`, `footerTop: 820`）、`scrollWidth: 390 === innerWidth: 390`；實看 `mobile_wokwi_steps.png`、`mobile_wokwi_tour.png`、`mobile_2d_tour.png` 確認排版整齊且聚光燈框精準對位。
- **下一步**：已依使用者指示 `git commit & push` 至 GitHub Pages；待淘寶到貨後啟動 Phase 6 正式控制韌體與盒 A 開發。

### [2027-01-02 18:13] 新增學生版到貨點收與空載試電手冊 ＋ 確認 RCD 批准 — Antigravity — DONE
- **已確認事項**：5 樓走廊插座已確認具 **`30 mA RCD`**，**副校長已批准**使用。
- **新增文件**：[`docs/POST_ARRIVAL_CHECKLIST.md`](./docs/POST_ARRIVAL_CHECKLIST.md)（第一部分為可打印打剔之開箱核對＋未插 ESP32 試電紀錄表；第二部分以香港中學生閱讀程度、編號清單說明萬用表 Beep 檔 / DCV 檔用法及每項安全測試原因，零重複精簡排版）。
- **下一步**：待淘寶到貨後依該手冊進行開箱核對與空載試電，完成後啟動 Phase 6 正式控制韌體開發；如需發布 `docs/POST_ARRIVAL_CHECKLIST.md` 至遠端，請明確指示再執行 `git commit & push`。

### [2027-01-02 18:35] 重設計互動網頁 Tab 4（合併打剔表＋預設收合「方法與原因」） — Antigravity — DONE
- **核心改動**：
  - [`scripts/render_safety_tab.py`](./scripts/render_safety_tab.py)：不新增第 7 個分頁，改為全寬專注排版（`.workspace.tab-safety` 隱藏無關 2D/3D 右側欄）。
    - 頂部狀態列顯示 **`✓ 30 mA RCD 已確認`**、**`✓ 副校已批准`**、**`進度 X / 14 已通過`**，以及成對的 **`匯出紀錄 JSON` / `匯入紀錄` / `重設`**（支援 `localStorage` 自動儲存）。
    - 將「開箱點收（7 項）」與「未插 ESP32 空載試電（7 步，含實測數值輸入格）」合併為單一清爽互動核對清單；所有 **14 項「？方法與原因」**、**萬用表 2 檔位 30 秒入門** 及 **進階工程參考表（電阻保護表＋38/38 四層驗證架構）** 共 **17 個 `<details>` 全部預設關閉**，有需要才展開。
    - 底部保留精簡 **`前往 Tab 5 互動施工導覽 →`** 按鈕（`#btnJumpGuideFromSafety`）。
    - 移除品牌名稱 `Waveshare` 以符合 `test_threejs_3d.py` Check 7 規範，並維持自然香港繁中用詞（零禁用詞）。
  - [`scripts/render_schematic.py`](./scripts/render_schematic.py)：匯入並掛載 `SAFETY_TAB_JS`、切換分頁時 toggle `.tab-safety`、更新 Tab 4 頂列副標題文案。
  - [`scripts/render_tour.py`](./scripts/render_tour.py)：更新 Tab 4 Spotlight Tour 3 步導覽 selector 對齊新排版。
- **驗證結果**：
  - `python scripts/run_full_audit.py`：**7/7 ALL PASS**（`docs/interactive-wiring-guide.html` `617,413 B`）。
  - `python scripts/test_browser_e2e.py`（真實 Chrome）：**7/7 ALL PASS**（Console / JS / 貼圖 0 錯誤）。
  - 三尺寸 RWD & 互動實測（`1440×900` / `768×1024` / `390×844`）：預設 `openDetails: 0/17`、`sideDisp: "none"`、全尺寸 `overflowX: false`（手機 `390/390`）、觸控按鈕 `38–40px`、勾選＋實測輸入即時寫入 `localStorage`、Tab 4 Spotlight Tour 3 步對位無越界；已以 `read_file` 實看 6 張桌面與手機截圖確認排版清晰整齊。
- **下一步**：① 經使用者確認後執行 `git commit & push`（一併發布新版 `docs/interactive-wiring-guide.html` 與 `docs/POST_ARRIVAL_CHECKLIST.md` 至 GitHub Pages）；② 待淘寶到貨後啟動 Phase 6 正式控制韌體與盒 A 開發。

### [2027-01-02 19:03] Tab 4 專業書面語氣、對齊、去重、跳轉置頂與記憶修復 — Antigravity — DONE
- **依使用者手機實測回饋完成 8 項修訂**：
  1. [`scripts/render_safety_tab.py`](./scripts/render_safety_tab.py) 與 [`scripts/render_tour.py`](./scripts/render_tour.py)：全面改為專業教師書面繁中（面向學生，零口語）。
  2. 移除按鈕多餘問號：`？方法與原因` → **`方法與原因 ▾`**。
  3. 修正編號清單對齊：`.sf-item-row` 改用 3 欄 `grid`（checkbox / 編號圓章 / 內文），各行編號與標題第一行精準對齊。
  4. 收窄上方面板空隙：標題獨立一行並於右上顯示 `已自動儲存（HH:MM）`，下方膠囊與按鈕改為緊湊並排。
  5. 移除「`✓ 副校已批准`」徽章，保留 **`✓ 30 mA RCD 已確認`** 與 **`進度 X / 14 已通過`** 並排。
  6. 刪去與上方清單重複的 `#sfAdvResistors`（電阻與被動保護零件總表），保留不重複的 `#sfAdvLayers`（38/38 四層驗證架構）。
  7. [`scripts/render_schematic.py`](./scripts/render_schematic.py)：`switchViewTab` 加入目標容器 `scrollTop = 0` 與 `window.scrollTo(0, 0)`，確保由 Tab 4 跳至 Tab 5 必定回到頁首。
  8. 強化跨重開記憶：`switchViewTab` 記憶並還原最後分頁（`pearl_tank_last_tab_v1`），Tab 4 補上 `pagehide` / `visibilitychange` / `pageshow` 保底同步 `localStorage`。
- **驗證結果**：`run_full_audit.py` **7/7 ALL PASS**（HTML `615,004 B`）、`test_browser_e2e.py` **7/7 ALL PASS**、`verify_tab4_polish.py` 真實 Chrome `Page.reload` 確認自動回到 Tab 4 且保留 `2 / 14`＋實測電壓、跳 Tab 5 `scrollTop: 0`、手機 `390/390` 零溢位；已實看最新桌面與手機截圖確認整齊美觀。
- **下一步**：待使用者確認後執行 `git commit & push` 更新 GitHub Pages。
