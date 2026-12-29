#!/usr/bin/env python3
"""
One-command AI Double-Checking & Formal Safety Audit runner for Pearl Tank.

Runs the full deterministic verification suite sequentially:
  1. python scripts/verify_wiring.py
  2. python scripts/verify_wiring.py --self-test  (12/12 fault injection)
  3. python scripts/run_spice_check.py            (native ngspice DC check)
  4. python scripts/generate_all.py               (SSOT -> HTML/H/INO/Wokwi)
  5. python scripts/test_html_schematic.py        (8/8 geometric/SSOT/JS/BOM checks)
  6. python scripts/test_threejs_3d.py            (8/8 Three.js 3D checks)
  7. python scripts/test_wokwi_diagram.py         (7/7 Wokwi layout checks)

Writes docs/SAFETY_AUDIT_REPORT.md (Traditional Chinese, relative links only).
Exit code: 0 iff every single check passes.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIRING_YAML = ROOT / "hardware" / "wiring.yaml"
REPORT_PATH = ROOT / "docs" / "SAFETY_AUDIT_REPORT.md"

STEPS = [
    ("硬體電氣規則與 AWG 線徑驗證", [sys.executable, "scripts/verify_wiring.py"]),
    ("負向故障注入自我測試（12/12）", [sys.executable, "scripts/verify_wiring.py", "--self-test"]),
    ("原生 ngspice DC 物理算壓驗算", [sys.executable, "scripts/run_spice_check.py"]),
    ("單一真相來源一鍵同步生成", [sys.executable, "scripts/generate_all.py"]),
    ("HTML 2D 原理圖幾何 / SSOT / 離線 JS 驗證", [sys.executable, "scripts/test_html_schematic.py"]),
    ("Three.js 3D 實體裝箱 / 像素級端子校準 / 穿牆接頭驗證", [sys.executable, "scripts/test_threejs_3d.py"]),
    ("Wokwi diagram.json 嚴格零重疊與腳位驗證", [sys.executable, "scripts/test_wokwi_diagram.py"]),
]


def main() -> int:
    sha = hashlib.sha256(WIRING_YAML.read_bytes()).hexdigest()[:12]
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")

    results: list[tuple[str, list[str], int, str]] = []
    all_ok = True

    print("=== Pearl Tank 一鍵嚴格安全雙重覆核（run_full_audit.py）===")
    for title, cmd in STEPS:
        print(f"\n>>> 執行：{title} ({' '.join(cmd[1:])})")
        proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
        output = (proc.stdout or "") + (("\n" + proc.stderr) if proc.stderr else "")
        print(output.rstrip())
        results.append((title, cmd, proc.returncode, output.strip()))
        if proc.returncode != 0:
            all_ok = False
            print(f"[STOP] 步驟失敗：{title}（exit={proc.returncode}）", file=sys.stderr)
            break

    status_label = "ALL PASS（全數通過）" if all_ok and len(results) == len(STEPS) else "FAIL（尚有錯誤須修正）"
    lines: list[str] = [
        "# Pearl Tank 盒 B 安全雙重覆核報告（Safety Audit Report）",
        "",
        f"- **產出時間**：{now}",
        f"- **單一真相來源**：`hardware/wiring.yaml`（SHA-256：`{sha}`）",
        f"- **總結果**：**{status_label}**",
        "- **執行指令**：`python scripts/run_full_audit.py`",
        "",
        "> 本報告由確定性程式自動產生，不依賴 AI 主觀猜測。任何涉及 `hardware/wiring.yaml`、`scripts/` 或 `firmware/` 的變更後，請重跑本指令。",
        "",
        "---",
        "",
        "## 一、自動化驗證閘門結果總表",
        "",
        "| # | 驗證項目 | 指令 | 結果 |",
        "|---:|---|---|---|",
    ]
    for idx, (title, cmd, rc, _) in enumerate(results, 1):
        badge = "✅ PASS" if rc == 0 else f"❌ FAIL (exit {rc})"
        lines.append(f"| {idx} | {title} | `{' '.join(cmd[1:])}` | {badge} |")

    lines.extend([
        "",
        "---",
        "",
        "## 二、電阻與被動保護核對清單（必看避坑項）",
        "",
        "| 優先級 | 位置／模組 | 規格 | 結論 |",
        "|---|---|---|---|",
        "| 🔴 必外加 | `pH-4502C PO → ADS1115 AIN0` | `10kΩ + 10kΩ`（1% 精度、1/4W 金屬膜） | 不可省略；將 5.0V 分壓至 ≈2.50V（保護 3.3V ADC） |",
        "| 🟠 已確實 | `BOM B10` 5V 2路繼電器模組 | 定案「高／低電平可切換（H/L 跳線）款」撥至 **H**，並於 `GPIO21`/`GPIO38` 對邏輯 GND 加 **`10kΩ` 下拉電阻 × 2**（低電平款必拔 `JD-VCC` 跳帽） | 避免純低電平觸發 5V 光耦對 3.3V ESP32 造成關不斷／微弱倒灌或開機浮空誤觸發補水泵 |",
        "| 🔴 韌體禁令 | `ESP32-S3 v1.1 GPIO38` | 內連板載 WS2812 RGB LED | 嚴禁呼叫 `neopixelWrite` / `rgbLedWrite` / `FastLED` |",
        "| 🟠 必備保護 | 兩台水泵兩端（`D1`/`D2`） | `1N5408` × 2（3A 1000V） | **白／銀環（陰極）必接水泵 `+`**、陽極接 `−` |",
        "| 🟢 已內置 | `DS18B20` 防水溫度模組 | `4.7kΩ` 上拉至 3.3V | 轉接小板款式免外加；剪掉小板接裸線則必補 `4.7kΩ` |",
        "| 🟢 已內置 | `ADS1115` / `DS3231` | I²C 上拉至 3.3V | 免外加（因改接 ESP32 板載 3V3） |",
        "| 🟢 已升級 | `Waveshare TTL TO RS485 (C)` | 一體電源+數字雙隔離 + 200W TVS + 6kV ESD | `120Ω` 終端電阻**預設斷開**（須焊點選啟） |",
        "| 🟢 已內置 | 24V / 12V 導軌 LED 提示燈 | 內置限流電阻 | 必須**並聯**接在 `2A Fuse` 輸出端與負極之間（24V 經 `wago_24v_pos`） |",
        "",
        "---",
        "",
        "## 三、零炸板 6 步萬用表上電 SOP",
        "",
        "1. **斷電蜂鳴檔驗短路與隔離（未插 ESP32-S3 前）**：確認 24V、12V、5V 各對負極無短路，且 5 個獨立接地域彼此不相通。",
        "2. **核對 `1N5408` 白環方向**：有銀／白環一端必須接水泵正極（`+`）。",
        "3. **空載量測電壓（仍未插 ESP32-S3）**：24V（±0.5V）、12V（±0.3V）、`DDR-15G-5` 輸出 5.0V（±0.15V）。",
        "4. **拔保險絲與水泵安全測試**：拔出 2A Fuse 對應指示燈立即熄滅；未觸發繼電器時 `NO1` 斷開（補水泵停）、`NC2` 導通（循環泵轉）；按 `LA38` 急停只停補水泵。",
        "5. **pH 分壓安全測試**：pH 板接 5V（不插 ADC），量分壓輸出對邏輯 GND 必須 `≤ 2.55V`。",
        "6. **斷電插回 ESP32-S3 正式上電**：量測板載 `3V3` 為 `3.30V (±0.1V)`，確認 I²C（`0x48`/`0x68`）、DS18B20 與超聲波讀數穩定並觀察 72 小時。",
        "",
        "---",
        "",
        "## 四、相關文件（相對路徑）",
        "",
        "- 互動式 2D / 3D 接線圖與安全指南：[`interactive-wiring-guide.html`](./interactive-wiring-guide.html)",
        "- 工程單一真相來源：[`../hardware/wiring.yaml`](../hardware/wiring.yaml)",
        "- 元件原廠腳位與規格核對報告：[`DATASHEET_PINOUT_AUDIT.md`](./DATASHEET_PINOUT_AUDIT.md)",
        "- 專案規範：[`../PROJECT_SPEC.md`](../PROJECT_SPEC.md) · [`../DESIGN.md`](../DESIGN.md) · [`../AGENTS.md`](../AGENTS.md)",
        "",
        "---",
        "",
        "## 附錄：各步驟完整輸出紀錄",
        "",
    ])
    for idx, (title, _, rc, out) in enumerate(results, 1):
        safe_out = re.sub(r"[A-Za-z]:\\Users\\[^\\]+", "<USER_HOME>", out)
        lines.extend([
            f"### {idx}. {title}（exit={rc}）",
            "```text",
            safe_out[:4000],
            "```",
            "",
        ])

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n[REPORT] 已寫出安全覆核報告：{REPORT_PATH.relative_to(ROOT).as_posix()}")
    return 0 if all_ok and len(results) == len(STEPS) else 1


if __name__ == "__main__":
    sys.exit(main())
