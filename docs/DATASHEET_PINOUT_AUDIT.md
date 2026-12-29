# 盒 B 核心元件原廠規格書（Datasheet）逐件深層核對報告

- **審計日期**：2026-12-25
- **審計基準**：各原廠官方規格書（Mean Well / Espressif / TI / DFRobot / Maxim / Songle）交叉比對 `hardware/wiring.yaml`、`scripts/render_3d_tab.py`、`scripts/pack_part_textures.py` 與 `proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`
- **目的**：消除單一視角遺漏造成的實物倒插、孔數不足與電氣隔離陷阱，並將核對結果固化為自動化防呆規則。

---

## 一、高風險與實物必改項摘要

| 嚴重度 | 元件 / BOM | 原廠 Datasheet 實情 | 舊版問題 | 已採行／建議修正 |
| :--- | :--- | :--- | :--- | :--- |
| 🔴 **致命（會燒機）** | `ddr_15g_5`（`B14`）<br>Mean Well DDR-15G-5 | 直立安裝為 **下入上出**：<br>• 頂部輸出 5V：Pin 1 左 `+Vo`、Pin 2 右 `-Vo`<br>• 底部輸入 12V：Pin 3 左 `-Vin`、Pin 4 右 `+Vin` | 3D 貼圖與 `PIN_UV_MAP` 上下倒置且底部左右極性相反 | 已修正貼圖絲印、`PIN_UV_MAP`、`isDinTopPin/BottomPin`，並於 `verify_wiring.py` 及 `test_threejs_3d.py` 加入永久極性方向守衛 |
| 🔴 **高（實物插唔落）** | `wago_gnd_logic`（`B36`）<br>`wago_3v3`（`B30`） | WAGO 221 嚴格「一孔一線」：兩粒 5 孔過橋僅得 `4+4=8` 孔；單粒 5 孔僅 5 孔 | `wago_gnd_logic` 有 **11 線**、`wago_3v3` 有 **6 線**，BOM `B30` 僅編列 5 顆 | `wago_gnd_logic` 升級 **DIN 導軌 GND 匯流排（≥12–16 孔，BOM `B36`）**；`wago_3v3` 改 **2× `WAGO 221-415` 過橋（8 可用孔）**；BOM `B30` 數量增至 **2 套（10 顆）**；`verify_wiring.py` 新增 `max_ports` 硬性檢查 |
| 🔴 **高（隔離與通訊風險）** | `rs485_mod`（`B29`）<br>TTL 轉 RS485 模組 | 市面 ¥5.49 自動收發小紅板多為 **非隔離型**（僅 MAX3485/13487 + TVS，無隔離電源及光耦/磁隔） | 系統 `gnd_12v_in`（ORP）與 `gnd_logic`（ESP32）經 DDR-15G-5 隔離；若用非隔離紅板會浮地亂碼或破壞隔離 | **【已拍板升級 2026-12-25】** 直升 **Waveshare `TTL TO RS485 (C)`**（3.3V/5V 一體電源＋信號雙隔離、自動流向、200W TVS、6kV ESD，參考價 **¥40.00**；另有導軌殼款 `(B)` 約 ¥68） |
| 🟠 **中高（驅動失效／倒灌）** | `relay_2ch`（`B10`）<br>5V 2 路光耦繼電器 | 5V 低電平觸發款若保留 `JD-VCC↔VCC` 跳帽接 5V，3.3V ESP32 GPIO 輸出 `HIGH` 時仍有 `1.7V` 壓差恐關不斷或微弱倒灌 | 原 BOM 標註「支援低電平觸發」 | **【已拍板確認 2026-12-25】** 選用 **高／低電平可切換（H/L）款設高電平觸發＋`10kΩ` 下拉**；若沿用低電平款則**拔除 `JD-VCC` 跳帽**（`JD-VCC` 接 5V、`VCC` 接 3.3V） |
| 🟠 **中高（腳位誤插）** | `ph_4502c`（`B6`）<br>pH-4502C 變送板 | 實物 6-pin 排針多為 `V+ / G / G / Po / Do / To`（**兩支 GND 針均須共地**，`Po` 為第 4 支針） | 原實拍素材誤印 `VCC/GND/Po/Do/To/T2` | **【已拍板確認 2026-12-25】** 裝箱必以實物 PCB 絲印為準，兩支 `G` 針並聯共地，`Po` 必經 `10kΩ+10kΩ` 2:1 分壓 |
| 🟡 **中（韌體衝突）** | `esp32_s3`（`B1`）<br>DevKitC-1 N16R8 v1.1 | 官方 v1.1 `GPIO38` 內連板載 WS2812 RGB LED；板載 `SGM2212` 3.3V LDO 上限 800 mA（剩餘 ~400 mA 足供本系統 ~50 mA 3.3V 模組） | 未明示禁止驅動板載 RGB LED | **【已拍板確認 2026-12-25】** `GPIO38` 維持鎖定供 `IN2`（主循環泵 NC2），**韌體嚴禁初始化或點亮板載 RGB LED** |

