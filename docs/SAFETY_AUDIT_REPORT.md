# Pearl Tank 盒 B 安全雙重覆核報告（Safety Audit Report）

- **產出時間**：2026-12-30 01:24
- **單一真相來源**：`hardware/wiring.yaml`（SHA-256：`b2d1cd7e9a99`）
- **總結果**：**ALL PASS（全數通過）**
- **執行指令**：`python scripts/run_full_audit.py`

> 本報告由確定性程式自動產生，不依賴 AI 主觀猜測。任何涉及 `hardware/wiring.yaml`、`scripts/` 或 `firmware/` 的變更後，請重跑本指令。

---

## 一、自動化驗證閘門結果總表

| # | 驗證項目 | 指令 | 結果 |
|---:|---|---|---|
| 1 | 硬體電氣規則與 AWG 線徑驗證 | `scripts/verify_wiring.py` | ✅ PASS |
| 2 | 負向故障注入自我測試（12/12） | `scripts/verify_wiring.py --self-test` | ✅ PASS |
| 3 | 原生 ngspice DC 物理算壓驗算 | `scripts/run_spice_check.py` | ✅ PASS |
| 4 | 單一真相來源一鍵同步生成 | `scripts/generate_all.py` | ✅ PASS |
| 5 | HTML 2D 原理圖幾何 / SSOT / 離線 JS 驗證 | `scripts/test_html_schematic.py` | ✅ PASS |
| 6 | Three.js 3D 實體裝箱 / 像素級端子校準 / 穿牆接頭驗證 | `scripts/test_threejs_3d.py` | ✅ PASS |
| 7 | Wokwi diagram.json 嚴格零重疊與腳位驗證 | `scripts/test_wokwi_diagram.py` | ✅ PASS |

---

## 二、電阻與被動保護核對清單（必看避坑項）

| 優先級 | 位置／模組 | 規格 | 結論 |
|---|---|---|---|
| 🔴 必外加 | `pH-4502C PO → ADS1115 AIN0` | `10kΩ + 10kΩ`（1% 精度、1/4W 金屬膜） | 不可省略；將 5.0V 分壓至 ≈2.50V（保護 3.3V ADC） |
| 🟠 已確實 | `BOM B10` 5V 2路繼電器模組 | 定案「高／低電平可切換（H/L 跳線）款」撥至 **H**，並於 `GPIO21`/`GPIO38` 對邏輯 GND 加 **`10kΩ` 下拉電阻 × 2**（低電平款必拔 `JD-VCC` 跳帽） | 避免純低電平觸發 5V 光耦對 3.3V ESP32 造成關不斷／微弱倒灌或開機浮空誤觸發補水泵 |
| 🔴 韌體禁令 | `ESP32-S3 v1.1 GPIO38` | 內連板載 WS2812 RGB LED | 嚴禁呼叫 `neopixelWrite` / `rgbLedWrite` / `FastLED` |
| 🟠 必備保護 | 兩台水泵兩端（`D1`/`D2`） | `1N5408` × 2（3A 1000V） | **白／銀環（陰極）必接水泵 `+`**、陽極接 `−` |
| 🟢 已內置 | `DS18B20` 防水溫度模組 | `4.7kΩ` 上拉至 3.3V | 轉接小板款式免外加；剪掉小板接裸線則必補 `4.7kΩ` |
| 🟢 已內置 | `ADS1115` / `DS3231` | I²C 上拉至 3.3V | 免外加（因改接 ESP32 板載 3V3） |
| 🟢 已升級 | `Waveshare TTL TO RS485 (C)` | 一體電源+數字雙隔離 + 200W TVS + 6kV ESD | `120Ω` 終端電阻**預設斷開**（須焊點選啟） |
| 🟢 已內置 | 24V / 12V 導軌 LED 提示燈 | 內置限流電阻 | 必須**並聯**接在 `2A Fuse` 輸出端與負極之間（24V 經 `wago_24v_pos`） |

---

## 三、零炸板 6 步萬用表上電 SOP

1. **斷電蜂鳴檔驗短路與隔離（未插 ESP32-S3 前）**：確認 24V、12V、5V 各對負極無短路，且 5 個獨立接地域彼此不相通。
2. **核對 `1N5408` 白環方向**：有銀／白環一端必須接水泵正極（`+`）。
3. **空載量測電壓（仍未插 ESP32-S3）**：24V（±0.5V）、12V（±0.3V）、`DDR-15G-5` 輸出 5.0V（±0.15V）。
4. **拔保險絲與水泵安全測試**：拔出 2A Fuse 對應指示燈立即熄滅；未觸發繼電器時 `NO1` 斷開（補水泵停）、`NC2` 導通（循環泵轉）；按 `LA38` 急停只停補水泵。
5. **pH 分壓安全測試**：pH 板接 5V（不插 ADC），量分壓輸出對邏輯 GND 必須 `≤ 2.55V`。
6. **斷電插回 ESP32-S3 正式上電**：量測板載 `3V3` 為 `3.30V (±0.1V)`，確認 I²C（`0x48`/`0x68`）、DS18B20 與超聲波讀數穩定並觀察 72 小時。

