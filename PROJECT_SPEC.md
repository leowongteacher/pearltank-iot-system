# PROJECT_SPEC.md — 本專案架構、命名慣例與硬體契約

> 本檔案定義 **淡水珍珠養殖缸 IoT 系統（Pearl Tank）** 的儲存庫擁有權、驗證與生成管線、隔離域命名、開發／採購／裝箱流程與不可變工程契約。自動載入操作與安全紅線見 [`AGENTS.md`](./AGENTS.md) 與 [`.agents/rules/project-safety.md`](./.agents/rules/project-safety.md)；設計細節見 [`DESIGN.md`](./DESIGN.md)；進度見 [`PROGRESS.md`](./PROGRESS.md)。

---

## 1. 儲存庫結構與擁有權對照表

| 路徑 | 角色 | 可變性 |
| :--- | :--- | :--- |
| `AGENTS.md` | Antigravity 自動載入規則、硬體紅線與強制驗證閘門（已整併原 `AGENT.md`） | 僅於使用者確認規則修訂時更新 |
| `.agents/rules/project-safety.md` | 常駐安全邊界與敏感檔案守護規則（`always_on`） | 僅於使用者確認規則修訂時更新 |
| `PROJECT_SPEC.md` | 專案架構、命名慣例、工作流程與不可變契約（本檔案，已整併原 `PROCESS.md`） | 隨架構／流程變更同步更新 |
| `DESIGN.md` | 電氣隔離、SPICE 模型與工程圖視覺設計規格 | 隨設計定案同步更新 |
| `PROGRESS.md` | Master Phase 狀態表與近期 Session Handoff Log（舊日誌封存於 `archive/`） | 每次重要實作結束時附加紀錄 |
| `README.md` | 專案總覽與相對路徑文件索引 | 隨主要功能／工具鏈更新 |
| `proposal/` | 校方正式建議書 `.docx`（本地保留、已列入 `.gitignore`）與公開之 [`08-decisions.md`](./proposal/08-decisions.md) | `.docx` 唯讀；決策紀錄審慎更新 |
| `proposal/attachments/` | 修訂版接線圖 PNG（公開）；內部 Excel BOM `Pearl_Tank_BOM_Updated_20261225.xlsx`（本地維護、已列入 `.gitignore`） | 正式呈交附件 |
| `hardware/wiring.yaml` | ★ **工程單一真相來源（SSOT）**（38 元件 / 73 連線） | **唯一合法硬體與接線修改入口** |
| `hardware/bom_public_snapshot.json` | 公開去敏全港幣 BOM JSON 快照（供無 Excel 之 GitHub Clone 重建與稽核） | **由 `render_bom_tab.py` 自本地 Excel 自動匯出** |
| `hardware/datasheets/` | 供應商說明書、ORP Modbus 手冊、化學品 SDS | 隨採購補齊 |
| `hardware/diagrams/` | 最新向量原檔預留區（`*.svg`） | 取得原檔後補放 |
| `hardware/sim/pearl_tank_dc_check.cir` | SPICE DC 驗算網表 | **由 `run_spice_check.py` 自動生成** |
| `scripts/` | 驗證、SPICE、渲染、一源多出與韌體編譯腳本 | 主要工具維護區 |
| `docs/index.html` | GitHub Pages 入口跳轉頁（導向 `interactive-wiring-guide.html`） | 靜態入口頁（全相對路徑） |
| `docs/interactive-wiring-guide.html` | 6 分頁離線單頁互動式工程手冊（含公開去敏港幣 BOM、2D/3D/安全/Wokwi/13 步導覽） | **由 `generate_all.py` 自動生成，禁止手改** |
| `docs/SAFETY_AUDIT_REPORT.md` | 自動化 7 項確定性覆核報告 | **由 `run_full_audit.py` 自動生成** |
| `firmware/hal/board_pins.h` | ESP32-S3 鎖定腳位與 PSRAM 編譯期保護標頭檔 | **由 `generate_all.py` 自動生成，禁止手改** |
| `firmware/selftest/selftest.ino` | ESP32-S3 開機安全預設與 I²C 自我測試韌體 | **由 `generate_all.py` 自動生成，禁止手改** |
| `firmware/build/`、`firmware/selftest/build/` | 編譯產物（已列入 `.gitignore`） | 由 `build_wokwi_firmware.py` 產生 |
| `wokwi/` | `diagram.json`、`wokwi.toml`、`test_scenario.yaml` | **由 `generate_all.py` 自動生成，禁止手改** |
| `server/backend/`、`server/kiosk/` | 盒 A Raspberry Pi 5 校內伺服器與顯示介面預留區 | 待開發 |
| `archive/` | 舊版 BOM、手繪原圖、過時採購草稿與舊進度日誌（已列入 `.gitignore`） | **嚴格唯讀歷史封存區，嚴禁引用作工程依據** |

