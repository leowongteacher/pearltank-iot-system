#!/usr/bin/env python3
"""
SPICE DC circuit verifier for Pearl Tank (Box B).

Generates hardware/sim/pearl_tank_dc_check.cir directly from hardware/wiring.yaml
and verifies:
  1. 24V parallel indicator stays near 24V (normal) and drops to ~0V (fuse blown)
  2. 12V parallel indicator stays near 12V (normal) and drops to ~0V (fuse blown)
  3. pH-4502C 5.0V worst-case output through 10k+10k divider yields ~2.50V (<= 3.3V)

Uses native `ngspice` if available; otherwise prints Windows installation commands
and runs an exact pure-Python nodal-analysis (MNA) DC solver on the same circuit.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print("[ERROR] 缺少 PyYAML，請執行：pip install pyyaml", file=sys.stderr)
    sys.exit(1)

ROOT = Path(__file__).resolve().parent.parent
WIRING_YAML = ROOT / "hardware" / "wiring.yaml"
CIR_PATH = ROOT / "hardware" / "sim" / "pearl_tank_dc_check.cir"


def find_ngspice() -> str | None:
    for name in ("ngspice_con", "ngspice_con.exe", "ngspice", "ngspice.exe"):
        found = shutil.which(name)
        if found:
            return found
    candidates = [
        Path.home() / "scoop" / "apps" / "ngspice" / "current" / "bin" / "ngspice_con.exe",
        Path(r"C:\Spice64\bin\ngspice_con.exe"),
        Path(r"C:\Program Files\ngspice\bin\ngspice_con.exe"),
        Path(r"C:\Program Files\Spice64\bin\ngspice_con.exe"),
    ]
    for p in candidates:
        if p.is_file():
            return str(p)
    return None


def extract_params(data: dict[str, Any]) -> dict[str, float]:
    comps = data["components"]
    r_fuse_24 = float(comps["fuse_24v"]["params"].get("r_on_ohm", 0.1))
    r_ind_24 = float(comps["led_ind_24v"]["params"].get("r_eq_ohm", 2400.0))
    r_bar1 = float(comps["led_bar_1"]["params"].get("r_eq_ohm", 32.0))
    r_bar2 = float(comps["led_bar_2"]["params"].get("r_eq_ohm", 32.0))
    r_load_24 = 1.0 / (1.0 / r_bar1 + 1.0 / r_bar2)

    r_fuse_12 = float(comps["fuse_12v"]["params"].get("r_on_ohm", 0.1))
    r_ind_12 = float(comps["led_ind_12v"]["params"].get("r_eq_ohm", 1200.0))
    r_load_12 = float(comps["ddr_15g_5"]["params"].get("r_load_eq_ohm", 12.0))

    r_top = float(comps["ph_divider"]["params"].get("r_top_ohm", 10000.0))
    r_bot = float(comps["ph_divider"]["params"].get("r_bottom_ohm", 10000.0))
    v_ph = float(comps["ph_divider"]["params"].get("vin_worst_v", 5.0))
    r_ads_in = float(comps["ads1115"]["params"].get("r_in_ohm", 10_000_000.0))

    return {
        "v_24": 24.0,
        "r_fuse_24": r_fuse_24,
        "r_ind_24": r_ind_24,
        "r_load_24": r_load_24,
        "v_12": 12.0,
        "r_fuse_12": r_fuse_12,
        "r_ind_12": r_ind_12,
        "r_load_12": r_load_12,
        "r_fuse_blown": 10_000_000.0,
        "v_ph": v_ph,
        "r_top": r_top,
        "r_bot": r_bot,
        "r_ads_in": r_ads_in,
    }


def write_netlist(params: dict[str, float]) -> Path:
    CIR_PATH.parent.mkdir(parents=True, exist_ok=True)
    netlist = f"""* Pearl Tank Box B - DC Operating Point Verification
* Auto-generated from hardware/wiring.yaml (do not edit manually)

* 1) 24V Lighting Circuit - Normal (2A Fuse Closed)
V24 n24_in 0 DC {params['v_24']:.3f}
Rfuse24 n24_in n24_post_fuse {params['r_fuse_24']:.4f}
Rind24 n24_post_fuse 0 {params['r_ind_24']:.2f}
Rload24 n24_post_fuse 0 {params['r_load_24']:.4f}

* 1b) 24V Lighting Circuit - Fuse Blown
V24b n24b_in 0 DC {params['v_24']:.3f}
Rfuse24b n24b_in n24_blown {params['r_fuse_blown']:.1f}
Rind24b n24_blown 0 {params['r_ind_24']:.2f}
Rload24b n24_blown 0 {params['r_load_24']:.4f}

* 2) 12V Logic & ORP Circuit - Normal (2A Fuse Closed)
V12 n12_in 0 DC {params['v_12']:.3f}
Rfuse12 n12_in n12_post_fuse {params['r_fuse_12']:.4f}
Rind12 n12_post_fuse 0 {params['r_ind_12']:.2f}
Rload12 n12_post_fuse 0 {params['r_load_12']:.4f}