---

## 二、全元件逐件 Datasheet 核對表

| # | 元件 ID（BOM） | 官方規格書重點（腳位 / 極性 / 耐壓 / 電流） | `wiring.yaml` 核對 | 3D 貼圖與座標核對 | 結論 |
| :-: | :--- | :--- | :---: | :---: | :--- |
| 1 | `ddr_15g_5`（`B14`） | **Mean Well DDR-15G-5**：輸入 9–36VDC（底 Pin 3 左 `-Vin`、Pin 4 右 `+Vin`），隔離輸出 5VDC 3A（頂 Pin 1 左 `+Vo`、Pin 2 右 `-Vo`），帶 OVP 過壓保護 | ✅ 邏輯正確；已補 `terminal_layout` 鎖定欄位 | 🔧 **已修正**（舊版倒置，現已改頂輸出／底輸入並重繪絲印） | **已修復並加守衛** |
| 2 | `esp32_s3`（`B1`、`B2`） | **Espressif ESP32-S3-DevKitC-1 N16R8 (44-pin)**：`J1` 左排 Pin 1=3V3、Pin 5=IO5、Pin 6=IO6、Pin 8=IO15、Pin 12=IO8、Pin 15=IO9、Pin 19=IO13、Pin 20=IO14、Pin 21=5V、Pin 22=GND；`J3` 右排 Pin 10=IO38（內連 RGB LED）、Pin 11–13=IO37/36/35（Octal PSRAM 禁區）、Pin 18=IO21；LDO `SGM2212` 800 mA | ✅ 全部鎖定腳位 100% 吻合；已加註禁動 RGB | ✅ 44-pin J1/J3 絲印與座標 100% 吻合 | **PASS（注意 B2 補 44P 連結）** |
| 3 | `ads1115`（`B3`） | **TI ADS1115**：單排 10 針 `VDD, GND, SCL, SDA, ADDR, ALRT, A0, A1, A2, A3`；絕對類比耐壓 `VDD + 0.3V`（3.3V 供電時上限 3.6V）；PGA `±4.096V`（實測有效量程 0–3.3V） | ✅ 3.3V 供電、AIN0 ≤ 2.50V、AIN1 ≤ 2.30V | ✅ 底部單排 10 針完全吻合 | **PASS** |
| 4 | `ph_4502c`（`B6`）+ `ph_divider`（`B19`） | **PH-4502C**：5V 供電，實物多為 6 針 `V+ / G / G / Po / Do / To`（兩支 GND 均共地）；`Po` 輸出可達 5V，必經 `10kΩ + 10kΩ` 1% 分壓（≤2.50V） | ✅ 經 `ph_divider` 2:1 分壓；已補雙 GND 實物提示 | ⚠️ 實拍素材絲印僅印 1 支 GND，已加註以實物 PCB 絲印為準 | **PASS（加註實物絲印守則）** |
| 5 | `tds_sen0244`（`B8`） | **DFRobot SEN0244**：Gravity 3-pin 上 `-`（GND）、中 `+`（VCC 3.3–5.5V）、下 `A`（0–2.3V 類比輸出） | ✅ 5V 供電，輸出 ≤ 2.3V 直入 AIN1 | ✅ 上 `-` / 中 `+` / 下 `A` 100% 吻合 | **PASS** |
| 6 | `a02yyuw`（`B7`） | **DFRobot A02YYUW (SEN0311)**：3.3–5V 供電；線色：紅 VCC、黑 GND、藍/白 RX（浮空/高=穩定 300ms、低=即時 100ms）、綠/黃 TX（9600 bps UART） | ✅ 3.3V 供電，交叉接 `GPIO5(RX)←TX`、`GPIO6(TX)→RX` | ✅ 外部防水探頭定位正確 | **PASS** |
| 7 | `ds18b20`（`B5`） | **DS18B20 模組**：3.0–5.5V 供電，模組內置 `4.7kΩ` 上拉，3 腳 `VCC / DQ / GND` | ✅ 3.3V 供電，直連 `GPIO13` | ✅ `VCC / DQ / GND` 標註清晰 | **PASS** |
| 8 | `ds3231`（`B4`，正式納入） | **DS3231 ZS-042**：`32K, SQW, SCL, SDA, VCC, GND`；5V 供電時板載充電電路會向非充電 CR2032 反向充電（危險），**改 3.3V 供電經二極體壓降至 ~2.6V < 3.0V 天然阻斷** | ✅ 3.3V 供電；已補 CR2032 防充電備註 | ✅ 6 針順序與座標 100% 吻合 | **PASS（正式納入）** |
| 9 | `rs485_mod`（`B29`）+ `orp_sensor`（`B9`） | **Waveshare `TTL TO RS485 (C)` + 12V ORP**：因 ORP 接 `gnd_12v_in` 而 ESP32 接 `gnd_logic`，已直接升級為具一體隔離電源與數字隔離之真隔離款（3.3V/5V 相容、自動流向、200W TVS、6kV ESD） | ✅ 邏輯側 3.3V、差分側 A/B 隔離 | ✅ 腳位對齊；實測無讀數時優先對調 TX/RX | **✅ 已拍板升級（BOM ¥40.00）** |
| 10 | `relay_2ch`（`B10`） | **5V 2 路光耦繼電器（Songle SRD-05VDC-SL-C）**：觸點 10A 30VDC；H/L 切換款設 H 觸發＋`10kΩ` 下拉，或拔除 `JD-VCC` 跳帽分供 5V/3.3V | ✅ `K1=NO1`（補水）、`K2=NC2`（循環） | ✅ `VCC/IN1/IN2/GND` 與 `NC/COM/NO` 100% 對齊 | **✅ 已拍板確認** |
| 11 | `fuse_24v/12v`（`B17`）+ `led_ind_24v/12v`（`B18`） | **RT18-32X 10×38 mm + 2A 陶瓷熔芯 + DIN 指示燈**：上進下出；指示燈必須並聯於 Fuse 輸出端與負極（經 `ngspice` 驗證） | ✅ 全並聯，`ngspice` 5/5 PASS | ✅ `X1+`（上）/ `X2-`（下）吻合 | **PASS** |
| 12 | `sw_light_1/2`（`B21`）+ `soft_start_1/2`（`B22`）+ `led_bar_1/2`（`B23`） | **LXW20-11MB**：磁吹滅弧微動開關，AC 15A / DC 磁吹 5A（帶 24V 2.5A 燈棒餘裕充足） | ✅ 規格同步更新為 AC 15A / DC 5A | 🔧 已修正貼圖標示一致 | **PASS** |
| 13 | `wago_*`（`B30`、`B36a/b/c`） | **一孔一線原則**：`24V-` (4)、`12V+` (4)、`12V-` (4)、`5V` (5) 各用 1 顆 `WAGO 221-415`；`3.3V` (6) 用 **2× 221-415 過橋（8 孔）**；`邏輯 GND` (11) 已採購 **京红 `CMK420` 20 孔導軌端子（11/20 已用）** | ✅ **已升級**並新增 `max_ports: 20` 硬性規則 | ✅ **CMK420 實物導軌排與雙聯過橋 WAGO** | **已修復並加守衛** |
| 14 | `diode_d1/d2`（`B19`） | **1N5408**：3A 1000V；銀灰環端（Cathode）接水泵 `+`，黑體端（Anode）接水泵 `−` | ✅ 兩路均反向並聯 | ✅ 銀環方向與 `CATHODE` 一致 | **PASS** |