---

## 2. 驗證、模擬與生成腳本管線（`scripts/`）

1. `scripts/verify_wiring.py` — 純 Python + PyYAML 確定性檢查器：禁用元件、耐壓與 3.3V 防倒灌、BFS 共地連通與電氣隔離、GPIO 衝突與 PSRAM 禁區、並聯指示燈、補水 `NO`／循環 `NC`、急停隔離、`1N5408` 續流方向、`pH 2:1` 分壓器、AWG 線徑載流、單孔容量、雙排空間預算、`DDR-15G-5` 上出下入與火牛負載，並提供 `--self-test` 12 項負向故障注入測試。
2. `scripts/run_spice_check.py` — 自動產出 `hardware/sim/pearl_tank_dc_check.cir` 並優先呼叫原生 `ngspice_con.EXE`（未安裝時退回等效 Python MNA 求解器），驗證正常／熔斷指示燈與 `pH 5.0V → AIN0` 分壓電壓。
3. `scripts/render_bom_tab.py` + `scripts/render_schematic.py` + `scripts/render_3d_tab.py` + `scripts/render_guide_tab.py` + `scripts/render_safety_tab.py` + `scripts/render_wokwi_tab.py` — 產出 **6 分頁**離線單頁 `docs/interactive-wiring-guide.html`（Tab 0 公開去敏港幣 BOM、2D CAD 原理圖、3D 混合模式裝箱圖、安全指南、離線 Wokwi 模擬器、13 步互動施工導覽與學校實景 3D）。
4. `scripts/test_html_schematic.py` — 確定性 HTML 2D 原理圖與 BOM 分頁測試套件（**8/8**，含零訂單編號公開去敏、Excel/快照一致性與全港幣核對）。
5. `scripts/test_threejs_3d.py` — 確定性 Three.js 3D 實體裝箱測試套件（**8/8**）：核對離線 `three.min.js`、**33 張**實物去背 WebP 貼圖、38/38 元件覆蓋、`DDR-15G-5` 極性方向、WAGO 一孔一線、`CMK420` 雙排與前端 JS 防呆規則。
6. `scripts/test_wokwi_diagram.py` — 嚴格 Wokwi `diagram.json` 自動驗證套件（7/7）。
7. `scripts/run_full_audit.py` — 一鍵執行上述全數 7 項確定性覆核並產出 `docs/SAFETY_AUDIT_REPORT.md`（自動脫敏本機使用者路徑）。
8. `scripts/test_browser_e2e.py` — 隔離式真實 Chrome CDP 自動化實測（**7/7**），驗證 Tab 0 公開去敏 BOM、0 Console／JS／貼圖錯誤並輸出截圖。
9. `scripts/generate_all.py` — 內建 `validate_wiring()` 守門閘；零錯誤後方計算 `wiring.yaml` SHA-256 並一鍵輸出 `docs/interactive-wiring-guide.html`、`firmware/hal/board_pins.h`、`firmware/selftest/selftest.ino`、`wokwi/*`（同時於本地 Excel 存在時更新 `hardware/bom_public_snapshot.json`）。
10. `scripts/build_wokwi_firmware.py` — 呼叫 `arduino-cli`（`esp32:esp32:esp32s3`）編譯並產出 `firmware/build/esp32s3.merged.bin` 與 `esp32s3.elf`。
11. `scripts/check_bom_links.py` — 歷史工具：唯讀核對本地 `Pearl_Tank_BOM_Updated_20261225.xlsx` 與 `hardware/wiring.yaml` 差異並檢測 `e.tb.cn` 短網址（舊版報告已封存至 `archive/procurement_20261226/`）。

---

## 3. 命名慣例、儲存鍵與已鎖定腳位表

