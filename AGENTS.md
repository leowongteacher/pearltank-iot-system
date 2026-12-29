# AGENTS.md — Workspace Auto-Loaded Rules

本專案為 **香港浸信會呂明才中學 · 淡水珍珠養殖缸 IoT 系統（Pearl Tank）**。

## Always Follow
1. 嚴格遵守本檔規則與 [`.agents/rules/project-safety.md`](./.agents/rules/project-safety.md)（安全邊界、機密保護與危險指令確認規範）。
2. 查閱 [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) 了解儲存庫擁有權、腳本管線、鎖定腳位表、變更／採購／裝箱流程與不可變契約。
3. 查閱 [`DESIGN.md`](./DESIGN.md) 了解電氣隔離域、已決議設計決策、SPICE 模型與互動式工程接線圖規範。
4. 查閱 [`PROGRESS.md`](./PROGRESS.md) 追蹤目前階段與交接紀錄（歷史詳細紀錄見 `archive/PROGRESS_history_20261225.md`）。
5. 重大法例與校方安全決策見 [`proposal/08-decisions.md`](./proposal/08-decisions.md)。

## Core Safety & Hardware Red Lines（必須 / 禁止）
- **必須**以 [`hardware/wiring.yaml`](./hardware/wiring.yaml) 為唯一真相來源（SSOT）；**禁止**手改自動生成產物（`docs/interactive-wiring-guide.html`、`firmware/hal/board_pins.h`、`firmware/selftest/selftest.ino`、`wokwi/*`、`hardware/sim/*.cir`）。
- **禁止**加回已永久取消元件：`DDR-15G-3.3`、淘寶導軌熱氣溶膠滅火裝置、門縫散熱風扇、`UKK 80A` 分線器。
- **禁止**分配 ESP32-S3 PSRAM 佔用腳 `GPIO35`、`GPIO36`、`GPIO37`。
- **必須**將 `ADS1115`、`DS3231`（可選）、`DS18B20`、`A02YYUW`、`Waveshare TTL TO RS485 (C)` 隔離板一律接至 ESP32-S3 板載 `3V3` 共地供電，防 5V 倒灌。
- **必須**將 `pH-4502C` `PO` 輸出經 `10kΩ + 10kΩ`（2:1）分壓後再進入 `ADS1115 AIN0`（韌體讀數 × 2）。
- **必須**將 24V 與 12V 導軌 LED 指示燈**並聯**於 `2A Fuse` 輸出端與對應負極之間（正常亮、斷 Fuse 熄，**禁止**串聯）。
- **必須**維持水泵 Fail-Safe 預設：第 1 路（12V 自動補水泵）必接 **`NO1` 常開**（可串接 `LA38` 急停）；第 2 路（24V 主循環泵）必接 **`NC2` 常閉**（**禁止**串接 `LA38`）；兩台水泵兩端均須反向並聯 `1N5408` 續流二極管（陰極接 `+`、陽極接 `−`）。
- **必須**符合香港法例與私隱要求：所有 220V 火牛為香港正規代理 Class II（BS 1363）；淘寶港版合規 **BS 1363 電源線**須對應明緯 **`GST25B12-P1J`／`GST36B24-P1J`（IEC 320-C8 兩孔座 → 配 C7 八字尾插）**；伺服器與備份 SSD 全程置於校內受控設備。
- **禁止**在 `docs/interactive-wiring-guide.html` 引入任何外部 HTTP/HTTPS CDN、字型、圖片或追蹤碼（維持 100% 離線相對路徑）；**禁止**在專案文件寫死本機 `file:///c:/...`。
- **禁止**在無使用者明確要求前執行 `git push`、`rm -rf` 或修改／刪除 `archive/` 及 `proposal/*.docx`。
- **必須**在同一項驗證連續失敗兩次、缺少相依檔或需求矛盾時立即停止，記錄於 [`PROGRESS.md`](./PROGRESS.md) 並如實回報。

