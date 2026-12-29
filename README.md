# 淡水珍珠養殖缸 IoT 系統（Pearl Tank）

香港「浸信會呂明才中學」淡水珍珠養殖缸水質監測、水泵安全控制與學生報到系統。  
本專案採用 **單一真相來源（`hardware/wiring.yaml`）＋ 確定性程式驗證** 工作流，**不使用 KiCad MCP**。

## 線上互動工程手冊（GitHub Pages）

- 入口頁：[docs/index.html](docs/index.html) → 自動跳轉至 [docs/interactive-wiring-guide.html](docs/interactive-wiring-guide.html)（**100% 離線相對路徑、零外部 CDN**）
- 內建 **6 個互動分頁**：
  - **Tab 0**：`🛒 採購清單 (BOM)` — 全港幣（`HK$`）公開去敏採購快照（64 項有效物料，總預算 `HK$4,241.89` 含集運預留，附防連結失效「複製搜尋詞」與本機收貨勾選備份）
  - **Tab 1（預設開啟）**：`2D 工程原理圖` — 38 元件 / 73 連線 CAD 級正交原理圖
  - **Tab 2**：`3D 立體裝箱圖` — `300×300×170 mm` 盒 B 混合模式裝箱圖（含 33 張實物去背 WebP 貼圖、`CMK420` 20 孔匯流排與故障動畫）
  - **Tab 3**：`安全與防呆指南` — 電氣隔離、分壓保護與 6 步萬用表上電 SOP
  - **Tab 4**：`離線 Wokwi 模擬器` — ESP32-S3 開機預設與 NO/NC 煙霧模擬
  - **Tab 5**：`13 步互動施工導覽` — DIN 導軌拆細裝箱教學、探頭乾區佈置與學校實景 3D

## 目前進度摘要（2026-12-30）

- **Phase 5（採購與發布準備）**：淘寶 **57 / 57** 項已付款待發貨；香港 e絡盟 **4 / 5** 項已下單（尚待跟進 `A6` 螢幕 PD 火牛併單、`B35` 校準液與 1 粒 `CR2032`）；公開文件與 GitHub Pages 靜態網站已整理完成。
- **Phase 6（正式控制韌體與盒 A）**：依計畫留待硬體到貨後啟動正式控制邏輯開發。

## 專案治理文件

- [AGENTS.md](AGENTS.md) — Workspace 自動載入規則、硬體紅線與強制驗證閘門
- [.agents/rules/project-safety.md](.agents/rules/project-safety.md) — 常駐安全邊界與機密保護規則
- [PROJECT_SPEC.md](PROJECT_SPEC.md) — 儲存庫擁有權、鎖定腳位表、變更／採購／裝箱流程與硬體契約
- [DESIGN.md](DESIGN.md) — 電氣隔離架構、SPICE 模型與工程圖視覺設計規格
- [PROGRESS.md](PROGRESS.md) — Master Phase 狀態表與近期 Session Handoff Log（公開去敏版）
- [docs/SAFETY_AUDIT_REPORT.md](docs/SAFETY_AUDIT_REPORT.md) — 自動生成之 7 項確定性安全雙重覆核報告
- [docs/DATASHEET_PINOUT_AUDIT.md](docs/DATASHEET_PINOUT_AUDIT.md) — 核心元件原廠規格書逐件腳位核對報告

## 目錄架構

| 目錄／檔案 | 用途 |
|---|---|
| [proposal/08-decisions.md](proposal/08-decisions.md) | 已鎖定重大法例、安全與硬體決策紀錄（校方 `.docx` 原稿僅留本地，已列入 `.gitignore`） |
| [proposal/attachments/](proposal/attachments/) | 公開保留最新修訂版接線圖 PNG（含內部價格與訂單紀錄之 `.xlsx` BOM 僅留本地，已列入 `.gitignore`） |
| [hardware/wiring.yaml](hardware/wiring.yaml) | ★ **工程單一真相來源**（38 元件 / 73 連線、引腳耐壓、接地域） |
| [hardware/bom_public_snapshot.json](hardware/bom_public_snapshot.json) | 由本地 Excel BOM 自動匯出之**公開去敏港幣 JSON 快照**（無訂單編號） |
| `hardware/datasheets/` | 供應商說明書、ORP Modbus 手冊、化學品 SDS 預留區 |
| `hardware/diagrams/` | 最新向量接線圖原檔預留位置 |
| `hardware/sim/` | 由 `run_spice_check.py` 自動產生的 SPICE 網表 |
| [scripts/](scripts/) | 自動化驗證、SPICE 驗算、2D/3D/BOM/導覽渲染與一源多出生成腳本 |
| [docs/](docs/) | GitHub Pages 靜態網站根目錄（`index.html`、`interactive-wiring-guide.html`、`.nojekyll`、貼圖與稽核報告，**勿手改自動生成 HTML**） |
| [firmware/hal/board_pins.h](firmware/hal/board_pins.h) | 自動生成的 ESP32-S3 腳位標頭檔（切勿手改） |
| `server/backend/`、`server/kiosk/` | 盒 A：Raspberry Pi 5 校內伺服器與 Kiosk 介面預留目錄 |
| [wokwi/](wokwi/) | 自動生成的 Wokwi 模擬配置與開機安全預設測試韌體 |

> **隱私與版控說明**：為保護校方文件與個人採購紀錄，`.gitignore` 已自動排除 `proposal/*.docx`、`*.xlsx`、`archive/`、`backups/` 及 `firmware/**/build/`。

## 防幻覺驗證與生成流程

修改 [hardware/wiring.yaml](hardware/wiring.yaml) 或 `scripts/` 後，請執行：

```powershell
# 1. 一鍵執行 7 項確定性覆核（規則驗證 / 12 項負向自測 / ngspice / 生成 / HTML / 3D / Wokwi）
python scripts/run_full_audit.py

# 2. 真實 Chrome 隔離式端對端實測（7/7：含 Tab 0 公開去敏 BOM、WebGL 3D、Wokwi 與 13 步導覽）
python scripts/test_browser_e2e.py

# 3. 編譯 ESP32-S3 自我測試韌體（產出 firmware/build/esp32s3.merged.bin 與 .elf）
python scripts/build_wokwi_firmware.py
```

## 待安裝選用工具（Windows）

若要執行原生 `ngspice` 與 `wokwi-cli` 模擬驗證：

- **ngspice（Scoop，推薦）**：
  ```powershell
  scoop bucket add extras
  scoop install ngspice
  ```
- **ngspice（手動下載）**：前往 https://sourceforge.net/projects/ngspice/files/ng-spice-rework/ 下載最新版 `*_64.7z`，解壓至 `C:\Spice64`（內含 `C:\Spice64\bin\ngspice_con.exe`，`run_spice_check.py` 會自動偵測）。
- **wokwi-cli**：可透過 PowerShell 安裝 `iwr https://wokwi.com/ci/install.ps1 -useb | iex`（需設定 `WOKWI_CLI_TOKEN`）。

未安裝 `ngspice` 時，`scripts/run_spice_check.py` 會自動以純 Python 解析式 MNA 求解器完成等效 DC 驗算並保留完整 `.cir` 網表。
