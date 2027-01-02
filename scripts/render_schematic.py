#!/usr/bin/env python3
"""
Clean engineering schematic HTML renderer for Pearl Tank (Box B).

Produces docs/interactive-wiring-guide.html styled after the user's crisp
hand-drawn schematic (pure white drafting sheet, left-to-right power & signal
flow, real electrical symbols, explicit orthogonal Manhattan routing with zero
spaghetti overlap) while strictly binding to hardware/wiring.yaml (SSOT).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from render_3d_tab import THREE_TAB_CSS, THREE_TAB_HTML, THREE_TAB_JS
from render_bom_tab import BOM_TAB_CSS, BOM_TAB_HTML, BOM_TAB_JS, load_bom_data
from render_safety_tab import SAFETY_TAB_CSS, SAFETY_TAB_HTML, SAFETY_TAB_JS
from render_wokwi_tab import WOKWI_TAB_CSS, WOKWI_TAB_HTML, WOKWI_SIDEBAR_HTML, WOKWI_TAB_JS
from render_guide_tab import GUIDE_TAB_CSS, GUIDE_TAB_HTML, GUIDE_SIDEBAR_HTML, GUIDE_TAB_JS
from render_tour import TOUR_CSS, TOUR_HTML, TOUR_JS


def _safe_json_for_script(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


# Hand-tuned schematic coordinates (viewBox 1620 x 900)
# Layout follows left-to-right flow like a clean engineering drafting sheet.
SCHEMATIC_BOXES: dict[str, dict[str, int]] = {
    # --- Top-Left: DC 24V Independent Lighting Loop ---
    "psu_24v_light": {"x": 46, "y": 112, "w": 124, "h": 74},
    "fuse_24v":      {"x": 196, "y": 112, "w": 72, "h": 42},
    "wago_24v_pos":  {"x": 286, "y": 121, "w": 78, "h": 24},
    "led_ind_24v":   {"x": 291, "y": 164, "w": 68, "h": 48},
    "wago_24v_neg":  {"x": 286, "y": 226, "w": 78, "h": 24},
    "sw_light_1":    {"x": 406, "y": 82, "w": 80, "h": 42},
    "soft_start_1":  {"x": 508, "y": 82, "w": 94, "h": 42},
    "led_bar_1":     {"x": 626, "y": 82, "w": 108, "h": 42},
    "sw_light_2":    {"x": 406, "y": 148, "w": 80, "h": 42},
    "soft_start_2":  {"x": 508, "y": 148, "w": 94, "h": 42},
    "led_bar_2":     {"x": 626, "y": 148, "w": 108, "h": 42},

    # --- Mid-Left: DC 12V Main Power + Isolated DDR-15G-5 ---
    "psu_12v_main":  {"x": 46, "y": 334, "w": 124, "h": 74},
    "fuse_12v":      {"x": 212, "y": 334, "w": 78, "h": 42},
    "wago_12v_pos":  {"x": 314, "y": 343, "w": 76, "h": 24},
    "led_ind_12v":   {"x": 318, "y": 388, "w": 68, "h": 52},
    "wago_12v_neg":  {"x": 314, "y": 460, "w": 76, "h": 24},
    "ddr_15g_5":     {"x": 430, "y": 334, "w": 134, "h": 92},

    # --- Logic Distribution Buses (WAGO 221) ---
    "wago_5v":        {"x": 584, "y": 341, "w": 100, "h": 24},
    "wago_gnd_logic": {"x": 584, "y": 391, "w": 112, "h": 24},
    "wago_3v3":       {"x": 698, "y": 432, "w": 114, "h": 24},

    # --- Center: ESP32-S3 + Sensors Above ---
    "a02yyuw":       {"x": 862, "y": 132, "w": 168, "h": 74},
    "ds18b20":       {"x": 674, "y": 266, "w": 130, "h": 62},
    "esp32_s3":      {"x": 844, "y": 292, "w": 204, "h": 206},

    # --- Bottom-Center: I2C ADC / RTC + Analog Sensing ---
    "ads1115":       {"x": 838, "y": 556, "w": 182, "h": 96},
    "ds3231":        {"x": 1070, "y": 556, "w": 144, "h": 84},
    "ph_4502c":      {"x": 448, "y": 698, "w": 150, "h": 74},
    "ph_divider":    {"x": 644, "y": 698, "w": 142, "h": 74},
    "tds_sen0244":   {"x": 850, "y": 698, "w": 156, "h": 74},

    # --- Right: Pump Relay (NO/NC) + Pumps + Flyback Diodes (strictly spaced!) ---
    "relay_2ch":     {"x": 1104, "y": 266, "w": 158, "h": 122},
    "estop_la38":    {"x": 1306, "y": 192, "w": 92, "h": 46},
    "psu_pump1":     {"x": 1296, "y": 58, "w": 132, "h": 54},
    "pump1_topup":   {"x": 1472, "y": 62, "w": 110, "h": 52},
    "diode_d1":      {"x": 1472, "y": 140, "w": 110, "h": 38},

    "psu_pump2":     {"x": 1296, "y": 272, "w": 132, "h": 54},
    "pump2_circ":    {"x": 1472, "y": 276, "w": 110, "h": 52},
    "diode_d2":      {"x": 1472, "y": 354, "w": 110, "h": 38},

    # --- Lower-Right: Isolated RS485 + ORP Electrode ---
    "rs485_mod":     {"x": 1104, "y": 414, "w": 158, "h": 84},
    "orp_sensor":    {"x": 1326, "y": 532, "w": 196, "h": 98},
}


# Exact pin anchors for crisp vertical/horizontal schematic connections
SCHEMATIC_PINS: dict[str, list[int]] = {
    # 24V Lighting
    "psu_24v_light.V_POS": [170, 133],
    "psu_24v_light.V_NEG": [170, 170],
    "fuse_24v.IN":  [196, 133],
    "fuse_24v.OUT": [268, 133],
    "wago_24v_pos.BUS": [325, 133],
    "led_ind_24v.POS": [325, 164],
    "led_ind_24v.NEG": [325, 212],
    "wago_24v_neg.BUS": [325, 238],
    "sw_light_1.NC22_POS": [406, 103],
    "sw_light_1.NC21_NEG": [486, 103],
    "sw_light_2.NC22_POS": [406, 169],
    "sw_light_2.NC21_NEG": [486, 169],
    "soft_start_1.VIN_POS":  [508, 95],
    "soft_start_1.VIN_NEG":  [508, 113],
    "soft_start_1.VOUT_POS": [602, 95],
    "soft_start_1.VOUT_NEG": [602, 113],
    "soft_start_2.VIN_POS":  [508, 161],
    "soft_start_2.VIN_NEG":  [508, 179],
    "soft_start_2.VOUT_POS": [602, 161],
    "soft_start_2.VOUT_NEG": [602, 179],
    "led_bar_1.POS": [626, 95],
    "led_bar_1.NEG": [626, 113],
    "led_bar_2.POS": [626, 161],
    "led_bar_2.NEG": [626, 179],

    # 12V Main + DDR-15G-5
    "psu_12v_main.V_POS": [170, 355],
    "psu_12v_main.V_NEG": [170, 392],
    "fuse_12v.IN":  [212, 355],
    "fuse_12v.OUT": [290, 355],
    "wago_12v_pos.BUS": [352, 355],
    "led_ind_12v.POS": [352, 388],
    "led_ind_12v.NEG": [352, 440],
    "wago_12v_neg.BUS": [352, 472],
    "ddr_15g_5.VIN_POS":  [430, 355],
    "ddr_15g_5.VIN_NEG":  [430, 405],
    "ddr_15g_5.VOUT_POS": [564, 353],
    "ddr_15g_5.VOUT_NEG": [564, 403],

    # Logic Buses
    "wago_5v.BUS":        [634, 353],
    "wago_gnd_logic.BUS": [640, 403],
    "wago_3v3.BUS":       [755, 444],

    # ESP32-S3 (pins placed on exact side facing their peripherals)
    "esp32_s3.GPIO5":       [916, 292],
    "esp32_s3.GPIO6":       [976, 292],
    "esp32_s3.GPIO13":      [844, 314],
    "esp32_s3.VIN_5V":      [844, 353],
    "esp32_s3.GND":         [844, 403],
    "esp32_s3.PIN_3V3_OUT": [844, 444],
    "esp32_s3.GPIO8":       [904, 498],
    "esp32_s3.GPIO9":       [964, 498],
    "esp32_s3.GPIO21":      [1048, 326],
    "esp32_s3.GPIO38":      [1048, 356],
    "esp32_s3.GPIO14":      [1048, 434],
    "esp32_s3.GPIO15":      [1048, 464],

    # Sensors Above
    "a02yyuw.VCC": [886, 206],
    "a02yyuw.GND": [996, 206],
    "a02yyuw.TX":  [916, 206],
    "a02yyuw.RX":  [976, 206],
    "ds18b20.VCC": [712, 328],
    "ds18b20.GND": [754, 328],
    "ds18b20.DQ":  [804, 304],

    # ADC & RTC Below
    "ads1115.VDD":  [838, 578],
    "ads1115.GND":  [838, 608],
    "ads1115.SDA":  [904, 556],
    "ads1115.SCL":  [964, 556],
    "ads1115.AIN0": [878, 652],
    "ads1115.AIN1": [944, 652],

    "ds3231.VCC": [1070, 622],
    "ds3231.GND": [1070, 602],
    "ds3231.SDA": [1070, 568],
    "ds3231.SCL": [1070, 584],

    # Analog pH / Divider / TDS
    "ph_4502c.VCC": [490, 698],
    "ph_4502c.GND": [540, 698],
    "ph_4502c.PO":  [598, 734],
    "ph_divider.IN":  [644, 734],
    "ph_divider.OUT": [786, 720],
    "ph_divider.GND": [715, 772],
    "tds_sen0244.VCC":  [884, 698],
    "tds_sen0244.GND":  [974, 698],
    "tds_sen0244.AOUT": [944, 698],

    # Relay 2ch
    "relay_2ch.VCC_5V": [1104, 296],
    "relay_2ch.IN1":    [1104, 326],
    "relay_2ch.IN2":    [1104, 356],
    "relay_2ch.GND":    [1104, 376],
    "relay_2ch.COM1":   [1262, 286],
    "relay_2ch.NO1":    [1262, 304],
    "relay_2ch.NC1":    [1262, 320],
    "relay_2ch.COM2":   [1262, 344],
    "relay_2ch.NC2":    [1262, 360],
    "relay_2ch.NO2":    [1262, 376],

    # E-stop & Pumps (textbook parallel flyback diode topology!)
    "estop_la38.IN":  [1306, 215],
    "estop_la38.OUT": [1398, 215],

    "psu_pump1.V_POS":  [1428, 74],
    "psu_pump1.V_NEG":  [1428, 96],
    "pump1_topup.POS":  [1527, 62],
    "pump1_topup.NEG":  [1527, 114],
    "diode_d1.CATHODE": [1472, 159],
    "diode_d1.ANODE":   [1582, 159],

    "psu_pump2.V_POS":  [1428, 288],
    "psu_pump2.V_NEG":  [1428, 310],
    "pump2_circ.POS":   [1527, 276],
    "pump2_circ.NEG":   [1527, 328],
    "diode_d2.CATHODE": [1472, 373],
    "diode_d2.ANODE":   [1582, 373],

    # RS485 & ORP
    "rs485_mod.TXD":     [1104, 434],
    "rs485_mod.RXD":     [1104, 464],
    "rs485_mod.VCC":     [1104, 480],
    "rs485_mod.GND":     [1104, 492],
    "rs485_mod.RS485_A": [1262, 444],
    "rs485_mod.RS485_B": [1262, 466],

    "orp_sensor.RS485_A": [1326, 558],
    "orp_sensor.RS485_B": [1326, 578],
    "orp_sensor.VCC_12V": [1326, 602],
    "orp_sensor.GND_12V": [1326, 618],
}


# Explicit clean orthogonal interior waypoints per wire ID (strictly ordered from -> to!)
WIRE_WAYPOINTS: dict[str, list[list[int]]] = {
    # 24V Lighting
    "W01": [],
    "W02": [],
    "W03": [],
    "W04": [[186, 170], [186, 238]],
    "W05": [[382, 133], [382, 103]],
    "W06": [[382, 133], [382, 169]],
    "W73": [],
    "W07": [[496, 103], [496, 95]],
    "W08": [[496, 169], [496, 161]],
    "W09": [[498, 113], [498, 238]],
    "W10": [[498, 179], [498, 238]],
    "W11": [], "W12": [], "W13": [], "W14": [],

    # 12V Main + DDR-15G-5
    "W15": [], "W16": [],
    "W17": [[192, 392], [192, 472]],
    "W18": [], "W19": [],
    "W20": [],
    "W21": [[412, 405], [412, 472]],
    # Branch A: 12V+/12V- to ORP runs cleanly along the bottom drafting channel!
    # W22: wago_12v_pos.BUS [352,355] -> orp_sensor.VCC_12V [1326,602]
    "W22": [[352, 322], [302, 322], [302, 822], [1296, 822], [1296, 602]],
    # W23: orp_sensor.GND_12V [1326,618] -> wago_12v_neg.BUS [352,472]
    "W23": [[1310, 618], [1310, 842], [352, 842]],

    # Logic Power Buses (+5V / GND / +3.3V)
    "W24": [], "W25": [],
    "W26": [], "W27": [],
    "W28": [],
    # 5V drops cleanly along x=574 (outside wago_5v / wago_gnd_logic / ddr_15g_5)
    "W29": [[634, 328], [574, 328], [574, 678], [490, 678]],
    "W32": [[634, 328], [574, 328], [574, 684], [884, 684]],
    # W34 routes cleanly in the channel between a02yyuw (y=206) and ds18b20 (y=236)
    "W34": [[634, 216], [1082, 216], [1082, 296]],
    # Logic GND drops cleanly along x=640 (bottom) and rises along x=692 (right of wago_5v)
    "W30": [[640, 666], [540, 666]],
    "W31": [[640, 792], [715, 792]],
    "W33": [[640, 666], [974, 666]],
    "W35": [[640, 520], [1074, 520], [1074, 376]],
    "W37": [[640, 608]],
    "W39": [[640, 520], [1042, 520], [1042, 602]],
    "W41": [[702, 403], [702, 336], [754, 336]],
    "W43": [[702, 403], [702, 338], [666, 338], [666, 222], [996, 222]],
    "W45": [[640, 520], [1086, 520], [1086, 492]],
    # 3.3V bus distributes cleanly from wago_3v3 (x=698..812, y=432..456)
    "W36": [[755, 578]],
    "W38": [[755, 662], [1042, 662], [1042, 622]],
    "W40": [[755, 424], [712, 424]],
    # W42 skirts right of ds18b20 (x=804) through x=816 channel
    "W42": [[816, 444], [816, 228], [886, 228]],
    "W44": [[755, 512], [1078, 512], [1078, 480]],

    # Signals
    "W46": [], "W47": [],
    "W48": [[904, 528], [1056, 528], [1056, 568]],
    "W49": [[964, 536], [1046, 536], [1046, 584]],
    "W50": [[822, 314], [822, 304]],
    "W51": [], "W52": [],
    "W53": [], "W54": [],
    "W55": [[1292, 444], [1292, 558]],
    "W56": [[1278, 466], [1278, 578]],
    "W57": [],
    "W58": [[814, 720], [814, 672], [878, 672]],
    "W59": [],

    # Pump Relays & Independent Loops (strictly ordered from -> to, zero overlap in Zone 5!)
    "W60": [], "W61": [],
    # W62: psu_pump1.V_POS [1428,74] -> estop_la38.IN [1306,215]
    "W62": [[1438, 74], [1438, 176], [1292, 176], [1292, 215]],
    # W63: estop_la38.OUT [1398,215] -> relay_2ch.COM1 [1262,286]
    "W63": [[1410, 215], [1410, 248], [1278, 248], [1278, 286]],
    # W64: relay_2ch.NO1 [1262,304] -> pump1_topup.POS [1527,62] (enters TOP vertically)
    "W64": [[1274, 304], [1274, 48], [1527, 48]],
    # W65: pump1_topup.NEG [1527,114] -> psu_pump1.V_NEG [1428,96] (exits BOTTOM vertically)
    "W65": [[1527, 126], [1448, 126], [1448, 96]],
    # W66: diode_d1.CATHODE [1472,159] -> pump1_topup.POS [1527,62] (enters TOP-edge horizontally from left)
    "W66": [[1460, 159], [1460, 62]],
    # W67: diode_d1.ANODE [1582,159] -> pump1_topup.NEG [1527,114] (enters BOTTOM-edge horizontally from right)
    "W67": [[1594, 159], [1594, 114]],
    # W68: psu_pump2.V_POS [1428,288] -> relay_2ch.COM2 [1262,344]
    "W68": [[1438, 288], [1438, 256], [1282, 256], [1282, 344]],
    # W69: relay_2ch.NC2 [1262,360] -> pump2_circ.POS [1527,276] (enters TOP vertically)
    "W69": [[1288, 360], [1288, 262], [1527, 262]],
    # W70: pump2_circ.NEG [1527,328] -> psu_pump2.V_NEG [1428,310] (exits BOTTOM vertically)
    "W70": [[1527, 340], [1448, 340], [1448, 310]],
    # W71: diode_d2.CATHODE [1472,373] -> pump2_circ.POS [1527,276] (enters TOP-edge horizontally from left)
    "W71": [[1460, 373], [1460, 276]],
    # W72: diode_d2.ANODE [1582,373] -> pump2_circ.NEG [1527,328] (enters BOTTOM-edge horizontally from right)
    "W72": [[1594, 373], [1594, 328]],
}


def generate_interactive_html(
    data: dict[str, Any],
    sha: str,
    out_path: Path,
    wokwi_diagram: dict[str, Any] | None = None,
) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    meta = data["metadata"]
    bom_data = load_bom_data()

    payload_json = _safe_json_for_script({
        "metadata": meta,
        "sha256": sha[:12],
        "gnd_domains": data["gnd_domains"],
        "layers": data["layers"],
        "components": data["components"],
        "wires": data["wires"],
        "schematic_boxes": SCHEMATIC_BOXES,
        "schematic_pins": SCHEMATIC_PINS,
        "wire_waypoints": WIRE_WAYPOINTS,
        "wokwi_diagram": wokwi_diagram,
        "bom": bom_data,
    })

    tex_js_path = Path(__file__).resolve().parent.parent / "docs" / "vendor" / "part_textures.js"
    tex_ver = hashlib.sha256(tex_js_path.read_bytes()).hexdigest()[:8] if tex_js_path.is_file() else "v1"
    html = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{meta['project']} — 互動式工程接線圖</title>
<style>
  :root {{
    --font-display: "PingFang TC", "Hiragino Sans CNS", "Microsoft JhengHei UI", "Microsoft JhengHei", "Noto Sans CJK TC", system-ui, sans-serif;
    --font-body: "PingFang TC", "Hiragino Sans CNS", "Microsoft JhengHei UI", "Microsoft JhengHei", "Noto Sans CJK TC", system-ui, sans-serif;
    --font-mono: ui-monospace, "Cascadia Code", "SFMono-Regular", Consolas, monospace;

    --bg: #f1f5f9;
    --paper: #ffffff;
    --surface-alt: #f8fafc;
    --border: #e2e8f0;
    --border-strong: #cbd5e1;
    --ink: #0f172a;
    --muted: #64748b;
    --accent: #0f766e;
    --accent-hover: #0d625b;
    --accent-soft: #f0fdfa;
    --shadow: 0 1px 3px rgba(15, 23, 42, 0.04), 0 10px 26px rgba(15, 23, 42, 0.06);
  }}

  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 0;
    background: var(--bg);
    color: var(--ink);
    font-family: var(--font-body);
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
  }}

  header {{
    background: linear-gradient(135deg, #0f172a 0%, #16243b 100%);
    color: #f8fafc;
    padding: 9px 20px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    border-bottom: 2px solid var(--accent);
  }}
  .header-brand {{
    display: flex;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 10px;
  }}
  header h1 {{
    margin: 0;
    font-family: var(--font-display);
    font-size: 15.5px;
    font-weight: 700;
    letter-spacing: 0.01em;
  }}
  header .sub {{
    font-size: 11px;
    color: #94a3b8;
    font-family: var(--font-mono);
    margin: 0;
  }}
  .header-badges {{ display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }}
  .badge {{
    font-size: 10.5px;
    font-weight: 600;
    padding: 2px 9px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.09);
    border: 1px solid rgba(255, 255, 255, 0.18);
    color: #e2e8f0;
  }}

  /* Primary Top Navigation Bar (above toolbar, impossible to miss) */
  .primary-nav {{
    background: #ffffff;
    border-bottom: 1px solid var(--border-strong);
    padding: 8px 18px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    position: sticky;
    top: 0;
    z-index: 30;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05);
  }}
  .primary-nav .view-tabs {{
    display: flex;
    gap: 6px;
    align-items: center;
    flex-wrap: wrap;
    background: transparent;
    padding: 0;
    border-radius: 0;
    flex: 1 1 auto;
    min-width: 0;
  }}
  .primary-nav .view-tab {{
    padding: 7px 13px;
    border-radius: 9px;
    border: 1.5px solid #e2e8f0;
    background: #f8fafc;
    color: #1e293b;
    font-size: 12.5px;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    transition: all 0.15s ease;
    white-space: nowrap;
  }}
  .primary-nav .view-tab:hover {{
    background: #f0fdfa;
    border-color: var(--accent);
    color: var(--accent);
  }}
  .primary-nav .view-tab.active {{
    background: var(--accent);
    border-color: var(--accent);
    color: #ffffff;
    box-shadow: 0 3px 10px rgba(15, 118, 110, 0.28);
  }}
  .tab-step {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 18px;
    height: 18px;
    border-radius: 999px;
    font-size: 10.5px;
    font-weight: 800;
    background: #e2e8f0;
    color: #0f172a;
    flex: 0 0 auto;
  }}
  .primary-nav .view-tab.active .tab-step {{
    background: rgba(255, 255, 255, 0.24);
    color: #ffffff;
  }}
  .nav-help-btn {{
    flex: 0 0 auto;
    padding: 6px 11px;
    border-radius: 999px;
    border: 1px solid #cbd5e1;
    background: #f8fafc;
    color: #0f172a;
    font-size: 11.5px;
    font-weight: 700;
    white-space: nowrap;
  }}
  .nav-help-btn:hover {{
    border-color: #0284c7;
    background: #e0f2fe;
    color: #0369a1;
  }}

  /* Beginner Onboarding Flow Strip */
  .onboarding-bar {{
    background: linear-gradient(135deg, #f0fdfa 0%, #eff6ff 100%);
    border-bottom: 1px solid #bae6fd;
    padding: 10px 18px;
  }}
  .onboarding-bar.collapsed {{ display: none; }}
  .onboarding-inner {{
    max-width: 2520px;
    margin: 0 auto;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }}
  .onboarding-head {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }}
  .onboarding-title {{
    font-size: 12.5px;
    font-weight: 800;
    color: #0f172a;
  }}
  .onboarding-title span {{
    font-weight: 500;
    color: #334155;
    margin-left: 6px;
  }}
  .onboarding-actions {{
    display: flex;
    gap: 6px;
    align-items: center;
  }}
  .onboarding-start-btn {{
    background: #0284c7;
    border-color: #0284c7;
    color: #fff;
    font-size: 11.5px;
    font-weight: 700;
    padding: 4px 11px;
    border-radius: 7px;
  }}
  .onboarding-start-btn:hover {{ background: #0369a1; border-color: #0369a1; color: #fff; }}
  .onboarding-close-btn {{
    background: #fff;
    border-color: #cbd5e1;
    color: #475569;
    font-size: 11.2px;
    padding: 4px 9px;
    border-radius: 7px;
  }}
  .onboarding-steps {{
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 6px;
  }}
  .ob-step {{
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 2px;
    text-align: left;
    padding: 6px 9px;
    border-radius: 8px;
    border: 1px solid #cbd5e1;
    background: rgba(255, 255, 255, 0.92);
    cursor: pointer;
    transition: all 0.14s ease;
    min-width: 0;
  }}
  .ob-step:hover {{
    border-color: var(--accent);
    background: #ffffff;
    transform: translateY(-1px);
    box-shadow: 0 3px 8px rgba(15, 23, 42, 0.06);
  }}
  .ob-step strong {{
    font-size: 11.4px;
    color: #0f172a;
    white-space: nowrap;
  }}
  .ob-step small {{
    font-size: 10.2px;
    color: #475569;
    line-height: 1.3;
    white-space: normal;
  }}

  .toolbar {{
    background: rgba(248, 250, 252, 0.96);
    border-bottom: 1px solid var(--border);
    padding: 6px 18px;
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    justify-content: space-between;
  }}
  .toolbar-label {{
    font-size: 11px;
    font-weight: 700;
    color: #64748b;
    margin-right: 4px;
    white-space: nowrap;
  }}
  .toolbar.hidden-tab {{
    display: none;
  }}
  .btn-group {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
  button {{
    font-family: var(--font-body);
    font-size: 12px;
    font-weight: 500;
    padding: 5px 11px;
    border-radius: 8px;
    border: 1px solid var(--border-strong);
    background: var(--paper);
    color: var(--ink);
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    transition: all 0.15s ease;
  }}
  button:hover {{ border-color: var(--accent); background: var(--accent-soft); color: var(--accent); }}
  button.active {{ background: var(--accent); border-color: var(--accent); color: #fff; font-weight: 600; box-shadow: 0 2px 6px rgba(15, 118, 110, 0.25); }}
  button .dot {{ width: 8px; height: 8px; border-radius: 50%; display: inline-block; }}

  .workspace {{
    display: grid;
    grid-template-columns: minmax(0, 1fr) 375px;
    gap: 14px;
    padding: 12px 16px;
    max-width: 2520px;
    margin: 0 auto;
  }}
  /* 24" Full HD (1920x1080) & 27" QHD/4K (2560x1440) full-viewport layout */
  @media (min-width: 1440px) {{
    .workspace {{
      grid-template-columns: minmax(0, 1fr) 396px;
      height: calc(100vh - 150px);
      min-height: 620px;
    }}
    body.toolbar-hidden .workspace {{
      height: calc(100vh - 102px);
    }}
    body.onboarding-collapsed .workspace {{
      height: calc(100vh - 144px);
    }}
    body.onboarding-collapsed.toolbar-hidden .workspace {{
      height: calc(100vh - 96px);
    }}
    .canvas-card {{ min-height: 0; height: 100%; }}
    .side-panel {{ height: 100%; min-height: 0; overflow: hidden; }}
    #sideInspectorPanel {{ flex: 0 1 auto; max-height: 48%; }}
    .side-panel.tab-guide #sideGuidePanel {{ flex: 0 1 56%; max-height: 58%; min-height: 180px; }}
    .side-panel.tab-guide #sideInspectorPanel {{ flex: 1 1 0; max-height: none; min-height: 160px; }}
    #sideChecklistPanel {{ flex: 1 1 0; min-height: 180px; }}
    .checklist-list {{ flex: 1 1 auto; max-height: none; min-height: 0; }}
    .inspector-body {{ max-height: none; }}
    footer {{ display: none; }}
  }}
  @media (min-width: 2200px) {{
    body {{ font-size: 14px; }}
    .workspace {{
      grid-template-columns: minmax(0, 1fr) 440px;
      gap: 16px;
      padding: 14px 20px;
      height: calc(100vh - 98px);
    }}
    body.toolbar-hidden .workspace {{
      height: calc(100vh - 50px);
    }}
    .view-tab {{ font-size: 13px; padding: 6px 14px; }}
    .wire-row {{ font-size: 12.5px; }}
  }}

  .canvas-card {{
    background: var(--paper);
    border: 1px solid var(--border);
    border-radius: 14px;
    box-shadow: var(--shadow);
    overflow: hidden;
    display: flex;
    flex-direction: column;
    min-height: 600px;
  }}
  .canvas-card:fullscreen {{
    border-radius: 0;
    width: 100vw;
    height: 100vh;
  }}
  .canvas-head {{
    padding: 8px 14px;
    background: var(--surface-alt);
    border-bottom: 1px solid var(--border);
    font-size: 11.5px;
    color: var(--muted);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
  }}
  .svg-stage {{
    position: relative;
    flex: 1;
    overflow: hidden;
    background: #eef2f6;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 8px;
    cursor: default;
    touch-action: none;
    -webkit-user-select: none;
    user-select: none;
  }}
  .svg-stage.panning {{ cursor: grabbing !important; }}
  svg#diagram {{
    width: 100%;
    height: 100%;
    max-height: 100%;
    display: block;
    background: #ffffff;
    border: 1px solid #cbd5e1;
    box-shadow: 0 2px 12px rgba(15, 23, 42, 0.06);
    user-select: none;
    -webkit-user-select: none;
    touch-action: none;
  }}
  .hud-2d-tip {{
    position: absolute;
    bottom: 10px;
    left: 12px;
    font-size: 11px;
    color: #334155;
    background: rgba(255, 255, 255, 0.92);
    border: 1px solid rgba(148, 163, 184, 0.5);
    border-radius: 6px;
    padding: 4px 9px;
    pointer-events: none;
    z-index: 6;
  }}

  .comp-group {{ cursor: pointer; transition: opacity 0.14s ease; }}
  .comp-group rect.body {{ transition: stroke-width 0.14s ease, filter 0.14s ease; }}
  .comp-group:hover rect.body,
  .comp-group.selected rect.body {{
    stroke-width: 2.6px;
    filter: drop-shadow(0 0 5px rgba(15, 107, 122, 0.4));
  }}
  .wire-path {{
    fill: none;
    stroke-linecap: round;
    stroke-linejoin: round;
    cursor: pointer;
    transition: opacity 0.14s ease, stroke-width 0.14s ease;
  }}
  .wire-hit {{ fill: none; stroke: transparent; stroke-width: 10px; cursor: pointer; }}
  .wire-path.dimmed {{ opacity: 0.08; }}
  .comp-group.dimmed {{ opacity: 0.25; }}
  .wire-path.highlight {{
    stroke-width: 3.6px !important;
    opacity: 1 !important;
    stroke-dasharray: 8 5;
    animation: flow 0.75s linear infinite;
  }}
  @keyframes flow {{ to {{ stroke-dashoffset: -13; }} }}

  .side-panel {{ display: flex; flex-direction: column; gap: 14px; min-height: 0; }}
  .panel {{
    background: var(--paper);
    border: 1px solid var(--border);
    border-radius: 14px;
    box-shadow: var(--shadow);
    overflow: hidden;
    display: flex;
    flex-direction: column;
    min-height: 0;
  }}
  .panel-title {{
    flex: 0 0 auto;
    padding: 10px 14px;
    background: var(--surface-alt);
    border-bottom: 1px solid var(--border);
    font-weight: 700;
    font-size: 13px;
    letter-spacing: 0.01em;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .inspector-body {{
    flex: 1 1 auto;
    min-height: 0;
    max-height: 360px;
    overflow-y: auto;
    padding: 13px 15px;
    font-size: 12.5px;
    line-height: 1.55;
    scrollbar-width: thin;
    scrollbar-color: #cbd5e1 transparent;
  }}
  .checklist-list,
  .side-guide-panel,
  .wk-guide-body {{
    scrollbar-width: thin;
    scrollbar-color: #cbd5e1 transparent;
  }}
  .kv {{ display: grid; grid-template-columns: 78px 1fr; gap: 4px 10px; font-size: 11.8px; margin: 8px 0; }}
  .kv dt {{ color: var(--muted); font-weight: 600; }}
  .kv dd {{ margin: 0; font-family: var(--font-mono); word-break: break-word; }}
  .note-box {{
    margin-top: 8px;
    padding: 8px 11px;
    border-radius: 8px;
    background: #fefce8;
    border: 1px solid #fde047;
    font-size: 11.8px;
    color: #713f12;
  }}
  .pin-table {{ width: 100%; border-collapse: collapse; font-size: 10.8px; margin-top: 8px; }}
  .pin-table th, .pin-table td {{ border: 1px solid #e2e8f0; padding: 3px 6px; text-align: left; }}
  .pin-table th {{ background: #f8fafc; font-weight: 700; color: #334155; }}
  .rel-wire {{
    display: inline-block;
    font-family: var(--font-mono);
    font-size: 10.5px;
    padding: 2px 7px;
    margin: 2px 4px 2px 0;
    border-radius: 6px;
    background: #f1f5f9;
    border: 1px solid #cbd5e1;
    cursor: pointer;
    transition: all 0.12s ease;
  }}
  .rel-wire:hover {{ background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }}

  .checklist-controls {{
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 8px;
  }}
  .search-input {{
    width: 100%;
    padding: 7px 10px;
    border: 1px solid var(--border-strong);
    border-radius: 8px;
    font-size: 12px;
    font-family: var(--font-body);
    outline: none;
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
  }}
  .search-input:focus {{
    border-color: var(--accent);
    box-shadow: 0 0 0 3px rgba(15, 118, 110, 0.12);
  }}
  .progress-wrap {{ height: 7px; background: #e2e8f0; border-radius: 999px; overflow: hidden; }}
  .progress-bar {{ height: 100%; width: 0%; background: linear-gradient(90deg, #0f766e, #16a34a); transition: width 0.2s ease; }}
  .checklist-list {{ max-height: 410px; overflow-y: auto; padding: 6px 8px; }}
  .wire-row {{
    display: grid;
    grid-template-columns: 20px 44px 1fr;
    gap: 7px;
    align-items: start;
    padding: 6px 8px;
    border-radius: 8px;
    border: 1px solid transparent;
    cursor: pointer;
    font-size: 11.5px;
    transition: background 0.12s ease, border-color 0.12s ease;
  }}
  .wire-row:hover {{ background: var(--surface-alt); border-color: var(--border); }}
  .wire-row.active {{ background: var(--accent-soft); border-color: var(--accent); }}
  .wire-row.checked {{ opacity: 0.58; }}
  .wire-row.checked .w-route {{ text-decoration: line-through; }}
  .w-id {{
    font-family: var(--font-mono);
    font-weight: 700;
    font-size: 10.5px;
    padding: 1px 4px;
    border-radius: 4px;
    color: #fff;
    text-align: center;
  }}
  .w-route {{ font-family: var(--font-mono); font-size: 10.5px; color: var(--ink); }}
  .w-meta {{ font-size: 10.5px; color: var(--muted); margin-top: 1px; }}

  footer {{
    text-align: center;
    font-size: 11px;
    color: var(--muted);
    padding: 8px 14px 18px;
  }}
  @media (max-width: 1120px) {{
    .primary-nav {{ padding: 7px 12px; flex-wrap: nowrap; overflow-x: auto; -webkit-overflow-scrolling: touch; scrollbar-width: none; }}
    .primary-nav::-webkit-scrollbar {{ display: none; }}
    .primary-nav .view-tabs {{ flex-wrap: nowrap; flex-shrink: 0; }}
    .onboarding-bar {{ padding: 9px 12px; }}
    .onboarding-steps {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
    .workspace {{
      grid-template-columns: 1fr;
      padding: 10px 12px;
      gap: 12px;
    }}
    .canvas-card {{ min-height: 0; }}
    .svg-stage {{ flex: 0 0 auto; min-height: 420px; height: 56vh; max-height: 620px; }}
    .inspector-body {{ max-height: 320px; }}
    .checklist-list {{ max-height: 360px; }}
  }}
  @media (max-width: 640px) {{
    header {{ padding: 8px 12px; gap: 6px; }}
    header h1 {{ font-size: 13.8px; line-height: 1.3; }}
    header .sub {{ font-size: 10px; }}
    .header-badges {{ gap: 4px; }}
    .badge {{ font-size: 9.8px; padding: 1.5px 7px; }}
    .primary-nav {{ padding: 6px 8px; gap: 6px; }}
    .primary-nav .view-tab {{ padding: 6px 10px; font-size: 11.6px; border-radius: 8px; }}
    .tab-step {{ width: 16px; height: 16px; font-size: 9.8px; }}
    .nav-help-btn {{ font-size: 10.8px; padding: 5px 9px; }}
    .onboarding-bar {{ padding: 8px 10px; }}
    .onboarding-title {{ font-size: 11.8px; }}
    .onboarding-title span {{ display: block; margin: 2px 0 0; font-size: 10.8px; }}
    .onboarding-steps {{ grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 5px; }}
    .ob-step {{ padding: 6px 8px; }}
    .ob-step strong {{ font-size: 11px; }}
    .ob-step small {{ font-size: 9.8px; }}
    .toolbar {{
      padding: 6px 10px;
      gap: 6px;
      flex-wrap: nowrap;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
    }}
    .toolbar::-webkit-scrollbar {{ display: none; }}
    .toolbar .btn-group {{ flex-wrap: nowrap; flex-shrink: 0; }}
    button {{ min-height: 32px; font-size: 11.5px; padding: 5px 9px; white-space: nowrap; }}
    .workspace {{ padding: 8px; gap: 10px; }}
    .canvas-card {{ border-radius: 10px; min-height: 0; }}
    .canvas-head {{
      padding: 6px 10px;
      gap: 4px;
      flex-direction: row;
      align-items: center;
      justify-content: space-between;
    }}
    #statusSummary {{ font-size: 10.5px; padding: 0 2px; }}
    .svg-stage {{ flex: 0 0 auto; min-height: 290px; height: 48vh; max-height: 420px; padding: 4px; }}
    .hud-2d-tip {{ display: none; }}
    .panel {{ border-radius: 10px; }}
    .panel-title {{ padding: 8px 12px; font-size: 12.5px; }}
    .inspector-body {{ padding: 10px 12px; max-height: 280px; }}
    .checklist-list {{ max-height: 320px; }}
    .kv {{ grid-template-columns: 70px 1fr; font-size: 11.4px; }}
    footer {{ font-size: 10.2px; padding: 6px 10px 14px; }}
  }}
{BOM_TAB_CSS}
{THREE_TAB_CSS}
{SAFETY_TAB_CSS}
{WOKWI_TAB_CSS}
{GUIDE_TAB_CSS}
{TOUR_CSS}
</style>
</head>
<body>
<header>
  <div class="header-brand">
    <h1>{meta['project']} — 互動式工程手冊（盒 B）</h1>
    <div class="sub">SSOT rev {meta['revision']} · sha256:{sha[:12]}</div>
  </div>
  <div class="header-badges">
    <span class="badge">SSOT 自動生成</span>
    <span class="badge">DDR-15G-5 + 3.3V 共地</span>
    <span class="badge">補水 NO / 循環 NC</span>
  </div>
</header>

<nav class="primary-nav" aria-label="主要功能分頁">
  <div class="view-tabs" role="tablist">
    <button type="button" class="view-tab" data-tab="bom" role="tab"><span class="tab-step">1</span>採購清單</button>
    <button type="button" class="view-tab active" data-tab="2d" role="tab"><span class="tab-step">2</span>2D 原理圖</button>
    <button type="button" class="view-tab" data-tab="3d" role="tab"><span class="tab-step">3</span>3D 裝箱圖</button>
    <button type="button" class="view-tab" data-tab="safety" role="tab"><span class="tab-step">4</span>安全核對</button>
    <button type="button" class="view-tab" data-tab="guide" role="tab"><span class="tab-step">5</span>施工導覽</button>
    <button type="button" class="view-tab" data-tab="wokwi" role="tab"><span class="tab-step">6</span>模擬測試</button>
  </div>
  <button type="button" class="nav-tour-btn" id="btnStartPageTour" title="啟動本頁聚光燈互動教學"><span class="nav-tour-dot"></span>？本頁導覽</button>
</nav>

<section class="onboarding-bar" id="onboardingBar" aria-label="新手 6 步導覽">
  <div class="onboarding-inner">
    <div class="onboarding-head">
      <div class="onboarding-title">👋 第一次使用？<span>照著 1 → 6 順序看最快上手，點擊任一步即可切換：</span></div>
      <div class="onboarding-actions">
        <button type="button" class="onboarding-start-btn" id="btnObTour">✨ 互動教學</button>
        <button type="button" class="onboarding-start-btn" id="btnObStart" style="background:#0f766e;border-color:#0f766e">由第 1 步開始 →</button>
        <button type="button" class="onboarding-close-btn" id="btnObClose">收起導覽</button>
      </div>
    </div>
    <div class="onboarding-steps">
      <button type="button" class="ob-step" data-ob-tab="bom"><strong>1. 採購清單 (BOM)</strong><small>核對買咩零件、價錢與收貨勾選</small></button>
      <button type="button" class="ob-step" data-ob-tab="2d"><strong>2. 2D 原理圖</strong><small>看懂電源與訊號點樣接線</small></button>
      <button type="button" class="ob-step" data-ob-tab="3d"><strong>3. 3D 裝箱圖</strong><small>對照控制箱內實物擺位與走線</small></button>
      <button type="button" class="ob-step" data-ob-tab="safety"><strong>4. 安全核對</strong><small>上電前必讀：電阻、分壓與量電 SOP</small></button>
      <button type="button" class="ob-step" data-ob-tab="guide"><strong>5. 施工導覽</strong><small>跟住圖解步驟逐件裝箱驗收</small></button>
      <button type="button" class="ob-step" data-ob-tab="wokwi"><strong>6. 模擬測試</strong><small>無硬體都可試開關與斷電保護</small></button>
    </div>
  </div>
</section>

<div class="toolbar" id="mainToolbar">
  <div class="btn-group" id="layerFilters"><span class="toolbar-label">圖層篩選：</span></div>
  <div class="btn-group">
    <button type="button" id="btnZoomOut">－ 縮小</button>
    <button type="button" id="btnZoomReset">100%</button>
    <button type="button" id="btnZoomIn">＋ 放大</button>
    <button type="button" id="btnClearSel">清除選取</button>
    <button type="button" id="btnFullscreen">⛶ 全螢幕檢視</button>
  </div>
</div>

<main class="workspace">
  <section class="canvas-card" id="canvasCard">
    <div class="canvas-head">
      <span id="currentTabLabel" style="font-weight:700;color:#0f172a;font-size:12px">📐 2D 工程原理圖 · 點選零件或電線查看說明</span>
      <span id="statusSummary"></span>
    </div>
{BOM_TAB_HTML}
    <div class="svg-stage" id="svgStage">
      <svg id="diagram" viewBox="0 0 1620 900" xmlns="http://www.w3.org/2000/svg"></svg>
      <div class="hud-2d-tip">操作：<strong>左鍵／點一下選取</strong> · <strong>中鍵／右鍵／單指拖曳平移</strong> · <strong>滾輪／雙指捏合縮放</strong> · 中鍵雙擊重置</div>
    </div>
{THREE_TAB_HTML}
{SAFETY_TAB_HTML}
{WOKWI_TAB_HTML}
{GUIDE_TAB_HTML}
  </section>

  <aside class="side-panel">
{GUIDE_SIDEBAR_HTML}
{WOKWI_SIDEBAR_HTML}
    <section class="panel" id="sideInspectorPanel">
      <div class="panel-title">
        <span>零件／電線解說面板</span>
        <span id="inspectorTag" style="font-size:11px;color:#475569;font-family:var(--font-mono)"></span>
      </div>
      <div class="inspector-body" id="inspector">
        <div style="color:#475569;font-size:12px">懸停或點擊左側原理圖上的任一零件方塊、符號或電線，即可標示完整迴路並檢視耐壓與安全備註。</div>
      </div>
      <div style="padding:7px 10px;border-top:1px solid #e2e8f0;background:#f8fafc;font-size:10.8px;line-height:1.48;color:#334155">
        <div style="font-weight:800;color:#0f172a;margin-bottom:3px">🎨 箱內駁線配色標準（22AWG 矽膠軟線）</div>
        <div style="display:grid;grid-template-columns:auto 1fr;gap:2px 7px;align-items:center">
          <span style="display:inline-flex;align-items:center;gap:4px;font-weight:700"><span style="width:9px;height:9px;border-radius:2px;background:#dc2626;display:inline-block"></span>紅</span><span>+12V / +5V / +3.3V 正極</span>
          <span style="display:inline-flex;align-items:center;gap:4px;font-weight:700"><span style="width:9px;height:9px;border-radius:2px;background:#1e293b;display:inline-block"></span>黑</span><span>GND 負極／共地</span>
          <span style="display:inline-flex;align-items:center;gap:4px;font-weight:700"><span style="width:9px;height:9px;border-radius:2px;background:#eab308;display:inline-block;border:1px solid #ca8a04"></span>黃</span><span>類比訊號（pH / TDS / 分壓線）</span>
          <span style="display:inline-flex;align-items:center;gap:4px;font-weight:700"><span style="width:9px;height:9px;border-radius:2px;background:linear-gradient(90deg,#2563eb 50%,#16a34a 50%);display:inline-block"></span>藍／綠</span><span>數位訊號（1-Wire / I²C / UART / RS485）</span>
          <span style="display:inline-flex;align-items:center;gap:4px;font-weight:700"><span style="width:9px;height:9px;border-radius:2px;background:linear-gradient(90deg,#ffffff 50%,#f97316 50%);display:inline-block;border:1px solid #cbd5e1"></span>白／橙</span><span>繼電器控制／輔助訊號</span>
        </div>
      </div>
    </section>

    <section class="panel" id="sideChecklistPanel">
      <div class="panel-title">
        <span>W 表裝箱勾選清單</span>
        <span id="progressText" style="font-size:11px;font-family:var(--font-mono);color:#0f6b7a">0 / 0</span>
      </div>
      <div class="checklist-controls">
        <div class="progress-wrap"><div class="progress-bar" id="progressBar"></div></div>
        <input type="text" class="search-input" id="searchInput" placeholder="搜尋線號、元件、顏色或備註（例：W64、NO、分壓）">
        <div class="btn-group">
          <button type="button" id="btnExport">⬇ 匯出進度</button>
          <button type="button" id="btnImport">⬆ 匯入進度</button>
          <button type="button" id="btnResetCheck">重設</button>
          <input type="file" id="importFile" accept=".json,application/json" style="display:none">
        </div>
      </div>
      <div class="checklist-list" id="checklist"></div>
    </section>
  </aside>
</main>

<footer>
  浸信會呂明才中學珍珠學會 · 由 <code>scripts/generate_all.py</code> 自已驗證的 <code>hardware/wiring.yaml</code> 單一真相來源自動生成（含離線本地 Three.js 3D 視圖）
</footer>
{TOUR_HTML}

<script src="vendor/three.min.js"></script>
<script src="vendor/part_textures.js?v={tex_ver}"></script>
<script>
const DATA = {payload_json};
const STORAGE_KEY = "pearl_tank_boxB_checklist_v1";
const SVG_NS = "http://www.w3.org/2000/svg";

let activeLayer = "all";
let selectedComp = null;
let selectedWire = null;
let zoomLevel = 1;
let checkedMap = {{}};

try {{
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved) checkedMap = JSON.parse(saved) || {{}};
}} catch (_) {{}}

function saveChecked() {{
  try {{ localStorage.setItem(STORAGE_KEY, JSON.stringify(checkedMap)); }} catch (_) {{}}
}}

function el(tag, attrs = {{}}, parent = null) {{
  const node = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  if (parent) parent.appendChild(node);
  return node;
}}

function esc(s) {{
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}}

function getBox(cid) {{
  return DATA.schematic_boxes[cid] || DATA.components[cid].layout;
}}

function getPinXY(ref) {{
  if (DATA.schematic_pins[ref]) return DATA.schematic_pins[ref];
  const [cid] = ref.split(".");
  const b = getBox(cid);
  return [b.x + b.w / 2, b.y + b.h / 2];
}}

function buildWirePath(w) {{
  const pts = [getPinXY(w.from), ...(DATA.wire_waypoints[w.id] || []), getPinXY(w.to)];
  return pts.map((p, i) => `${{i === 0 ? "M" : "L"}} ${{p[0]}} ${{p[1]}}`).join(" ");
}}

function drawFuseSymbol(g, b) {{
  const cy = b.y + b.h / 2;
  el("line", {{ x1: b.x, y1: cy, x2: b.x + 14, y2: cy, stroke: "#0f172a", "stroke-width": 1.6 }}, g);
  el("rect", {{ x: b.x + 14, y: cy - 8, width: b.w - 28, height: 16, fill: "#fff", stroke: "#0f172a", "stroke-width": 1.5 }}, g);
  el("line", {{ x1: b.x + 14, y1: cy, x2: b.x + b.w - 14, y2: cy, stroke: "#0f172a", "stroke-width": 1.2 }}, g);
  el("line", {{ x1: b.x + b.w - 14, y1: cy, x2: b.x + b.w, y2: cy, stroke: "#0f172a", "stroke-width": 1.6 }}, g);
}}

function drawBulbSymbol(g, b, fill) {{
  const cx = b.x + b.w / 2;
  const cy = b.y + b.h / 2;
  el("circle", {{ cx, cy, r: 13, fill, stroke: "#0f172a", "stroke-width": 1.4 }}, g);
  el("line", {{ x1: cx - 9, y1: cy - 9, x2: cx + 9, y2: cy + 9, stroke: "#0f172a", "stroke-width": 1.2 }}, g);
  el("line", {{ x1: cx + 9, y1: cy - 9, x2: cx - 9, y2: cy + 9, stroke: "#0f172a", "stroke-width": 1.2 }}, g);
}}

function drawSwitchSymbol(g, b) {{
  // NC (Normally Closed) contact bar for LXW20-11M door switch (22+ IN -> 21- OUT: door open = light ON)
  const cy = b.y + b.h / 2;
  el("line", {{ x1: b.x, y1: cy, x2: b.x + 22, y2: cy, stroke: "#0f172a", "stroke-width": 1.5 }}, g);
  el("circle", {{ cx: b.x + 22, cy, r: 3, fill: "#fff", stroke: "#0f172a", "stroke-width": 1.4 }}, g);
  el("line", {{ x1: b.x + 25, y1: cy, x2: b.x + b.w - 25, y2: cy - 3, stroke: "#0f172a", "stroke-width": 1.7 }}, g);
  el("line", {{ x1: b.x + b.w - 22, y1: cy - 8, x2: b.x + b.w - 22, y2: cy, stroke: "#0f172a", "stroke-width": 1.2 }}, g);
  el("circle", {{ cx: b.x + b.w - 22, cy, r: 3, fill: "#fff", stroke: "#0f172a", "stroke-width": 1.4 }}, g);
  el("line", {{ x1: b.x + b.w - 22, y1: cy, x2: b.x + b.w, y2: cy, stroke: "#0f172a", "stroke-width": 1.5 }}, g);
  el("text", {{ x: b.x + 12, y: cy + 13, "font-size": 7.5, fill: "#b91c1c", "font-weight": 700 }}, g).textContent = "22+";
  el("text", {{ x: b.x + b.w - 28, y: cy + 13, "font-size": 7.5, fill: "#1e293b", "font-weight": 700 }}, g).textContent = "21-";
  el("text", {{ x: b.x + b.w / 2, y: cy - 9, "text-anchor": "middle", "font-size": 7.5, fill: "#1d4ed8", "font-weight": 700 }}, g).textContent = "NC";
}}

function drawDiodeSymbol(g, b) {{
  const cx = b.x + b.w / 2;
  const cy = b.y + b.h / 2;
  el("line", {{ x1: b.x, y1: cy, x2: cx - 10, y2: cy, stroke: "#0f172a", "stroke-width": 1.4 }}, g);
  el("polygon", {{ points: `${{cx + 10}},${{cy - 8}} ${{cx + 10}},${{cy + 8}} ${{cx - 10}},${{cy}}`, fill: "#e11d48", stroke: "#0f172a", "stroke-width": 1.2 }}, g);
  el("line", {{ x1: cx - 10, y1: cy - 9, x2: cx - 10, y2: cy + 9, stroke: "#0f172a", "stroke-width": 2.2 }}, g);
  el("line", {{ x1: cx + 10, y1: cy, x2: b.x + b.w, y2: cy, stroke: "#0f172a", "stroke-width": 1.4 }}, g);
}}

function renderDiagram() {{
  const svg = document.getElementById("diagram");
  svg.innerHTML = "";

  // Subtle drafting grid
  const defs = el("defs", {{}}, svg);
  const pat = el("pattern", {{ id: "draftGrid", width: 24, height: 24, patternUnits: "userSpaceOnUse" }}, defs);
  el("circle", {{ cx: 1, cy: 1, r: 0.7, fill: "#e2e8f0" }}, pat);
  el("rect", {{ x: 0, y: 0, width: 1620, height: 900, fill: "url(#draftGrid)" }}, svg);

  // Outer drafting border
  el("rect", {{ x: 14, y: 14, width: 1592, height: 872, fill: "none", stroke: "#334155", "stroke-width": 2 }}, svg);
  el("rect", {{ x: 20, y: 20, width: 1580, height: 860, fill: "none", stroke: "#94a3b8", "stroke-width": 0.8 }}, svg);

  // Clean Zone Headers (very light framing, like clean schematic sheets)
  const zones = [
    {{ x: 32, y: 34, w: 716, h: 222, label: "① 24V 獨立燈光迴路（與邏輯完全電氣分離；Fuse→24V+ 分線排→並聯指示燈）", color: "#6d28d9", bg: "#faf5ff" }},
    {{ x: 32, y: 286, w: 546, h: 214, label: "② 12V 主電源與單一隔離 DDR-15G-5（取消 DDR-15G-3.3）", color: "#b45309", bg: "#fffbeb" }},
    {{ x: 756, y: 106, w: 306, h: 406, label: "③ ESP32-S3 與上方感測器（3.3V 共地）", color: "#0f4c5c", bg: "#f8fafc" }},
    {{ x: 432, y: 534, w: 800, h: 268, label: "④ 類比水質前端（ADS1115 3.3V + pH 2:1 分壓保護 + TDS）", color: "#1d4ed8", bg: "#f8fafc" }},
    {{ x: 1086, y: 34, w: 516, h: 478, label: "⑤ 水泵安全繼電器（K1=NO / K2=NC）與 TTL TO RS485 (C)", color: "#0f766e", bg: "#f0fdfa" }},
  ];
  zones.forEach(z => {{
    el("rect", {{
      x: z.x, y: z.y, width: z.w, height: z.h, rx: 6,
      fill: z.bg, stroke: z.color, "stroke-width": 0.9, "stroke-dasharray": "5 4", opacity: 0.72
    }}, svg);
    el("text", {{
      x: z.x + 10, y: z.y + 16, fill: z.color, "font-size": 10.2, "font-weight": 700,
      "paint-order": "stroke", stroke: "#ffffff", "stroke-width": 3, "stroke-linejoin": "round"
    }}, svg).textContent = z.label;
  }});

  // Bottom Channel Label (Branch A: 12V direct to ORP)
  el("text", {{ x: 420, y: 816, fill: "#92400e", "font-size": 10, "font-weight": 700 }}, svg).textContent =
    "支路 A：+12V / 12V_GND 直供在線 ORP 電極（底部獨立通道，不與邏輯共地）";

  // Wires layer (clean orthogonal lines)
  const wireLayer = el("g", {{ id: "wiresLayer" }}, svg);
  const compLayer = el("g", {{ id: "compsLayer" }}, svg);

  DATA.wires.forEach(w => {{
    const d = buildWirePath(w);
    const p = el("path", {{
      d,
      stroke: w.color_hex,
      "stroke-width": w.layer === "power_12v" || w.layer === "light_24v" ? 2.0 : 1.7,
      opacity: 0.84,
      class: "wire-path",
      "data-wid": w.id,
      "data-layer": w.layer,
      "data-from": w.from.split(".")[0],
      "data-to": w.to.split(".")[0]
    }}, wireLayer);
    const hit = el("path", {{ d, class: "wire-hit", "data-wid": w.id }}, wireLayer);
    const onEnter = () => highlightWire(w.id, false);
    const onLeave = () => applyFilters();
    const onClick = (ev) => {{
      ev.stopPropagation();
      selectedComp = null;
      selectedWire = w.id;
      applyFilters();
      showWireInspector(w);
    }};
    hit.addEventListener("mouseenter", onEnter);
    hit.addEventListener("mouseleave", onLeave);
    hit.addEventListener("click", onClick);
    p.addEventListener("click", onClick);
  }});

  // Components layer
  for (const [cid, c] of Object.entries(DATA.components)) {{
    const b = getBox(cid);
    const lc = DATA.layers[c.layer]?.color || "#0f172a";
    const g = el("g", {{ class: "comp-group", "data-cid": cid, "data-layer": c.layer }}, compLayer);

    el("rect", {{
      x: b.x, y: b.y, width: b.w, height: b.h, rx: 4,
      fill: "#ffffff", stroke: "#0f172a", "stroke-width": 1.5, class: "body"
    }}, g);
    // Thin top colored band
    el("rect", {{ x: b.x, y: b.y, width: b.w, height: 4, rx: 2, fill: lc }}, g);

    // Special schematic symbols inside components
    if (cid === "fuse_24v" || cid === "fuse_12v") {{
      drawFuseSymbol(g, b);
      el("text", {{ x: b.x + b.w / 2, y: b.y - 5, "text-anchor": "middle", fill: "#0f172a", "font-size": 10.5, "font-weight": 700 }}, g).textContent = "2A Fuse";
    }} else if (cid === "led_ind_24v" || cid === "led_ind_12v") {{
      drawBulbSymbol(g, b, cid === "led_ind_24v" ? "#e9d5ff" : "#bbf7d0");
      el("text", {{ x: b.x + b.w / 2, y: b.y + b.h + 12, "text-anchor": "middle", fill: "#334155", "font-size": 9, "font-weight": 700 }}, g).textContent = "並聯指示燈";
    }} else if (cid === "sw_light_1" || cid === "sw_light_2") {{
      drawSwitchSymbol(g, b);
      el("text", {{ x: b.x + b.w / 2, y: b.y - 4, "text-anchor": "middle", fill: "#0f172a", "font-size": 9.5, "font-weight": 700 }}, g).textContent = c.name;
    }} else if (cid === "diode_d1" || cid === "diode_d2") {{
      drawDiodeSymbol(g, b);
      el("text", {{ x: b.x + b.w / 2, y: b.y + b.h + 11, "text-anchor": "middle", fill: "#be123c", "font-size": 8.8, "font-weight": 700 }}, g).textContent = "1N5408 續流";
    }} else if (cid === "ph_divider") {{
      el("text", {{ x: b.x + b.w / 2, y: b.y + 18, "text-anchor": "middle", fill: "#0f172a", "font-size": 10.5, "font-weight": 700 }}, g).textContent = "2:1 電阻分壓器";
      // Rtop & Rbot symbol
      el("line", {{ x1: b.x, y1: b.y + 36, x2: b.x + 26, y2: b.y + 36, stroke: "#0f172a", "stroke-width": 1.4 }}, g);
      el("rect", {{ x: b.x + 26, y: b.y + 29, width: 34, height: 14, fill: "#fef9c3", stroke: "#0f172a", "stroke-width": 1.2 }}, g);
      el("text", {{ x: b.x + 43, y: b.y + 39, "text-anchor": "middle", "font-size": 8.5, "font-family": "var(--font-mono)" }}, g).textContent = "10k";
      el("line", {{ x1: b.x + 60, y1: b.y + 36, x2: b.x + b.w, y2: b.y + 36, stroke: "#0f172a", "stroke-width": 1.4 }}, g);
      el("line", {{ x1: b.x + 71, y1: b.y + 36, x2: b.x + 71, y2: b.y + 46, stroke: "#0f172a", "stroke-width": 1.4 }}, g);
      el("rect", {{ x: b.x + 64, y: b.y + 46, width: 14, height: 22, fill: "#fef9c3", stroke: "#0f172a", "stroke-width": 1.2 }}, g);
      el("text", {{ x: b.x + 86, y: b.y + 60, "font-size": 8.5, "font-family": "var(--font-mono)" }}, g).textContent = "10k";
      el("line", {{ x1: b.x + 71, y1: b.y + 68, x2: b.x + 71, y2: b.y + b.h, stroke: "#0f172a", "stroke-width": 1.4 }}, g);
    }} else {{
      const isBus = cid.startsWith("wago_");
      const hasBottomBadge = ["ds18b20", "ads1115", "rs485_mod", "ph_4502c", "ddr_15g_5"].includes(cid);
      const titleText = isBus ? c.name.replace("221-415 端子 ", "221 ") : c.name;
      const baseTitleFs = isBus ? 9.2 : (b.w < 105 ? 9.8 : 11.2);
      const titleUnits = [...titleText].reduce((acc, ch) => acc + (ch.charCodeAt(0) > 127 ? 1.75 : 1.0), 0);
      const titleFontSize = Math.max(7.5, Math.min(baseTitleFs, +((b.w - 10) / (titleUnits * 0.59)).toFixed(1)));
      const titleY = isBus ? b.y + 16 : (cid === "esp32_s3" ? b.y + 38 : (cid === "ds18b20" ? b.y + 17 : (b.h < 50 ? b.y + 25 : b.y + 22)));
      const titleAttrs = {{
        x: b.x + b.w / 2,
        y: titleY,
        "text-anchor": "middle",
        fill: "#0f172a",
        "font-size": titleFontSize,
        "font-weight": 700
      }};
      if (isBus) {{
        titleAttrs["paint-order"] = "stroke";
        titleAttrs.stroke = "#ffffff";
        titleAttrs["stroke-width"] = 3.2;
        titleAttrs["stroke-linejoin"] = "round";
      }}
      el("text", titleAttrs, g).textContent = titleText;

      if (!isBus && b.h >= 54) {{
        const subFontSize = b.w < 120 ? 7.2 : 7.5;
        const maxUnits = (b.w - 14) / (subFontSize * 0.60);
        const lines = [];
        let cur = "";
        let curU = 0;
        let truncated = false;
        for (const ch of c.part_number) {{
          const u = ch.charCodeAt(0) > 127 ? 1.75 : 1.0;
          if (curU + u > maxUnits && cur.length > 0) {{
            if (hasBottomBadge) {{
              truncated = true;
              break;
            }}
            if (lines.length < 1) {{
              lines.push(cur);
              cur = ch;
              curU = u;
              continue;
            }}
            truncated = true;
            break;
          }}
          cur += ch;
          curU += u;
        }}
        if (cur) lines.push(truncated ? cur.slice(0, Math.max(1, cur.length - 1)) + "…" : cur);
        const subY = cid === "esp32_s3" ? b.y + 52 : (cid === "ds18b20" ? b.y + 29 : b.y + 34);
        const subEl = el("text", {{
          x: b.x + b.w / 2, y: subY, "text-anchor": "middle",
          fill: "#475569", "font-size": subFontSize, "font-family": "var(--font-mono)"
        }}, g);
        lines.forEach((ln, li) => {{
          const ts = el("tspan", {{ x: b.x + b.w / 2, dy: li === 0 ? 0 : (subFontSize + 1.5) }}, subEl);
          ts.textContent = ln;
        }});
        el("title", {{}}, subEl).textContent = c.part_number;
      }}
    }}

    // Extra clean pin labels inside ESP32-S3 block (like hand-drawn schematic!)
    if (cid === "esp32_s3") {{
      const labels = [
        [b.x + 8, 318, "start", "IO13 (1W)"],
        [b.x + 8, 357, "start", "5V IN"],
        [b.x + 8, 407, "start", "GND"],
        [b.x + 8, 448, "start", "3V3 OUT"],
        [916, b.y + 16, "middle", "IO5(RX)"],
        [976, b.y + 16, "middle", "IO6(TX)"],
        [904, b.y + b.h - 8, "middle", "IO8(SDA)"],
        [964, b.y + b.h - 8, "middle", "IO9(SCL)"],
        [b.x + b.w - 8, 330, "end", "IO21(IN1)"],
        [b.x + b.w - 8, 360, "end", "IO38(IN2)"],
        [b.x + b.w - 8, 438, "end", "IO14(TX2)"],
        [b.x + b.w - 8, 468, "end", "IO15(RX2)"],
      ];
      labels.forEach(([lx, ly, anchor, txt]) => {{
        el("text", {{ x: lx, y: ly, "text-anchor": anchor, fill: "#1e3a8a", "font-size": 8.6, "font-family": "var(--font-mono)", "font-weight": 600 }}, g).textContent = txt;
      }});
      el("text", {{ x: b.x + b.w / 2, y: b.y + 92, "text-anchor": "middle", fill: "#b91c1c", "font-size": 9.3, "font-weight": 700 }}, g).textContent = "嚴禁 GPIO35 / 36 / 37";
      el("text", {{ x: b.x + b.w / 2, y: b.y + 108, "text-anchor": "middle", fill: "#b45309", "font-size": 8.4, "font-weight": 700 }}, g).textContent = "GPIO38 禁 RGB (v1.1)";
    }}

    if (cid === "relay_2ch") {{
      el("text", {{ x: b.x + b.w / 2, y: b.y + 62, "text-anchor": "middle", fill: "#0f766e", "font-size": 9.6, "font-weight": 700 }}, g).textContent = "K1 補水泵：NO1 常開";
      el("text", {{ x: b.x + b.w / 2, y: b.y + 80, "text-anchor": "middle", fill: "#047857", "font-size": 9.6, "font-weight": 700 }}, g).textContent = "K2 循環泵：NC2 常閉";
      el("text", {{ x: b.x + b.w / 2, y: b.y + 98, "text-anchor": "middle", fill: "#b91c1c", "font-size": 7.6, "font-weight": 700 }}, g).textContent = "已確實:H觸發 + IN1/2 10kΩ下拉";
    }}

    // Compact resistor / built-in protection badges (strictly inside box bounds)
    if (cid === "ph_divider") {{
      el("text", {{ x: b.x + 6, y: 726, "text-anchor": "start", fill: "#b45309", "font-size": 7.6, "font-family": "var(--font-mono)", "font-weight": 700, "paint-order": "stroke", stroke: "#ffffff", "stroke-width": 2.5 }}, g).textContent = "pH PO";
      el("text", {{ x: b.x + b.w - 6, y: 723, "text-anchor": "end", fill: "#0f766e", "font-size": 7.6, "font-family": "var(--font-mono)", "font-weight": 700, "paint-order": "stroke", stroke: "#ffffff", "stroke-width": 2.5 }}, g).textContent = "OUT→AIN0";
      el("text", {{ x: b.x + b.w / 2, y: b.y + b.h - 6, "text-anchor": "middle", fill: "#0f172a", "font-size": 7.9, "font-family": "var(--font-mono)", "font-weight": 700, "paint-order": "stroke", stroke: "#ffffff", "stroke-width": 2.5 }}, g).textContent = "GND";
      el("text", {{ x: b.x + b.w / 2, y: b.y + b.h + 13, "text-anchor": "middle", fill: "#b91c1c", "font-size": 8.6, "font-weight": 700, "paint-order": "stroke", stroke: "#ffffff", "stroke-width": 4, "stroke-linejoin": "round" }}, g).textContent = "外接 10kΩ+10kΩ 1% 1/4W";
    }} else if (cid === "ds18b20") {{
      el("text", {{ x: b.x + b.w / 2, y: b.y + 42, "text-anchor": "middle", fill: "#166534", "font-size": 8.0, "font-weight": 700 }}, g).textContent = "內置 4.7kΩ 上拉";
      el("text", {{ x: 712, y: b.y + b.h - 6, "text-anchor": "middle", fill: "#b45309", "font-size": 7.8, "font-family": "var(--font-mono)", "font-weight": 700 }}, g).textContent = "VCC";
      el("text", {{ x: 754, y: b.y + b.h - 6, "text-anchor": "middle", fill: "#0f172a", "font-size": 7.8, "font-family": "var(--font-mono)", "font-weight": 700 }}, g).textContent = "GND";
      el("text", {{ x: b.x + b.w - 6, y: 307, "text-anchor": "end", fill: "#166534", "font-size": 7.8, "font-family": "var(--font-mono)", "font-weight": 700 }}, g).textContent = "DQ";
    }} else if (cid === "ads1115") {{
      el("text", {{ x: b.x + b.w / 2, y: b.y + b.h - 20, "text-anchor": "middle", fill: "#166534", "font-size": 8.4, "font-weight": 700 }}, g).textContent = "內置 10kΩ I²C 上拉 (3.3V)";
      el("text", {{ x: b.x + b.w / 2, y: b.y + b.h - 8, "text-anchor": "middle", fill: "#1e3a8a", "font-size": 7.6, "font-weight": 700 }}, g).textContent = "實物單排 10 針（VDD 至 A3 同側）";
    }} else if (cid === "rs485_mod") {{
      el("text", {{ x: b.x + b.w / 2, y: b.y + b.h - 17, "text-anchor": "middle", fill: "#166534", "font-size": 7.4, "font-weight": 700 }}, g).textContent = "200W TVS · 6kV ESD · 120Ω預設斷開";
      el("text", {{ x: b.x + b.w / 2, y: b.y + b.h - 6, "text-anchor": "middle", fill: "#b45309", "font-size": 7.2, "font-weight": 700 }}, g).textContent = "實測無回應先對調 TXD/RXD";
    }} else if (cid === "ph_4502c") {{
      el("text", {{ x: b.x + b.w / 2, y: b.y + b.h - 8, "text-anchor": "middle", fill: "#b45309", "font-size": 7.5, "font-weight": 700 }}, g).textContent = "6針: V+/G/G/Po(第4針)/Do/To";
    }}

    if (cid === "ddr_15g_5") {{
      el("text", {{ x: b.x + 5, y: 358, "font-size": 7.8, fill: "#92400e", "font-family": "var(--font-mono)" }}, g).textContent = "12V+";
      el("text", {{ x: b.x + 5, y: 408, "font-size": 7.8, fill: "#334155", "font-family": "var(--font-mono)" }}, g).textContent = "12V-";
      el("text", {{ x: b.x + b.w - 5, y: 357, "text-anchor": "end", "font-size": 7.8, fill: "#b91c1c", "font-family": "var(--font-mono)" }}, g).textContent = "+5V";
      el("text", {{ x: b.x + b.w - 5, y: 407, "text-anchor": "end", "font-size": 7.8, fill: "#0f172a", "font-family": "var(--font-mono)" }}, g).textContent = "GND";
      el("text", {{ x: b.x + b.w / 2, y: b.y + 60, "text-anchor": "middle", "font-size": 8.4, fill: "#0f766e", "font-weight": 700 }}, g).textContent = "隔離帶 OVP (3A)";
      el("text", {{ x: b.x + b.w / 2, y: b.y + 76, "text-anchor": "middle", "font-size": 6.9, fill: "#92400e", "font-weight": 700 }}, g).textContent = "實物:頂+Vo/-Vo 底-Vin/+Vin";
    }}

    // Draw terminal dots (skip center overlay dot on WAGO busbars so labels stay crisp)
    if (!cid.startsWith("wago_")) {{
      for (const [pid, pd] of Object.entries(c.pins)) {{
        const [px, py] = getPinXY(`${{cid}}.${{pid}}`);
        const dot = el("circle", {{
          cx: px, cy: py, r: 2.8,
          fill: pd.direction === "gnd" ? "#0f172a" : lc,
          stroke: "#fff", "stroke-width": 0.9
        }}, g);
        el("title", {{}}, dot).textContent = `${{cid}}.${{pid}} (${{pd.voltage}}V / max ${{pd.max_voltage}}V / ${{pd.gnd_domain}})`;
      }}
    }} else {{
      el("title", {{}}, g).textContent = `${{c.name}}（匯流排節點）`;
    }}

    g.addEventListener("mouseenter", () => {{ if (!selectedComp && !selectedWire) highlightComp(cid, false); }});
    g.addEventListener("mouseleave", () => {{ if (!selectedComp && !selectedWire) applyFilters(); }});
    g.addEventListener("click", (ev) => {{
      ev.stopPropagation();
      selectedWire = null;
      selectedComp = cid;
      applyFilters();
      showCompInspector(cid);
    }});
  }}

  // Formal Engineering Title Block (bottom-right)
  el("rect", {{ x: 1184, y: 816, width: 406, height: 58, fill: "#f8fafc", stroke: "#334155", "stroke-width": 1.3 }}, svg);
  el("text", {{ x: 1196, y: 838, fill: "#0f172a", "font-size": 11.5, "font-weight": 700 }}, svg).textContent = "浸信會呂明才中學 · 淡水珍珠養殖缸 IoT 系統（盒 B）";
  el("text", {{ x: 1196, y: 858, fill: "#475569", "font-size": 9.8, "font-family": "var(--font-mono)" }}, svg).textContent = `REV: ${{DATA.metadata.revision}} | 300×300×170mm IP65 | SHA256: ${{DATA.sha256}}`;

  svg.addEventListener("click", () => {{ selectedComp = null; selectedWire = null; applyFilters(); }});
}}

function highlightComp(cid, sticky) {{
  const connected = new Set();
  const adjComps = new Set([cid]);
  DATA.wires.forEach(w => {{
    const a = w.from.split(".")[0], b = w.to.split(".")[0];
    if (a === cid || b === cid) {{ connected.add(w.id); adjComps.add(a); adjComps.add(b); }}
  }});
  document.querySelectorAll(".wire-path").forEach(p => {{
    p.classList.remove("highlight", "dimmed");
    p.classList.add(connected.has(p.dataset.wid) ? "highlight" : "dimmed");
  }});
  document.querySelectorAll(".comp-group").forEach(g => {{
    g.classList.toggle("dimmed", !adjComps.has(g.dataset.cid));
    g.classList.toggle("selected", sticky && g.dataset.cid === cid);
  }});
}}

function highlightWire(wid, sticky) {{
  const w = DATA.wires.find(x => x.id === wid);
  if (!w) return;
  const a = w.from.split(".")[0], b = w.to.split(".")[0];
  document.querySelectorAll(".wire-path").forEach(p => {{
    p.classList.remove("highlight", "dimmed");
    p.classList.add(p.dataset.wid === wid ? "highlight" : "dimmed");
  }});
  document.querySelectorAll(".comp-group").forEach(g => {{
    const cid = g.dataset.cid;
    g.classList.toggle("dimmed", cid !== a && cid !== b);
    g.classList.toggle("selected", sticky && (cid === a || cid === b));
  }});
}}

function applyFilters() {{
  if (selectedComp) {{ highlightComp(selectedComp, true); if (viewer3D) viewer3D.syncSelection(); return; }}
  if (selectedWire) {{ highlightWire(selectedWire, true); if (viewer3D) viewer3D.syncSelection(); return; }}
  document.querySelectorAll(".wire-path").forEach(p => {{
    p.classList.remove("highlight", "dimmed");
    if (activeLayer !== "all" && p.dataset.layer !== activeLayer) p.classList.add("dimmed");
  }});
  document.querySelectorAll(".comp-group").forEach(g => {{
    g.classList.remove("selected", "dimmed");
    if (activeLayer !== "all" && g.dataset.layer !== activeLayer) g.classList.add("dimmed");
  }});
  if (viewer3D) viewer3D.syncSelection();
}}

const PLAIN_COMP_GUIDE = {{
  psu_24v_light: ["替兩條 24V 魚缸防水燈棒獨立供電的「安全低壓變壓器」。", "獨立一顆 24V Class II 雙重絕緣火牛，避免燈光開關雜訊干擾電腦板，也符合香港 SELV 安全低壓標準。"],
  psu_12v_main: ["整套智慧感測系統的「總電源入口」（220V 轉 12V DC）。", "置於防水箱外，箱內只進 12V 安全低壓電，師生日常維護不接觸 220V 危險市電。"],
  fuse_24v: ["24V 燈光迴路的「安全保險絲（2A 熔斷保護）」。", "一旦燈棒線路短路或進水，保險絲會先燒斷，保護電源與電線不過熱起火。"],
  fuse_12v: ["12V 控制與感測迴路的「安全保險絲（2A 熔斷保護）」。", "故障時立即切斷 12V 總供電，保護後端降壓模組與感測器。"],
  led_ind_24v: ["24V 保險絲的「健康狀態燈」。", "採「並聯」接在保險絲輸出端之後：有電亮燈、保險絲燒斷立即熄滅，老師一眼知道故障點。"],
  led_ind_12v: ["12V 保險絲的「健康狀態燈」。", "採「並聯」接法而非串聯，既不搶走後端電壓，又能在斷電時即時熄燈示警。"],
  ddr_15g_5: ["工業級「隔離降壓電源（12V → 5V 3A）」。", "DDR-15G-5 採原廠「下入上出」：底部接 12V 輸入、頂部取 5V 輸出，並帶過壓保護（OVP）與電氣隔離。"],
  wago_24v_pos: ["24V 正極的「快速分線夾」。", "解決保險絲座單孔塞 3 條粗線易鬆脫的問題，嚴格遵守「一孔一線」原則。"],
  wago_24v_neg: ["24V 負極的「快速分線夾」。", "集中匯流燈光迴路負極，維護時拔起撥桿即可檢查。"],
  wago_12v_pos: ["12V 正極的「快速分線夾」。", "把 12V 穩定分配給指示燈、DDR-15G-5 降壓器及 ORP 探頭。"],
  wago_12v_neg: ["12V 負極的「快速分線夾」。", "作為 12V 電源輸入側的獨立迴流匯流排（與邏輯側隔離）。"],
  wago_5v: ["+5V 供電的「快速分線夾」。", "提供 5V 給 ESP32-S3 擴展板、繼電器線圈、pH 模組與 TDS 模組。"],
  wago_3v3: ["3.3V 邏輯供電的「安全分線夾（兩顆過橋）」。", "全部改吃 ESP32 板載 3.3V，從源頭杜絕 5V 電壓倒灌燒壞晶片。"],
  wago_gnd_logic: ["所有控制與感測訊號的「共同參考地排（星形單點接地）」。", "讓全部訊號電壓有統一的零點基準（Common GND），採用 CMK420 雙排 20 孔（上 10＋下 10＋中央紅連接條）嚴格一孔一線。"],
  esp32_s3: ["整箱感測與控制的「大腦（微控制器 MCU）」。", "讀取 pH、TDS、水溫、液位與 ORP 數據，再決定是否啟動補水泵或警報；禁用 GPIO35–37（PSRAM），GPIO38 嚴禁驅動板載 RGB LED。"],
  ads1115: ["高精度「類比轉數位翻譯官（16-bit ADC）」。", "ESP32 自帶的 ADC 誤差較大，透過 I²C 介面外接 ADS1115（改吃 3.3V）可精準讀取 pH 與 TDS 的微小電壓變化。"],
  ds3231: ["帶鈕扣電池的「精準時鐘（RTC，可選購）」。", "即使學校停電斷網也能記得正確時間；改吃 3.3V 供電並防止電池反向充電。"],
  ph_4502c: ["把水中酸鹼度（pH）微弱電訊號放大的「訊號調理板」。", "吃 5V 供電，輸出可達 5V；必須先經過 2:1 分壓板再進入 3.3V ADS1115，且雙 G 針須共地。"],
  ph_divider: ["pH 訊號的「安全減速帶（10kΩ+10kΩ 2:1 電阻分壓板）」。", "把 pH-4502C 最高 5.0V 輸出精準砍半為 ≤2.50V（ngspice 驗算 2.4988V），保護 3.3V ADS1115 不被過壓燒毀。"],
  tds_sen0244: ["量度水中總溶解固體（TDS / 水質潔淨度）的「轉接模組」。", "5V 供電但最高輸出只有 2.3V，可直接安全接入 ADS1115 AIN1。注意：只有金屬探針能浸水，膠套與轉接板嚴禁碰水！"],
  rs485_mod: ["「數位訊號隔離翻譯器（TTL TO RS485 (C)）」。", "一體電源＋信號雙隔離模組，將 ESP32 的 3.3V UART 轉為抗干擾的工業 RS485 差分訊號，防止 12V ORP 探頭把雜訊或異常電壓傳回主控板。"],
  orp_sensor: ["量度水體氧化還原電位（ORP / 殺菌與水質活力）的「工業級探頭」。", "採 12V 供電與 Modbus-RTU RS485 數碼傳輸，長距離拉線亦不易受干擾。"],
  ds18b20: ["量度水溫的「不鏽鋼防水溫度探頭」。", "數位 1-Wire 訊號（內置 4.7kΩ 上拉電阻），只需 1 條資料線即可穩定測溫。"],
  a02yyuw: ["量度魚缸水位的「IP67 防水超聲波測距探頭」。", "從水面垂直向下發射聲波算距離，改接 3.3V 供電保護 ESP32 接收腳（RX）。"],
  relay_2ch: ["用弱電安全控制大電流水泵的「雙路電子開關（光耦隔離繼電器）」。", "光耦隔離把 3.3V 邏輯與水泵電源徹底分開；第 1 路接 NO（斷電停補水防淹水），第 2 路接 NC（斷電保循環防缺氧）。"],
  pump1_topup: ["缺水時自動加水的「12V 補水泵」。", "接在繼電器「常開（NO）」觸點上：萬一電腦當機或停電，開關自動彈開立即停泵，絕不淹水。"],
  pump2_circ: ["維持水流與溶氧的「24V 主循環過濾泵」。", "接在繼電器「常閉（NC）」觸點上：萬一控制箱斷電或檢修，循環泵仍照常運轉，保護珍珠貝生命。"],
  diode_d1: ["水泵斷電瞬間的「電氣吸震器（1N5408 續流二極管）」。", "馬達線圈斷電會產生反向高壓突波，反向並聯二極管可即時吸收浪湧，保護繼電器觸點不打火燒蝕。"],
  diode_d2: ["主循環泵的「電氣吸震器（1N5408 續流二極管）」。", "同上，吸收 24V 水泵感性負載斷電時的反向突波（銀環陰極接正極、無環陽極接負極）。"],
  estop_sw: ["緊急情況下一拍即斷的「紅色蘑菇頭急停開關（LA38）」。", "建議只串接補水泵／燈帶或警報，避免誤觸切斷主循環泵導致水體缺氧。"],
  sw_light_1: ["控制第 1 條魚缸燈棒的「藍色磁吹微動開關（LXW20-11M）」。", "採常閉 NC 接法（底部 22+ 進 +24V、21- 出往緩啟動器 V+ → 開門亮燈、關門壓住熄燈），嚴守直流磁吹極性。"],
  sw_light_2: ["控制第 2 條魚缸燈棒的「藍色磁吹微動開關（LXW20-11M）」。", "同上，採常閉 NC 接法（22+/21-），底部 6.3mm 插片配帶護套母插簧端子。"],
  soft_start_1: ["保護 LED 與避免嚇到珍珠貝的「24V 緩啟動器（ZXL-H12）」。", "開燈時由暗漸亮（1/3/5/8秒四檔可調），降低瞬間衝擊電流；底部 4 線左→右：進線 V-/V+、出線 V+/V-。"],
  soft_start_2: ["第 2 路燈棒的「24V 緩啟動器（ZXL-H12）」。", "同上，讓燈光平順啟動（底部 4 線左→右：進線 V-/V+、出線 V+/V-）。"],
  led_bar_1: ["提供底濾照明的「24V 防水雙排強磁 LED 燈棒（35cm，10W）」。", "直接磁吸於底櫃鋁架（已取消 B28 燈架）；配 GST36B24 火牛（10W×2=20W，負載 56.2%，餘裕充足）。"],
  led_bar_2: ["第 2 條「24V 防水雙排強磁 LED 燈棒（35cm，10W）」。", "同上，兩條並聯均分 24V 電壓，總負載 20W ≤ 36W。"],
}};

function showCompInspector(cid) {{
  const c = DATA.components[cid];
  const relWires = DATA.wires.filter(w => w.from.startsWith(cid + ".") || w.to.startsWith(cid + "."));
  const pinRows = Object.entries(c.pins).map(([pid, p]) =>
    `<tr><td><code>${{esc(pid)}}</code></td><td>${{p.voltage}}V</td><td>${{p.max_voltage}}V</td><td>${{esc(p.direction)}}</td><td>${{esc(p.gnd_domain)}}</td></tr>`
  ).join("");
  const chips = relWires.map(w => `<span class="rel-wire" data-wid="${{w.id}}" style="border-left:3px solid ${{w.color_hex}}">${{w.id}} · ${{esc(w.color_zh)}}</span>`).join("");
  const mountLabel = c.mounting === "din_rail"
    ? "35mm DIN 導軌"
    : c.mounting === "wago_zone"
      ? "免螺絲分線區"
      : c.mounting === "backplate"
        ? "盒 B 底板"
        : "盒外周邊";
  const layerMeta = DATA.layers[c.layer];
  const plain = PLAIN_COMP_GUIDE[cid];
  const plainHtml = plain
    ? `<div style="margin-top:8px;padding:8px 10px;background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;font-size:11.4px;line-height:1.5;color:#14532d">
        <div><strong>作用：</strong>${{esc(plain[0])}}</div>
        <div style="margin-top:3px"><strong>原則：</strong>${{esc(plain[1])}}</div>
      </div>`
    : "";

  document.getElementById("inspectorTag").textContent = cid;
  document.getElementById("inspector").innerHTML = `
    <div style="padding:8px 10px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px">
      <div style="font-weight:800;font-size:13.5px;color:#0f172a">${{esc(c.name)}}</div>
      <div style="font-family:var(--font-mono);font-size:10.5px;color:#475569;margin-top:2px">${{esc(c.part_number)}}</div>
      <div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:6px">
        <span style="font-size:10px;font-weight:700;padding:2px 7px;border-radius:999px;background:#e0f2fe;color:#0369a1">${{mountLabel}}</span>
        <span style="font-size:10px;font-weight:700;padding:2px 7px;border-radius:999px;background:#ede9fe;color:#5b21b6">${{esc(layerMeta?.label || c.layer)}}</span>
        <span style="font-size:10px;font-weight:700;padding:2px 7px;border-radius:999px;background:#e2e8f0;color:#334155">${{Object.keys(c.pins).length}} 端子 · ${{relWires.length}} 線</span>
      </div>
    </div>
    ${{plainHtml}}
    <div class="note-box" style="margin-top:7px;font-size:11.2px;line-height:1.48">${{esc(c.notes)}}</div>
    <div style="margin-top:8px;font-size:11px;font-weight:700;color:#334155">端子規格表</div>
    <table class="pin-table" style="margin-top:3px"><thead><tr><th>端子</th><th>工作</th><th>耐壓</th><th>方向</th><th>接地域</th></tr></thead><tbody>${{pinRows}}</tbody></table>
    <div style="margin-top:8px;font-size:11px;font-weight:700;color:#334155">相關連線（點擊標示）：</div>
    <div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:4px">${{chips}}</div>
  `;
  document.querySelectorAll("#inspector .rel-wire").forEach(ch => {{
    ch.addEventListener("click", () => {{
      const w = DATA.wires.find(x => x.id === ch.dataset.wid);
      if (w) {{ selectedComp = null; selectedWire = w.id; applyFilters(); showWireInspector(w); }}
    }});
  }});
}}

function showWireInspector(w) {{
  const fc = w.from.split(".")[0], tc = w.to.split(".")[0];
  const fName = DATA.components[fc]?.name || fc;
  const tName = DATA.components[tc]?.name || tc;
  const layerHint = {{
    light_24v: "24V 獨立燈光迴路（SELV 安全低壓），與控制板隔離。",
    power_12v: "12V 主電源／ORP 迴路；經 2A 保險絲保護並並聯指示燈。",
    power_logic: "控制核心供電迴路（5V/3.3V），嚴守防倒灌與星形共地。",
    pumps: "水泵隔離控制迴路；補水接 NO1、循環接 NC2。",
    signals: "微弱感測訊號；類比遠離繼電器（防 EMI），RS485 用屏蔽雙絞線。",
  }}[w.layer] || "";
  document.getElementById("inspectorTag").textContent = w.id;
  document.getElementById("inspector").innerHTML = `
    <div style="padding:8px 10px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px">
      <div style="display:flex;align-items:center;gap:8px">
        <span class="w-id" style="background:${{w.color_hex}};font-size:12px;padding:3px 9px">${{w.id}}</span>
        <span style="font-weight:800;font-size:13px;color:#0f172a">${{esc(DATA.layers[w.layer]?.label || w.layer)}}</span>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:6px">
        <span style="font-size:10px;font-weight:700;padding:2px 7px;border-radius:999px;background:#f1f5f9;color:#0f172a">線色：${{esc(w.color_zh)}}</span>
        <span style="font-size:10px;font-weight:700;padding:2px 7px;border-radius:999px;background:#e0f2fe;color:#0369a1">線徑：${{esc(w.awg)}}</span>
      </div>
    </div>
    <div style="margin-top:7px;padding:7px 9px;background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;font-family:var(--font-mono);font-size:10.8px;color:#1e3a8a">
      <div><strong>起點：</strong>${{esc(w.from)}} (${{esc(fName)}})</div>
      <div style="margin-top:2px"><strong>終點：</strong>${{esc(w.to)}} (${{esc(tName)}})</div>
    </div>
    <div style="margin-top:7px;padding:7px 9px;background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;font-size:11.3px;line-height:1.48;color:#14532d">
      <strong>說明：</strong>${{esc(layerHint)}} 多芯軟線請壓接歐式冷壓端子後鎖緊。
    </div>
    <div class="note-box" style="margin-top:7px;font-size:11.2px">${{esc(w.notes)}}</div>
    <div style="margin-top:8px">
      <button type="button" id="btnToggleWireCheck" style="width:100%">${{checkedMap[w.id] ? "✓ 已完成裝箱（點擊取消）" : "☐ 標記此線已完成裝箱"}}</button>
    </div>
  `;
  document.getElementById("btnToggleWireCheck").addEventListener("click", () => {{
    checkedMap[w.id] = !checkedMap[w.id];
    saveChecked();
    renderChecklist();
    showWireInspector(w);
  }});
}}

function renderLayerButtons() {{
  const box = document.getElementById("layerFilters");
  const allBtn = document.createElement("button");
  allBtn.type = "button";
  allBtn.className = "active";
  allBtn.textContent = `全部 (${{DATA.wires.length}})`;
  allBtn.addEventListener("click", () => setLayer("all", allBtn));
  box.appendChild(allBtn);

  for (const [lid, l] of Object.entries(DATA.layers)) {{
    const cnt = DATA.wires.filter(w => w.layer === lid).length;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.innerHTML = `<span class="dot" style="background:${{l.color}}"></span>${{esc(l.label)}} (${{cnt}})`;
    btn.addEventListener("click", () => setLayer(lid, btn));
    box.appendChild(btn);
  }}
}}

function setLayer(lid, btnEl) {{
  activeLayer = lid;
  selectedComp = null;
  selectedWire = null;
  document.querySelectorAll("#layerFilters button").forEach(b => b.classList.remove("active"));
  btnEl.classList.add("active");
  applyFilters();
  renderChecklist();
}}

function renderChecklist() {{
  const q = document.getElementById("searchInput").value.trim().toLowerCase();
  const list = document.getElementById("checklist");
  list.innerHTML = "";
  const total = DATA.wires.length;
  const done = DATA.wires.filter(w => checkedMap[w.id]).length;
  document.getElementById("progressText").textContent = `${{done}} / ${{total}} (${{total ? Math.round(done / total * 100) : 0}}%)`;
  document.getElementById("progressBar").style.width = `${{total ? (done / total * 100) : 0}}%`;
  document.getElementById("statusSummary").textContent = `${{Object.keys(DATA.components).length}} 個元件 · ${{total}} 條連線 · 已勾選 ${{done}}`;

  DATA.wires.filter(w => {{
    if (activeLayer !== "all" && w.layer !== activeLayer) return false;
    if (!q) return true;
    return `${{w.id}} ${{w.from}} ${{w.to}} ${{w.color_zh}} ${{w.awg}} ${{w.notes}}`.toLowerCase().includes(q);
  }}).forEach(w => {{
    const row = document.createElement("div");
    row.className = "wire-row" + (checkedMap[w.id] ? " checked" : "") + (selectedWire === w.id ? " active" : "");
    row.innerHTML = `
      <input type="checkbox" ${{checkedMap[w.id] ? "checked" : ""}} aria-label="勾選 ${{w.id}}">
      <span class="w-id" style="background:${{w.color_hex}}">${{w.id}}</span>
      <div>
        <div class="w-route">${{esc(w.from)}} → ${{esc(w.to)}}</div>
        <div class="w-meta">${{esc(w.color_zh)}} · ${{esc(w.awg)}} ｜ ${{esc(w.notes)}}</div>
      </div>
    `;
    const cb = row.querySelector("input");
    cb.addEventListener("click", (ev) => {{ ev.stopPropagation(); checkedMap[w.id] = cb.checked; saveChecked(); renderChecklist(); }});
    row.addEventListener("click", () => {{ selectedComp = null; selectedWire = w.id; applyFilters(); showWireInspector(w); renderChecklist(); }});
    list.appendChild(row);
  }});
}}

function setupControls() {{
  const stage = document.getElementById("svgStage");
  const svg = document.getElementById("diagram");
  const resetBtn = document.getElementById("btnZoomReset");

  // Native SVG viewBox CAD navigation (stays 100% vector-sharp at any zoom!)
  const BASE_2D = {{ x: 0, y: 0, w: 1620, h: 900 }};
  const vb2d = {{ ...BASE_2D }};
  let pan2d = null;
  let lastMidClick = 0;

  function apply2dViewBox() {{
    svg.setAttribute("viewBox", `${{vb2d.x.toFixed(1)}} ${{vb2d.y.toFixed(1)}} ${{vb2d.w.toFixed(1)}} ${{vb2d.h.toFixed(1)}}`);
    zoomLevel = +(BASE_2D.w / vb2d.w).toFixed(2);
    resetBtn.textContent = `${{Math.round(zoomLevel * 100)}}%`;
  }}

  function zoom2dAt(factor, clientX, clientY) {{
    const nextW = Math.max(BASE_2D.w / 5.0, Math.min(BASE_2D.w / 0.5, vb2d.w / factor));
    const nextH = nextW * (BASE_2D.h / BASE_2D.w);
    const pt = svg.createSVGPoint();
    pt.x = clientX;
    pt.y = clientY;
    const ctm = svg.getScreenCTM();
    if (ctm) {{
      const p = pt.matrixTransform(ctm.inverse());
      const rx = (p.x - vb2d.x) / vb2d.w;
      const ry = (p.y - vb2d.y) / vb2d.h;
      vb2d.x = p.x - rx * nextW;
      vb2d.y = p.y - ry * nextH;
    }} else {{
      vb2d.x += (vb2d.w - nextW) * 0.5;
      vb2d.y += (vb2d.h - nextH) * 0.5;
    }}
    vb2d.w = nextW;
    vb2d.h = nextH;
    apply2dViewBox();
  }}

  function reset2dView() {{
    vb2d.x = BASE_2D.x; vb2d.y = BASE_2D.y; vb2d.w = BASE_2D.w; vb2d.h = BASE_2D.h;
    apply2dViewBox();
  }}

  // Wheel zoom anchored at cursor position
  stage.addEventListener("wheel", e => {{
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.18 : (1 / 1.18);
    zoom2dAt(factor, e.clientX, e.clientY);
  }}, {{ passive: false }});

  // Mouse (Middle/Right drag = PAN, double middle-click = RESET) + Touch (1-finger drag = PAN, 2-finger pinch = ZOOM + PAN)
  const active2dTouches = new Map();
  let touch2dMoved = false, touch2dMulti = false, touch2dPinchDist = 0, touch2dMidX = 0, touch2dMidY = 0;
  function get2dTouchPair() {{
    const pts = Array.from(active2dTouches.values());
    const dx = pts[1].x - pts[0].x;
    const dy = pts[1].y - pts[0].y;
    return {{
      dist: Math.hypot(dx, dy),
      midX: (pts[0].x + pts[1].x) * 0.5,
      midY: (pts[0].y + pts[1].y) * 0.5,
    }};
  }}

  stage.addEventListener("contextmenu", e => e.preventDefault());
  stage.addEventListener("auxclick", e => {{
    if (e.button === 1) {{
      e.preventDefault();
      const now = performance.now();
      if (now - lastMidClick < 340) reset2dView();
      lastMidClick = now;
    }}
  }});
  stage.addEventListener("mousedown", e => {{
    if (e.button === 1) e.preventDefault();
  }});
  stage.addEventListener("pointerdown", e => {{
    if (e.pointerType === "touch") {{
      active2dTouches.set(e.pointerId, {{ x: e.clientX, y: e.clientY }});
      if (active2dTouches.size === 1) {{
        touch2dMoved = false;
        touch2dMulti = false;
      }} else if (active2dTouches.size >= 2) {{
        e.preventDefault();
        touch2dMulti = true;
        const m = get2dTouchPair();
        touch2dPinchDist = m.dist;
        touch2dMidX = m.midX;
        touch2dMidY = m.midY;
      }}
      return;
    }}
    if (e.button === 1 || e.button === 2) {{
      e.preventDefault();
      pan2d = {{
        btn: e.button,
        startX: e.clientX,
        startY: e.clientY,
        vbX: vb2d.x,
        vbY: vb2d.y,
        moved: false,
      }};
      stage.classList.add("panning");
      try {{ stage.setPointerCapture?.(e.pointerId); }} catch (_) {{}}
    }}
  }});
  stage.addEventListener("pointermove", e => {{
    if (e.pointerType === "touch") {{
      if (!active2dTouches.has(e.pointerId)) return;
      const prev = active2dTouches.get(e.pointerId);
      const dx = e.clientX - prev.x;
      const dy = e.clientY - prev.y;
      active2dTouches.set(e.pointerId, {{ x: e.clientX, y: e.clientY }});
      const rect = svg.getBoundingClientRect();
      const uniformScale = Math.max(vb2d.w / Math.max(1, rect.width), vb2d.h / Math.max(1, rect.height));
      if (active2dTouches.size === 1 && !touch2dMulti) {{
        if (Math.abs(dx) + Math.abs(dy) > 4) touch2dMoved = true;
        if (touch2dMoved) {{
          e.preventDefault();
          vb2d.x -= dx * uniformScale;
          vb2d.y -= dy * uniformScale;
          apply2dViewBox();
        }}
      }} else if (active2dTouches.size >= 2) {{
        e.preventDefault();
        touch2dMulti = true;
        const m = get2dTouchPair();
        if (touch2dPinchDist > 1 && m.dist > 1) {{
          zoom2dAt(m.dist / touch2dPinchDist, m.midX, m.midY);
        }}
        const scaleAfter = Math.max(vb2d.w / Math.max(1, rect.width), vb2d.h / Math.max(1, rect.height));
        vb2d.x -= (m.midX - touch2dMidX) * scaleAfter;
        vb2d.y -= (m.midY - touch2dMidY) * scaleAfter;
        touch2dPinchDist = m.dist;
        touch2dMidX = m.midX;
        touch2dMidY = m.midY;
        apply2dViewBox();
      }}
      return;
    }}
    if (!pan2d) return;
    const dx = e.clientX - pan2d.startX;
    const dy = e.clientY - pan2d.startY;
    if (Math.abs(dx) + Math.abs(dy) > 2) pan2d.moved = true;
    const rect = svg.getBoundingClientRect();
    const scaleX = vb2d.w / Math.max(1, rect.width);
    const scaleY = vb2d.h / Math.max(1, rect.height);
    const uniformScale = Math.max(scaleX, scaleY);
    vb2d.x = pan2d.vbX - dx * uniformScale;
    vb2d.y = pan2d.vbY - dy * uniformScale;
    apply2dViewBox();
  }});
  const endPan2d = e => {{
    if (e && e.pointerType === "touch") {{
      active2dTouches.delete(e.pointerId);
      if (active2dTouches.size < 2) touch2dPinchDist = 0;
      if (active2dTouches.size === 0) {{
        touch2dMoved = false;
        touch2dMulti = false;
      }}
      return;
    }}
    pan2d = null;
    stage.classList.remove("panning");
  }};
  stage.addEventListener("pointerup", endPan2d);
  stage.addEventListener("pointercancel", endPan2d);

  // Left-click empty background clears selection
  svg.addEventListener("click", e => {{
    if (e.target === svg || e.target.tagName === "rect" && e.target.getAttribute("fill") === "#ffffff" && !e.target.closest(".comp-group")) {{
      selectedComp = null; selectedWire = null; applyFilters(); renderChecklist();
    }}
  }});

  document.getElementById("btnZoomIn").addEventListener("click", () => {{
    const r = svg.getBoundingClientRect();
    zoom2dAt(1.25, r.left + r.width / 2, r.top + r.height / 2);
  }});
  document.getElementById("btnZoomOut").addEventListener("click", () => {{
    const r = svg.getBoundingClientRect();
    zoom2dAt(1 / 1.25, r.left + r.width / 2, r.top + r.height / 2);
  }});
  resetBtn.addEventListener("click", reset2dView);
  apply2dViewBox();

  document.getElementById("btnClearSel").addEventListener("click", () => {{ selectedComp = null; selectedWire = null; applyFilters(); renderChecklist(); }});
  document.getElementById("btnFullscreen").addEventListener("click", () => {{
    const card = document.getElementById("canvasCard");
    if (!document.fullscreenElement) card.requestFullscreen?.();
    else document.exitFullscreen?.();
  }});
  document.getElementById("searchInput").addEventListener("input", renderChecklist);

  document.getElementById("btnExport").addEventListener("click", () => {{
    const blob = new Blob([JSON.stringify({{ project: "pearl-tank-boxB", revision: DATA.metadata.revision, sha256: DATA.sha256, checked: checkedMap }}, null, 2)], {{ type: "application/json" }});
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = "pearl-tank-wiring-progress.json"; a.click();
    URL.revokeObjectURL(url);
  }});

  const fileInput = document.getElementById("importFile");
  document.getElementById("btnImport").addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", async () => {{
    const file = fileInput.files?.[0];
    if (!file) return;
    try {{
      const parsed = JSON.parse(await file.text());
      if (parsed && typeof parsed.checked === "object") {{
        checkedMap = parsed.checked; saveChecked(); renderChecklist();
        alert("已匯入裝箱勾選進度！");
      }} else {{ alert("JSON 格式不符，請選擇由本網頁匯出的進度檔。"); }}
    }} catch (err) {{ alert("匯入失敗：" + err.message); }}
    fileInput.value = "";
  }});

  document.getElementById("btnResetCheck").addEventListener("click", () => {{
    if (!confirm("確定要清除全部 W 表勾選進度？")) return;
    checkedMap = {{}}; saveChecked(); renderChecklist();
  }});
}}

{THREE_TAB_JS}
const _origSwitchViewTab = switchViewTab;
switchViewTab = function(tab) {{
  activeViewTab = tab;
  document.querySelectorAll(".view-tab").forEach(b => {{
    const isAct = b.dataset.tab === tab;
    b.classList.toggle("active", isAct);
    if (isAct && window.innerWidth <= 640) {{
      try {{ b.scrollIntoView({{ behavior: "smooth", inline: "center", block: "nearest" }}); }} catch (_) {{}}
    }}
  }});
  const stageBom = document.getElementById("stageBom");
  const stage2d = document.getElementById("svgStage");
  const stage3d = document.getElementById("stage3d");
  const stageSafety = document.getElementById("stageSafety");
  const stageWokwi = document.getElementById("stageWokwi");
  const stageGuide = document.getElementById("stageGuide");
  const sideInsp = document.getElementById("sideInspectorPanel");
  const sideChk = document.getElementById("sideChecklistPanel");
  const sideWk = document.getElementById("sideWokwiPanel");
  const sideGd = document.getElementById("sideGuidePanel");
  const sidePanelEl = document.querySelector(".side-panel");
  const workspaceEl = document.querySelector(".workspace");
  const TAB_TITLES = {{
    bom: "🛒 採購清單 (BOM) · 核對物料預算、搜尋規格與收貨勾選",
    "2d": "📐 2D 工程原理圖 · 點選零件或電線查看耐壓與接線說明",
    "3d": "📦 3D 實體裝箱接線圖 · 旋轉縮放對照控制箱內擺位",
    safety: "🛡️ 安全核對 · 到貨開箱點收與空載試電（可按需展開方法與原因）",
    guide: "🔧 互動施工導覽 · 跟著步驟逐件裝箱與驗收",
    wokwi: "⚡ Wokwi 模擬測試 · 免硬體測試開關與斷電保護",
  }};
  const curTabLbl = document.getElementById("currentTabLabel");
  if (curTabLbl && TAB_TITLES[tab]) curTabLbl.textContent = TAB_TITLES[tab];
  const mainTb = document.getElementById("mainToolbar");
  const showToolbar = (tab === "2d" || tab === "3d");
  if (mainTb) mainTb.classList.toggle("hidden-tab", !showToolbar);
  document.body.classList.toggle("toolbar-hidden", !showToolbar);
  if (workspaceEl) {{
    workspaceEl.classList.toggle("tab-bom", tab === "bom");
    workspaceEl.classList.toggle("tab-safety", tab === "safety");
  }}
  if (sidePanelEl) {{
    sidePanelEl.classList.toggle("tab-guide", tab === "guide");
    sidePanelEl.classList.toggle("tab-wokwi", tab === "wokwi");
  }}
  if (stageBom) stageBom.classList.toggle("active", tab === "bom");
  stage2d.style.display = tab === "2d" ? "flex" : "none";
  stage3d.classList.toggle("active", tab === "3d");
  stageSafety.classList.toggle("active", tab === "safety");
  stageWokwi.classList.toggle("active", tab === "wokwi");
  if (stageGuide) stageGuide.classList.toggle("active", tab === "guide");
  if (sideWk) sideWk.classList.toggle("active", tab === "wokwi");
  if (sideGd) sideGd.classList.toggle("active", tab === "guide");
  if (sideInsp) sideInsp.style.display = tab === "wokwi" ? "none" : "";
  if (sideChk) sideChk.style.display = (tab === "wokwi" || tab === "guide") ? "none" : "";
  if (tab === "bom" && typeof window.pearlBomEnsureReady === "function") {{
    window.pearlBomEnsureReady();
  }}
  if (tab === "3d") {{
    if (!viewer3D) init3DViewer();
    else {{ viewer3D.resize(); viewer3D.syncSelection(); }}
  }}
  if (tab === "guide" && typeof window.pearlGuideEnsureReady === "function") {{
    window.pearlGuideEnsureReady();
  }}
  if (typeof window.pearlUpdateTourDot === "function") {{
    window.pearlUpdateTourDot();
  }}
  // Always scroll target tab back to top so jump buttons land at the header
  const tabScrollTargets = {{
    bom: stageBom,
    safety: stageSafety,
    guide: sideGd,
    wokwi: sideWk,
  }};
  const st = tabScrollTargets[tab];
  if (st) st.scrollTop = 0;
  if (stageGuide && tab === "guide") stageGuide.scrollTop = 0;
  if (stageWokwi && tab === "wokwi") stageWokwi.scrollTop = 0;
  try {{ window.scrollTo({{ top: 0, behavior: "auto" }}); }} catch (_) {{ window.scrollTo(0, 0); }}
  try {{ localStorage.setItem("pearl_tank_last_tab_v1", tab); }} catch (_) {{}}
}};
{WOKWI_TAB_JS}
{GUIDE_TAB_JS}
{BOM_TAB_JS}
{SAFETY_TAB_JS}
{TOUR_JS}
document.querySelectorAll(".view-tab").forEach(b => b.addEventListener("click", () => switchViewTab(b.dataset.tab)));
// Beginner onboarding toggle (persisted per browser)
(function initOnboarding() {{
  const OB_KEY = "pearl_tank_onboarding_collapsed_v1";
  const bar = document.getElementById("onboardingBar");
  const toggleBtn = document.getElementById("btnToggleOnboarding");
  const closeBtn = document.getElementById("btnObClose");
  const startBtn = document.getElementById("btnObStart");
  if (!bar) return;
  const setCollapsed = (c) => {{
    bar.classList.toggle("collapsed", c);
    document.body.classList.toggle("onboarding-collapsed", c);
    if (toggleBtn) {{
      toggleBtn.textContent = "？新手導覽";
      toggleBtn.style.display = c ? "" : "none";
    }}
    try {{ localStorage.setItem(OB_KEY, c ? "1" : "0"); }} catch (_) {{}}
  }};
  let initialCollapsed = false;
  try {{ initialCollapsed = localStorage.getItem(OB_KEY) === "1"; }} catch (_) {{}}
  setCollapsed(initialCollapsed);
  if (toggleBtn) toggleBtn.addEventListener("click", () => setCollapsed(!bar.classList.contains("collapsed")));
  if (closeBtn) closeBtn.addEventListener("click", () => setCollapsed(true));
  if (startBtn) startBtn.addEventListener("click", () => {{ switchViewTab("bom"); setCollapsed(true); }});
  bar.querySelectorAll(".ob-step").forEach(btn => {{
    btn.addEventListener("click", () => switchViewTab(btn.dataset.obTab));
  }});
}})();
renderLayerButtons();
renderDiagram();
renderChecklist();
setupControls();
(function restoreLastTab() {{
  const VALID_TABS = new Set(["bom", "2d", "3d", "safety", "guide", "wokwi"]);
  try {{
    const saved = localStorage.getItem("pearl_tank_last_tab_v1");
    if (saved && VALID_TABS.has(saved)) {{
      switchViewTab(saved);
      return;
    }}
  }} catch (_) {{}}
  if (typeof window.pearlBomEnsureReady === "function") window.pearlBomEnsureReady();
}})();
</script>
</body>
</html>
"""
    out_path.write_text(html, encoding="utf-8")
    return out_path