## Current Roadmap Boundary
- **現階段（採購收尾與公開發布）**：淘寶 **57 / 57** 項已付款待發貨、香港 e絡盟 **4 / 5** 項已下單（僅餘 **`A6`** 螢幕 PD 火牛併單、本地 **`B35`** ORP/KCl 校準液與 1 粒 `CR2032`）；公開文件與 GitHub Pages 靜態網站（`docs/`）已去敏整理。
- **延後階段（淘寶到貨後）**：**調整正式控制韌體邏輯**（狀態機、防抖、補水逾時保護、感測器斷線保護與進階 Wokwi CI 劇本）；目前 `firmware/selftest/selftest.ino` ＋ `wokwi-cli.exe` 僅作開機與 GPIO 煙霧測試。

## Mandatory Pre-Delivery Gate
任何涉及 `hardware/wiring.yaml`、`scripts/` 或 `firmware/` 的變更，交付前**必須**依序執行並全數 PASS：
```powershell
python scripts/verify_wiring.py
python scripts/verify_wiring.py --self-test
python scripts/run_spice_check.py
python scripts/generate_all.py
python scripts/test_html_schematic.py
python scripts/test_threejs_3d.py
python scripts/test_wokwi_diagram.py
python scripts/build_wokwi_firmware.py
```
或直接執行一鍵覆核腳本：
```powershell
python scripts/run_full_audit.py
```
**瀏覽器實測規則（Mandatory Real-Chrome Gate）**：任何涉及 `docs/`、`scripts/render_*.py` 或前端 2D/3D/Wokwi 互動畫面的變更，交付前**必須**執行以下任一（優先使用隔離式自動化腳本以免與 IDE `F5`／`9222` 埠衝突）：
```powershell
python scripts/test_browser_e2e.py
```
（使用獨立暫存設定檔與 OS 動態分配空閒埠啟動真實 Chrome，確認 Console 0 錯誤、WebGL 3D／WAGO 分孔／故障動畫與 Wokwi 畫布互動，並輸出截圖至 `backups/raw_part_textures/_e2e_*.png` 供 `read_file` 實看覆核；日常檢視 HTML 請直接雙擊檔案或使用官方 Live Preview，**避免在 `.html` 檔按 IDE `F5`** 以免搶佔 `9222` 埠導致 `/browser` 回報 `DevToolsActivePort` 遺失／`403`。）
若本機已設定 `WOKWI_CLI_TOKEN`，接著執行：
```powershell
%USERPROFILE%\.wokwi\bin\wokwi-cli.exe wokwi --scenario test_scenario.yaml --timeout 15000
```

## Session Handoff, Token & Model Guidance
- **定期寫入進度**：每個重要里程碑完成後，**必須**立即更新 [`PROGRESS.md`](./PROGRESS.md)（包含已完成項目、驗證結果、未解決事項與下一步），方便隨時執行 `/compact` 或開新對話接續。
- **定期提醒模型選擇與 `/compact`**：於階段性交付回覆末尾，簡短提醒：
  1. 下一步任務建議使用的 Antigravity 模型／模式（例如：例行小修與文件 → **Gemini Helium**；多步驟功能實作或跨檔重構 → **Orchestrator**；複雜電氣／架構設計與深層除錯 → **Gemini Neon**）。
  2. 若後續任務不需要過往長對話脈絡，主動建議執行 **`/compact`** 或開新對話並從 `PROGRESS.md` 接手以節省 token。
- **正規處理原則**：**必須**優先採用官方正規設定與授權流程解決問題，**禁止**避開或繞過保安系統、存取控制或平台限制。

## Skills (Load On Demand)
- `deploy-gh-pages`（發布靜態網頁 `docs/` 前進行大小寫敏感、相對路徑與容量核對）
- `compress-assets`（新增或替換 >500 KB 大圖前備份原圖並壓縮）
- `bilingual-font-sync`（盒 A 學生端雙語網頁之自架字體、子集與 Canvas 匯出核對）
- `update-ai-skills`（將跨專案可複用經驗回饋至 `leowongteacher/ai-skills`）