- **線號命名**：`W01`–`W73`（每條線對應 `wiring.yaml` 內唯一 `id`、`layer`、`from`、`to`、`color_zh`、`color_hex`、`awg`、`notes`）。
- **接地域識別碼**：`gnd_24v_light`、`gnd_12v_in`、`gnd_logic`、`gnd_pump1`、`gnd_pump2`、`rs485_diff`（`is_ground_domain: false`）。
- **圖層識別碼**：`light_24v`、`power_12v`、`power_logic`、`pumps`、`signals`。
- **瀏覽器儲存鍵（`localStorage`）**：`pearl_tank_boxB_checklist_v1`（W 表裝箱勾選進度）與 `pearl_tank_bom_received_v1`（Tab 0 採購到貨勾選進度），兩者均成對提供 JSON 匯出／匯入。
- **已鎖定 ESP32-S3（`DevKitC-1 N16R8`）腳位表**：

| 功能 | ESP32-S3 腳位 | 對應模組腳位 | 電壓／保護 |
| :--- | :--- | :--- | :--- |
| I²C SDA | `GPIO8` | `ADS1115 (0x48)` / `DS3231 (0x68)` `SDA` | 3.3V（嚴格 `SDA↔SDA`） |
| I²C SCL | `GPIO9` | `ADS1115 (0x48)` / `DS3231 (0x68)` `SCL` | 3.3V（嚴格 `SCL↔SCL`） |
| 1-Wire | `GPIO13` | `DS18B20 DQ` | 3.3V（內置 4.7kΩ 上拉） |
| UART1 RX | `GPIO5` | `A02YYUW TX` | 3.3V（交叉接線） |
| UART1 TX | `GPIO6` | `A02YYUW RX` | 3.3V（交叉接線） |
| UART2 TX | `GPIO14` | `TTL-RS485 TXD` | 3.3V（自動流向免 DE/RE） |
| UART2 RX | `GPIO15` | `Waveshare TTL TO RS485 (C) RXD` | 3.3V（雙隔離藍板，實測無訊號先對調 TX/RX） |
| 補水泵控制 | `GPIO21` | `Relay IN1` | 觸點必接 **`NO1` 常開**（斷電停泵） |
| 循環泵控制 | `GPIO38` | `Relay IN2` | 觸點必接 **`NC2` 常閉**（斷電續轉） |
| 禁區腳位 | `GPIO35/36/37` | Octal PSRAM 佔用 | **嚴禁使用（含編譯期 `#error` 保護）** |

---

## 4. 不可變的硬體與合規契約

1. **盒 A**：Raspberry Pi 5（Argon ONE V3）+ 14 吋觸控螢幕 + 125 kHz USB 讀卡器（只讀 8 位公開 UID）+ 無線鍵鼠；所有 220V 火牛為香港正規代理 Class II（BS 1363），5 樓走廊插座確認具 30 mA RCD；伺服器與備份 SSD 全程置於校內。
2. **盒 B 箱體**：`300 × 300 × 170 mm` IP65 阻燃 ABS 透明門防水箱（連安裝底板）+ `M12×1.5`（牙長 7mm）IP68 防水透氣閥。
3. **電源與保護**：僅保留 1 顆明緯 `DDR-15G-5`（隔離型 12V→5V 3A 帶 OVP）；兩顆導軌指示燈並聯於 `2A Fuse` 輸出端與負極之間。
4. **類比保護**：`pH-4502C`（5V）`PO` 必經 `10kΩ + 10kΩ`（2:1 分壓，≤2.50V）再進 `ADS1115 AIN0`（韌體 × 2）；`TDS SEN0244`（0–2.3V）直入 `AIN1`。
5. **水泵安全預設**：12V 補水泵必接 `NO1`（可串 `LA38` 急停）；24V 主循環泵必接 `NC2`（嚴禁串 `LA38`）；兩台水泵兩端均反向並聯 `1N5408`。
6. **永久取消清單**：`DDR-15G-3.3`、淘寶導軌熱氣溶膠滅火裝置、門縫散熱風扇、`UKK 80A` 分線器。
7. **驗收閘門基準**：`run_full_audit.py` 7/7 PASS（`verify_wiring.py` 0 錯誤、`--self-test` 12/12、原生 `ngspice` 5/5、`test_html_schematic.py` 8/8、`test_threejs_3d.py` 8/8、`test_wokwi_diagram.py` 7/7）、`test_browser_e2e.py` 7/7 PASS、`wokwi-cli` Scenario 6/6 PASS。
8. **淘寶電源線規格鎖定（`B13`）**：明緯 **`GST25B12-P1J`（12V）** 與 **`GST36B24-P1J`（24V）** 皆為 Class II 兩孔 **IEC 320-C8** 輸入座，因此淘寶選購港版合規 **BS 1363 電源線** 時，尾端插頭須為 **IEC 320-C7（兩孔八字頭）**，並確認英規三腳插頭具 BS 1363 認證與內置保險絲（勿買錯 C13 三孔品字頭）。

