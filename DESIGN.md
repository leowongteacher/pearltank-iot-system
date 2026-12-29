# DESIGN.md — 系統架構與視覺設計規格書（Pearl Tank）

**專案對象**：香港浸信會呂明才中學 · 淡水珍珠養殖缸 IoT 系統（盒 B 控制箱與工程圖介面）  
**工程真相來源**：[`hardware/wiring.yaml`](./hardware/wiring.yaml)（rev `2026-12-29`）  
**交付格式**：單頁離線 [`docs/interactive-wiring-guide.html`](./docs/interactive-wiring-guide.html)（HTML + CSS + JS + 內聯 SVG，零外部 CDN）

---

## 1. 參考文件與真相來源分析

1. **`proposal/08-decisions.md`（已鎖定決策紀錄）**：涵蓋香港電氣安全（BS 1363 Class II、30 mA RCD）、教育局採購與個人資料私隱要求，為所有硬體與合規邊界之依據。
2. **`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護，已列入 `.gitignore`）**：定案物料清單，公開去敏快照見 [`hardware/bom_public_snapshot.json`](./hardware/bom_public_snapshot.json)。
3. **`proposal/attachments/Pearl_Tank_Wiring_Diagram_Updated_20261225.png`**：安全修訂版參考圖。
4. **`hardware/wiring.yaml`（SSOT）**：結構化記錄 **38 個元件**、引腳 `voltage`/`max_voltage`/`direction`/`gnd_domain`、**73 條連線**與驗證參數，驅動所有下游產物。
5. **使用者手繪工程原理圖**：提供 `docs/interactive-wiring-guide.html` 之「純白底紙、由左至右、分區不亂交叉」的版面與符號參考（但不引用已過時的 `DDR-15G-3.3` 與 5V 感測供電）。

---

## 2. 已決議的設計決策

| 主題 | 決策 | 理由 |
| :--- | :--- | :--- |
| **防幻覺工作流** | 採用 `wiring.yaml` → Python 規則驗證 → `ngspice` → 一源多出生成 → `wokwi-cli`（**不使用 KiCad MCP**） | 透過確定性程式驗證攔截 5V 倒灌、接錯 NO/NC、PSRAM 禁區與串聯指示燈等風險。 |
| **24V / 12V 電源分路** | 兩路獨立 SELV 火牛（`GST36B24-P1J` / `GST25B12-P1J`，Class II）各自經 `2A Fuse` 與**並聯**導軌指示燈 | 避免燈棒開關突波干擾感測；熔斷時指示燈立即熄滅且不造壓降。 |
| **3.3V 供電策略** | 取消 `DDR-15G-3.3`；所有 3.3V 模組由 `ESP32-S3` 板載 `3V3` 共地供電 | 天然與 `DDR-15G-5` 次級共地，並杜絕 I²C/UART 5V 倒灌燒毀 GPIO。 |
| **pH 類比保護** | `pH-4502C` `PO` → `10kΩ + 10kΩ` 2:1 分壓 → `ADS1115 AIN0`（韌體 × 2） | 確保最壞 5.0V 輸出亦壓至 `2.4988V`（≤ 3.3V），通過 `ngspice` 物理驗算。 |
| **水泵 Fail-Safe** | 單一 5V 2 路光耦繼電器：Ch1 補水泵必接 **`NO1`**、Ch2 循環泵必接 **`NC2`**，均並聯 `1N5408` | ESP32 當機或斷電時立即停補水防淹水，並維持循環保三角帆蚌溶氧。 |
| **箱體防冷凝** | `300×300×170 mm` IP65 ABS 透明門 + `M12×1.5`（牙長 7mm）透氣閥；取消門縫風扇與滅火貼 | 總發熱僅 2–3W 無需開孔散熱；避免非認證滅火裝置誤報火警。 |
| **互動接線圖改版** | 改採**手繪工程原理圖風格**（純白製圖紙、電氣符號、正交匯流排），取代擁擠裝箱投影 | 明顯降低視覺雜訊，令師生與電工能由左至右快速追蹤完整迴路。 |
| **離線與進度保存** | 單頁零 CDN、全相對路徑、`localStorage`＋成對 **匯出／匯入 JSON 進度** | 相容 `file://`、校內離線平板與 GitHub Pages 子路徑，避免誤清進度。 |

---

## 3. 電氣隔離域與硬體架構（38 元件 / 73 連線）

| 隔離域 ID | 電壓／性質 | 涵蓋範圍 | 隔離機制 |
| :--- | :--- | :--- | :--- |
| `gnd_24v_light` | 24V DC（獨立燈光） | `GST36B24-P1J`、`2A Fuse`、並聯指示燈（紅）、微動開關×2、緩啟動×2、35cm 防水燈棒×2（10W×2） | 獨立 SELV 迴路 |
| `gnd_12v_in` | 12V DC（主輸入／ORP） | `GST25B12-P1J`、`2A Fuse`、並聯指示燈（綠）、`DDR-15G-5` 輸入、`ORP` 電極電源 | `DDR-15G-5` 與隔離 RS485 |
| `gnd_logic` | 5V + 板載 3.3V 共地 | `DDR-15G-5` 次級、`ESP32-S3`、`ADS1115`、`DS3231`、`DS18B20`、`A02YYUW`、`TTL-RS485` 邏輯側、`pH-4502C`、`2:1 分壓`、`TDS`、繼電器線圈側 | `CMK420` 20 孔導軌匯流排＋`WAGO 221` 單點星形共地 |
| `gnd_pump1` | 12V DC（補水泵獨立） | 補水泵火牛、`LA38` 急停、繼電器 `COM1/NO1`、補水泵、`1N5408` | 光耦乾接點隔離 |
| `gnd_pump2` | 24V DC（循環泵獨立） | 循環泵火牛、繼電器 `COM2/NC2`、循環泵、`1N5408` | 光耦乾接點隔離 |
| `rs485_diff` | 差分訊號 A/B | `TTL-RS485` 隔離側 ↔ `ORP` 電極 A/B（9600 8N1） | 隔離模組 + 屏蔽雙絞線 |