---

## 四、相關文件（相對路徑）

- 互動式 2D / 3D 接線圖與安全指南：[`interactive-wiring-guide.html`](./interactive-wiring-guide.html)
- 工程單一真相來源：[`../hardware/wiring.yaml`](../hardware/wiring.yaml)
- 元件原廠腳位與規格核對報告：[`DATASHEET_PINOUT_AUDIT.md`](./DATASHEET_PINOUT_AUDIT.md)
- 專案規範：[`../PROJECT_SPEC.md`](../PROJECT_SPEC.md) · [`../DESIGN.md`](../DESIGN.md) · [`../AGENTS.md`](../AGENTS.md)

---

## 附錄：各步驟完整輸出紀錄

### 1. 硬體電氣規則與 AWG 線徑驗證（exit=0）
```text
=== Pearl Tank 硬體規則驗證（wiring.yaml：38 元件 / 73 連線）===
  [PASS] 禁用舊元件檢查（DDR-15G-3.3 / 滅火貼 / 門縫風扇 / UKK80A 不存在）
  [PASS] 耐壓與 3.3V 防倒灌檢查（所有連線 source.V <= target.max_V）
  [PASS] 5 個獨立接地域共地連通性與電氣隔離檢查（BFS）
  [PASS] ESP32-S3 腳位衝突、PSRAM 禁區（GPIO35-37）與鎖定腳位表檢查
  [PASS] 24V/12V 導軌指示燈並聯、補水泵 NO / 循環泵 NC、急停隔離、1N5408 續流、pH 2:1 分壓與 AWG 線徑安全檢查
  [PASS] 全域一孔一線 (6i)、雙排寬深預算 (6j)、Waveshare(C)/PH-4502C/繼電器/韌體禁 RGB (6k)、火牛負載上限 (6l)

[WARNINGS] 偵測到 5 項工程提醒：
  - [WARN][BUSBAR_TIGHT] wago_24v_pos 已用 4/5 孔（剩餘 1 孔）
  - [WARN][BUSBAR_TIGHT] wago_24v_neg 已用 4/5 孔（剩餘 1 孔）
  - [WARN][BUSBAR_TIGHT] wago_12v_pos 已用 4/5 孔（剩餘 1 孔）
  - [WARN][BUSBAR_TIGHT] wago_12v_neg 已用 4/5 孔（剩餘 1 孔）
  - [WARN][BUSBAR_TIGHT] wago_5v 已用 5/5 孔（剩餘 0 孔）

[ALL PASS] 零錯誤！可進入 SPICE 驗算與一鍵生成。
```

### 2. 負向故障注入自我測試（12/12）（exit=0）
```text
=== verify_wiring.py 負向故障注入自我測試 ===
  [PASS（成功攔截）] 直接將 5V pH PO 灌入 ADS1115 AIN0
  [PASS（成功攔截）] 違規使用 PSRAM 佔用腳 GPIO36
  [PASS（成功攔截）] 24V 指示燈誤接為串聯負載
  [PASS（成功攔截）] 補水泵誤接 NC1（當機恐淹水）
  [PASS（成功攔截）] 主循環泵誤接 NO2（斷電缺氧）
  [PASS（成功攔截）] ADS1115 GND 斷線未共地
  [PASS（成功攔截）] 24V 主幹線誤用過幼線徑 (28 AWG)
  [PASS（成功攔截）] 邏輯 GND 11 條線硬塞進 8 孔 WAGO（違反一孔一線）
  [PASS（成功攔截）] DDR-15G-5 上下輸入輸出規格倒置
  [PASS（成功攔截）] 單孔螺絲端子 fuse_24v.OUT 硬塞 3 條線
  [PASS（成功攔截）] 上排 35mm DIN 導軌總寬超標 (>250mm)
  [PASS（成功攔截）] RS485 退化為非隔離模組（破壞 12V ORP 隔離）

自我測試結果：12/12 全部攔截成功
```