---

## 5. 開發、採購、韌體與驗收流程（已整併原 `PROCESS.md`）

### 5.1 設計變更循環（SSOT）
1. 重大安全決策先記於 [`proposal/08-decisions.md`](./proposal/08-decisions.md)，再編輯 [`hardware/wiring.yaml`](./hardware/wiring.yaml)。
2. 執行 `python scripts/run_full_audit.py`（7/7 PASS）及涉及前端／`docs/` 時執行 `python scripts/test_browser_e2e.py`（7/7 PASS）。
3. 涉及 `selftest.ino` / `diagram.json` 時執行 `python scripts/build_wokwi_firmware.py` 與 `%USERPROFILE%\.wokwi\bin\wokwi-cli.exe wokwi --scenario test_scenario.yaml --timeout 15000`（煙霧測試）。

### 5.2 採購與校方審批閘門（目前階段）
- [x] 香港法例、教育局安全／採購及私隱合規審查完成
- [x] 定案本地 `proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`（已列入 `.gitignore`）、修訂接線圖 PNG 與公開快照 [`hardware/bom_public_snapshot.json`](./hardware/bom_public_snapshot.json)
- [x] **淘寶採購已結案（57 / 57 項已付款待發貨）**：含 `B4` `DS3231`、`B13` BS 1363 → C7 電源線、`B14` `DDR-15G-5`、`B18` `JD9` 指示燈、`B21b` 6.3mm 母插簧護套、`B23` 35cm 燈棒 `10W×2=20W`、`B25` `300×300×170mm` 箱體、`B36` `CMK420` 20 孔 GND 排、`B42b` 3M 子母扣。
- [x] **香港 e絡盟已下單（4 / 5 項）**：`A4` Pi 5 4GB、`A5` SC1149、`B11` `GST25B12-P1J`、`B12` `GST36B24-P1J`。
- [ ] **收尾小項**：跟進 **`A6`**（14 吋螢幕黑色 27W PD 火牛 `SC1154` 併單）、本地採購 **`B35`**（ORP 468mV / 3M KCl 校準液）與 1 粒 `CR2032` 鈕扣電池（全計劃總預算 `HK$4,241.89` 含集運預留，距 `HK$5,000` 門檻餘 `HK$758.11`）。
- [ ] 確認 5 樓走廊插座由註冊電工核實具 **30 mA RCD** 保護
- [ ] 取得校長書面批核及收貨後進入 Phase 6

### 5.3 正式控制韌體邏輯（延後至淘寶到貨後）
- **政策**：目前階段**不**展開正式控制業務邏輯開發，現有 `firmware/selftest/selftest.ino` 與 `wokwi-cli.exe` 僅作開機 Fail-Safe 與 GPIO／匯流排煙霧測試。
- **待淘寶到貨後**再決定並實作正式控制邏輯：感測器讀值濾波／校準、補水防抖與最大單次補水逾時保護、探頭斷線禁止自動補水、RS485 實機極性驗證與進階 Wokwi CI 劇本；並同步開發 `server/backend/` 與 `server/kiosk/`。

### 5.4 實機裝箱與上電驗收
1. 開啟 [`docs/interactive-wiring-guide.html`](./docs/interactive-wiring-guide.html)，依右側 **W 表裝箱勾選清單** 逐線施工並匯出 JSON 備份進度。
2. 確認所有進出箱體線材已做 **箱底 U 型滴水彎**（雙孔分束抗干擾）並貼上中文線號標籤。
3. **斷電萬用表檢核**：確認 `5V`／`3V3` 無短路、各接地域隔離正確、`1N5408` 續流二極管極性正確（白環陰極接 `+`）。
4. **空載通電測試**：不接水泵，確認 24V/12V 並聯指示燈亮起、拔保險絲即熄滅；量測 `DDR-15G-5` 輸出為 `5.0V`、ESP32 `3V3` 為 `3.3V`。
5. **模擬斷電測試**：切斷 ESP32 電源，確認 **補水泵立即停轉（`NO1`）**、**主循環泵維持運轉（`NC2`）**。
6. 連續 72 小時穩定運轉與校正測試（pH 4.00/6.86/9.18、EC 1413 µS/cm、ORP 468 mV）。