* 2b) 12V Logic & ORP Circuit - Fuse Blown
V12b n12b_in 0 DC {params['v_12']:.3f}
Rfuse12b n12b_in n12_blown {params['r_fuse_blown']:.1f}
Rind12b n12_blown 0 {params['r_ind_12']:.2f}
Rload12b n12_blown 0 {params['r_load_12']:.4f}

* 3) pH-4502C 2:1 Voltage Divider -> ADS1115 AIN0 (Worst-case 5.0V)
Vph n_ph_po 0 DC {params['v_ph']:.3f}
Rtop n_ph_po n_ain0 {params['r_top']:.2f}
Rbot n_ain0 0 {params['r_bot']:.2f}
Rads n_ain0 0 {params['r_ads_in']:.1f}

.op
.control
run
print v(n24_post_fuse) v(n24_blown) v(n12_post_fuse) v(n12_blown) v(n_ain0)
quit
.endc
.end
"""
    CIR_PATH.write_text(netlist, encoding="utf-8")
    return CIR_PATH


def solve_with_ngspice(ngspice_bin: str, cir_path: Path) -> dict[str, float]:
    proc = subprocess.run(
        [ngspice_bin, "-b", str(cir_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ngspice 執行失敗 (exit {proc.returncode}):\n{proc.stderr or proc.stdout}")
    results: dict[str, float] = {}
    for line in proc.stdout.splitlines():
        m = re.match(r"\s*v\(([a-z0-9_]+)\)\s*=\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)", line, re.I)
        if m:
            results[m.group(1).lower()] = float(m.group(2))
    return results


def solve_analytical_mna(p: dict[str, float]) -> dict[str, float]:
    """Exact Kirchhoff voltage divider (DC nodal analysis) matching the generated SPICE netlist."""
    def divider(vin: float, r_series: float, r_parallel_list: list[float]) -> float:
        r_par = 1.0 / sum(1.0 / r for r in r_parallel_list)
        return vin * r_par / (r_series + r_par)

    return {
        "n24_post_fuse": divider(p["v_24"], p["r_fuse_24"], [p["r_ind_24"], p["r_load_24"]]),
        "n24_blown": divider(p["v_24"], p["r_fuse_blown"], [p["r_ind_24"], p["r_load_24"]]),
        "n12_post_fuse": divider(p["v_12"], p["r_fuse_12"], [p["r_ind_12"], p["r_load_12"]]),
        "n12_blown": divider(p["v_12"], p["r_fuse_blown"], [p["r_ind_12"], p["r_load_12"]]),
        "n_ain0": divider(p["v_ph"], p["r_top"], [p["r_bot"], p["r_ads_in"]]),
    }


def main() -> int:
    with WIRING_YAML.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    params = extract_params(data)
    cir = write_netlist(params)
    print(f"已產生 SPICE 網表：{cir.relative_to(ROOT).as_posix()}")

    ngspice_bin = find_ngspice()
    if ngspice_bin:
        print(f"偵測到原生 ngspice：{ngspice_bin}")
        voltages = solve_with_ngspice(ngspice_bin, cir)
        engine = "ngspice 原生引擎"
    else:
        print("[INFO] 本機尚未安裝 ngspice，改用等效純 Python DC 節點解析求解器（Analytical MNA Fallback）。")
        print("[TIP] Windows 安裝指令：")
        print("  - ngspice (Scoop): scoop bucket add extras; scoop install ngspice")
        print("  - ngspice (手動) : https://sourceforge.net/projects/ngspice/files/ng-spice-rework/ 下載 *_64.7z 解壓至 C:\\Spice64")
        print("  - wokwi-cli      : iwr https://wokwi.com/ci/install.ps1 -useb | iex")
        voltages = solve_analytical_mna(params)
        engine = "Python 解析式 MNA 備援求解器"

    print(f"\n=== DC 物理驗算結果（{engine}）===")
    checks = [
        ("n24_post_fuse", 23.5, 24.0, "24V 並聯指示燈（正常通電）"),
        ("n24_blown",     0.0,  0.05, "24V 並聯指示燈（保險絲熔斷應熄滅）"),
        ("n12_post_fuse", 11.7, 12.0, "12V 並聯指示燈（正常通電）"),
        ("n12_blown",     0.0,  0.05, "12V 並聯指示燈（保險絲熔斷應熄滅）"),
        ("n_ain0",        2.48, 2.52, "pH 5.0V 經 10k+10k 分壓 → ADS1115 AIN0 (≤3.3V)"),
    ]

    all_pass = True
    for node, vmin, vmax, desc in checks:
        val = voltages.get(node)
        if val is None:
            print(f"  [FAIL] {desc}: 找不到節點 {node}")
            all_pass = False
            continue
        ok = vmin <= val <= vmax
        if node == "n_ain0":
            ok = ok and val <= 3.3
        tag = "PASS" if ok else "FAIL"
        print(f"  [{tag}] {desc}: V({node}) = {val:.4f} V  （容許範圍 {vmin:.2f}–{vmax:.2f} V）")
        if not ok:
            all_pass = False

    if not all_pass:
        print("\n[FAIL] SPICE 物理驗算未通過！")
        return 1

    print("\n[ALL PASS] 並聯指示燈壓降極小、斷熔絲即熄滅，且 pH 分壓輸出 ≈ 2.50V（安全 ≤ 3.3V）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