---

## 4. 確定性驗證與 SPICE 物理模型

1. **圖論共地與耐壓驗證（`scripts/verify_wiring.py`）**：
   - 每條連線強制滿足 `source.voltage <= target.max_voltage`。
   - 每個獨立 `gnd_domain` 以 BFS 檢查所有 `gnd` 腳位於同一連通分量，並禁止任何連線跨接不同隔離域。
   - 內建 `--self-test` 驗證 **12 種人為故障注入**（5V 直灌 AIN0、`GPIO36`、串聯 24V 燈、補水接 `NC1`、循環接 `NO2`、ADS1115 斷地、過幼線徑、WAGO 爆孔、DDR 倒置、單孔多線、導軌超寬、非隔離 RS485）必須 **12/12** 全數攔截。
2. **原生 `ngspice` DC 驗算（`scripts/run_spice_check.py`）**：
   - 24V 迴路（`R_fuse=0.1Ω` / 熔斷 `10MΩ`）：正常 `23.8499 V` ∈ `[23.5, 24.0]`；熔斷 `0.0000 V` < `0.05`。
   - 12V 迴路（`R_fuse=0.1Ω` / 熔斷 `10MΩ`）：正常 `11.8998 V` ∈ `[11.7, 12.0]`；熔斷 `0.0000 V` < `0.05`。
   - pH 分壓（`V_ph=5.0V`, `R_top=10kΩ`, `R_bot=10kΩ`, `R_ads=10MΩ`）：`V(n_ain0) = 2.4988 V` ∈ `[2.48, 2.52]` 且嚴格 `≤ 3.3V`。

---

## 5. 互動式工程手冊（6 分頁）視覺與無障礙規範

- **6 分頁離線架構**（[`docs/index.html`](./docs/index.html) → [`docs/interactive-wiring-guide.html`](./docs/interactive-wiring-guide.html)，預設開啟 Tab 1 原理圖）：
  - **Tab 0 `🛒 採購清單 (BOM)`**：全港幣（`HK$`）公開去敏採購快照（64 項、不含訂單編號與 `Human review`）、一鍵「複製搜尋詞」防連結失效、即時篩選與本機收貨勾選（`localStorage` 鍵 `pearl_tank_bom_received_v1` + 成對 JSON 匯出／匯入）。
  - **Tab 1 `2D 工程原理圖`**：純白製圖紙 CAD 正交原理圖（`38` 元件 / `73` 連線）。
  - **Tab 2 `3D 立體裝箱圖`**：`Three.js` 混合模式實物貼圖（**33 張**去背 WebP、`CMK420` 20 孔雙排、銳利 90° Bishop-frame 走線與故障模擬）。
  - **Tab 3 `安全與防呆指南`**：隔離規則與 6 步萬用表上電 SOP。
  - **Tab 4 `離線 Wokwi 模擬器`**：開機預設與 NO/NC 煙霧測試。
  - **Tab 5 `13 步互動施工導覽`**：黃鋅 C45 導軌拆細裝箱教學、`B42` 外貼主缸右外壁與學校實景 3D。
- **製圖紙風格**：純白 `#ffffff` 底紙配淡點格線（`draftGrid`）、雙層外框（`#334155` / `#94a3b8`）與右下角正式標題欄（含 `REV`、箱體尺寸與 `wiring.yaml` SHA-256）。
- **字體系統**：統一使用 CSS 變數 `--font-display`、`--font-body`（統一繁中系統字型堆疊：`PingFang TC`, `Hiragino Sans CNS`, `Microsoft JhengHei UI`, `Microsoft JhengHei`, `Noto Sans CJK TC`, `system-ui`）及 `--font-mono`，**禁止**硬編碼舊字體名稱。
- **五大清楚分區（`viewBox="0 0 1560 900"`）**：
  1. 左上：24V 獨立燈光（含保險絲、並聯燈泡、微動開關符號）。
  2. 左中：12V 主電源與單一隔離 `DDR-15G-5`。
  3. 中間：`ESP32-S3 N16R8`（上接 `DS18B20`/`A02YYUW`，左接電源匯流排，右接繼電器/`RS485`，下接 `ADS1115`/`DS3231`）。
  4. 中下：類比水質前端（`pH-4502C` → `10k+10k` 分壓符號 → `AIN0`、`TDS` → `AIN1`）。
  5. 右側：光耦繼電器、`NO1` 補水泵（`LA38`＋`1N5408`）、`NC2` 循環泵（`1N5408`）及底部獨立通道直供 `12V ORP`。
- **互動與清單功能**：懸停／點擊零件或電線即高亮完整迴路（流動虛線）與中文解說面板；5 層分層篩選按鈕；縮放／全螢幕；可搜尋 W 表裝箱勾選清單（`localStorage` 鍵 `pearl_tank_boxB_checklist_v1` + 成對 JSON 匯出／匯入 + 重設確認）。