### 3. 原生 ngspice DC 物理算壓驗算（exit=0）
```text
已產生 SPICE 網表：hardware/sim/pearl_tank_dc_check.cir
偵測到原生 ngspice：<USER_HOME>\scoop\shims\ngspice_con.EXE

=== DC 物理驗算結果（ngspice 原生引擎）===
  [PASS] 24V 並聯指示燈（正常通電）: V(n24_post_fuse) = 23.9160 V  （容許範圍 23.50–24.00 V）
  [PASS] 24V 並聯指示燈（保險絲熔斷應熄滅）: V(n24_blown) = 0.0001 V  （容許範圍 0.00–0.05 V）
  [PASS] 12V 並聯指示燈（正常通電）: V(n12_post_fuse) = 11.8998 V  （容許範圍 11.70–12.00 V）
  [PASS] 12V 並聯指示燈（保險絲熔斷應熄滅）: V(n12_blown) = 0.0000 V  （容許範圍 0.00–0.05 V）
  [PASS] pH 5.0V 經 10k+10k 分壓 → ADS1115 AIN0 (≤3.3V): V(n_ain0) = 2.4988 V  （容許範圍 2.48–2.52 V）

[ALL PASS] 並聯指示燈壓降極小、斷熔絲即熄滅，且 pH 分壓輸出 ≈ 2.50V（安全 ≤ 3.3V）。
```

### 4. 單一真相來源一鍵同步生成（exit=0）
```text
[VERIFIED] wiring.yaml 零錯誤（SHA-256: b2d1cd7e9a99），開始一源多出生成...
  [GENERATED] docs/interactive-wiring-guide.html (528,680 B)
  [GENERATED] firmware/hal/board_pins.h (3,175 B)
  [GENERATED] wokwi/diagram.json (14,217 B)
  [GENERATED] wokwi/wokwi.toml (171 B)
  [GENERATED] firmware/selftest/selftest.ino (5,717 B)
  [GENERATED] wokwi/test_scenario.yaml (517 B)

[ALL DONE] 所有衍生檔案已與 hardware/wiring.yaml 完全同步。
```

### 5. HTML 2D 原理圖幾何 / SSOT / 離線 JS 驗證（exit=0）
```text
=== Pearl Tank HTML 原理圖自動化驗證（docs/interactive-wiring-guide.html）===
  [PASS] 1. SSOT 電壓 / 耐壓 / 接地域與 73 條連線資料一致性
  [PASS] 2. 電線流動與正交清晰度（零斜線）
  [PASS] 3. 零穿越元件方塊（含自身起終點外擴檢查）
  [PASS] 4. 零歧義共線重疊檢查（Zone ⑤ 嚴格零重疊）
  [PASS] 5. 元件標題與副標題寬度（零文字溢出方塊）
  [PASS] 6. 離線相對路徑 / 本地資源存在 / 內嵌 JS 語法檢查
  [PASS] 7. 高對比電線配色檢查（禁藍白/#60a5fa，須用深藍/普通藍）
  [PASS] 8. 採購清單 (BOM) Excel 一致性、全港幣計價、連結防失效與私隱檢查

[ALL PASS] 8/8 檢查全數通過！電壓資料、正交走線、零穿越、零重疊、文字寬度、離線 JS、高對比配色與 BOM 分頁皆合格。
```

### 6. Three.js 3D 實體裝箱 / 像素級端子校準 / 穿牆接頭驗證（exit=0）
```text
=== Pearl Tank Three.js 3D 實體裝箱自動化驗證（docs/interactive-wiring-guide.html）===
  [PASS] 1. 離線 Three.js 與 ≥28 張 Base64 WebP 實物貼圖（38/38 覆蓋）檢查
  [PASS] 2. 3D 元件全覆蓋（38/38）與箱內零碰撞檢查
  [PASS] 3. 實拍去背貼圖、SVG 箭號引線與「點擊才顯示標籤」原則檢查
  [PASS] 4. 精準端子對端子 3D 連線座標檢查（73/73）
  [PASS] 5. 無箱跨分區乾淨走線檢查（29/29）
  [PASS] 6. HTML 內嵌 Three.js 腳本語法檢查（node --check）
  [PASS] 7. 端子對絲印像素級準確度、極性防呆與 CAD 滑鼠操作檢查
  [PASS] 8. 混合模式 3D 端子錨點、WAGO 分孔整線（gnd=11 / 5v=5 / 24v+=4 孔）與 JS 防呆引擎（6/6）

[ALL PASS] Three.js 3D 檢查 8/8 全數通過！
```

### 7. Wokwi diagram.json 嚴格零重疊與腳位驗證（exit=0）
```text
=== Pearl Tank Wokwi diagram.json 嚴格幾何與腳位驗證 ===
  [PASS] 1. 元件 ID 唯一性與合法屬性檢查
  [PASS] 2. 電線正交性檢查（零斜線）
  [PASS] 3. 嚴格零異色／異網共線重疊檢查（含 HC-SR04 針腳扇出）
  [PASS] 4. 零穿越 ESP32-S3 或無關元件本體檢查
  [PASS] 5. 元件與文字標籤零重疊檢查
  [PASS] 6. 鎖定 ESP32-S3 GPIO 對應一致性檢查
  [PASS] 7. 手繪電路圖拓撲分區檢查（ESP32 置中：左電源燈光／上超聲波／下感測／右繼電器）

[ALL PASS] Wokwi diagram.json 7/7 全數通過！
```
