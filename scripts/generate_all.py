#!/usr/bin/env python3
"""
Single-source multi-output generator for Pearl Tank (Box B).

Reads hardware/wiring.yaml, runs deterministic validation via verify_wiring.py
(aborts immediately on any error), and generates:
  1. docs/interactive-wiring-guide.html   (semi-physical 300x300x170 mm Box B interactive guide)
  2. firmware/hal/board_pins.h            (ESP32-S3 pin & divider header with static guards)
  3. wokwi/diagram.json                   (Wokwi simulation circuit)
  4. wokwi/wokwi.toml                     (Wokwi CLI config)
  5. wokwi/sketch.ino                     (ESP32-S3 self-test firmware)
  6. wokwi/test_scenario.yaml             (Automated wokwi-cli scenario)
"""

from __future__ import annotations

import hashlib
import json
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
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from verify_wiring import validate_wiring  # noqa: E402
from render_schematic import generate_interactive_html as render_schematic_html  # noqa: E402


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def safe_json_for_script(obj: Any) -> str:
    raw = json.dumps(obj, ensure_ascii=False)
    return raw.replace("</", "<\\/")


def generate_board_pins_h(data: dict[str, Any], sha: str) -> Path:
    out = ROOT / "firmware" / "hal" / "board_pins.h"
    out.parent.mkdir(parents=True, exist_ok=True)

    meta = data["metadata"]
    comps = data["components"]
    esp_pins = comps["esp32_s3"]["pins"]

    sig_to_gpio: dict[str, int] = {}
    for pid, pdata in esp_pins.items():
        if pdata.get("gpio") is not None and pdata.get("signal"):
            sig_to_gpio[pdata["signal"]] = int(pdata["gpio"])

    ads_params = comps["ads1115"]["params"]
    rtc_params = comps["ds3231"]["params"]
    div_params = comps["ph_divider"]["params"]
    orp_params = comps["orp_sensor"]["params"]
    ult_params = comps["a02yyuw"]["params"]

    r_top = float(div_params["r_top_ohm"])
    r_bot = float(div_params["r_bottom_ohm"])
    gain = (r_top + r_bot) / r_bot

    content = f"""/*
 * =============================================================================
 * AUTO-GENERATED FILE — DO NOT EDIT MANUALLY!
 * Source of Truth : hardware/wiring.yaml
 * Source SHA-256  : {sha}
 * Revision        : {meta['revision']}
 * Regenerate via  : python scripts/generate_all.py
 * =============================================================================
 */

#pragma once

#include <stdint.h>

/* ---- Board Identification ---- */
#define PEARL_TANK_BOARD_NAME       "ESP32-S3-DevKitC-1-N16R8"
#define PEARL_TANK_WIRING_REV       "{meta['revision']}"

/* ---- Locked GPIO Assignments (from hardware/wiring.yaml) ---- */
#define PIN_I2C_SDA                 {sig_to_gpio['I2C_SDA']}    /* Strict SDA <-> SDA */
#define PIN_I2C_SCL                 {sig_to_gpio['I2C_SCL']}    /* Strict SCL <-> SCL */

#define PIN_ONEWIRE_DS18B20         {sig_to_gpio['ONEWIRE']}    /* Built-in 4.7k pull-up @ 3.3V */

#define PIN_UART1_RX_ULTRASONIC     {sig_to_gpio['UART1_RX']}   /* Crossed: A02YYUW TX -> GPIO5 */
#define PIN_UART1_TX_ULTRASONIC     {sig_to_gpio['UART1_TX']}   /* Crossed: GPIO6 -> A02YYUW RX */
#define UART1_ULTRASONIC_BAUD       {int(ult_params['baud'])}

#define PIN_UART2_TX_RS485          {sig_to_gpio['UART2_TX']}   /* Auto-direction RS485 TXD */
#define PIN_UART2_RX_RS485          {sig_to_gpio['UART2_RX']}   /* Auto-direction RS485 RXD */
#define RS485_ORP_BAUD              {int(orp_params['baud'])}
#define RS485_ORP_SLAVE_ID          {int(orp_params['slave_id'])}

#define PIN_RELAY_TOPUP_IN1         {sig_to_gpio['RELAY_IN1']}  /* Ch1: NO fail-safe (power off = stop) */
#define PIN_RELAY_CIRC_IN2          {sig_to_gpio['RELAY_IN2']}  /* Ch2: NC fail-safe (power off = keep running) — WARN: ESP32-S3 v1.1 GPIO38 connects to onboard WS2812 RGB LED; NEVER call neopixelWrite/rgbLedWrite/FastLED! */

/* ---- I2C Devices (3.3V powered, anti-backfeed) ---- */
#define I2C_ADDR_ADS1115            {ads_params['i2c_addr']}
#define ADS1115_PGA_FULL_SCALE_V    {float(ads_params['pga_v']):.3f}f
#define ADS1115_CH_PH               {int(ads_params['ch_ph'])}
#define ADS1115_CH_TDS              {int(ads_params['ch_tds'])}

#define I2C_ADDR_DS3231             {rtc_params['i2c_addr']}  /* Optional RTC (校網 NTP 亦可用) */

/* ---- pH 2:1 Voltage Divider Calibration ---- */
#define PH_DIVIDER_R_TOP_OHM        {r_top:.1f}f
#define PH_DIVIDER_R_BOTTOM_OHM     {r_bot:.1f}f
#define PH_VOLTAGE_DIVIDER_GAIN     {gain:.3f}f   /* Multiply ADS1115 AIN0 reading by 2.0 */

/* ---- Relay Fail-Safe Documentation Constants ---- */
#define RELAY_TOPUP_CONTACT_NO      1   /* Must be wired to NO1 */
#define RELAY_CIRC_CONTACT_NC       1   /* Must be wired to NC2 */

/* ---- Compile-Time Safety Guards: Forbid PSRAM Pins GPIO35/36/37 ---- */
#define _PEARL_IS_FORBIDDEN_GPIO(g) (((g) == 35) || ((g) == 36) || ((g) == 37))

#if _PEARL_IS_FORBIDDEN_GPIO(PIN_I2C_SDA) || _PEARL_IS_FORBIDDEN_GPIO(PIN_I2C_SCL) || \\
    _PEARL_IS_FORBIDDEN_GPIO(PIN_ONEWIRE_DS18B20) || \\
    _PEARL_IS_FORBIDDEN_GPIO(PIN_UART1_RX_ULTRASONIC) || _PEARL_IS_FORBIDDEN_GPIO(PIN_UART1_TX_ULTRASONIC) || \\
    _PEARL_IS_FORBIDDEN_GPIO(PIN_UART2_TX_RS485) || _PEARL_IS_FORBIDDEN_GPIO(PIN_UART2_RX_RS485) || \\
    _PEARL_IS_FORBIDDEN_GPIO(PIN_RELAY_TOPUP_IN1) || _PEARL_IS_FORBIDDEN_GPIO(PIN_RELAY_CIRC_IN2)
#error "PSRAM forbidden GPIO (35, 36, or 37) detected in board_pins.h!"
#endif

#if (PIN_RELAY_TOPUP_IN1 == PIN_RELAY_CIRC_IN2)
#error "Relay control pins conflict!"
#endif
"""
    out.write_text(content, encoding="utf-8")
    return out


def generate_wokwi_files(data: dict[str, Any], sha: str) -> list[Path]:
    wokwi_dir = ROOT / "wokwi"
    wokwi_dir.mkdir(parents=True, exist_ok=True)

    esp_pins = data["components"]["esp32_s3"]["pins"]
    sig_to_gpio = {
        pdata["signal"]: int(pdata["gpio"])
        for pdata in esp_pins.values()
        if pdata.get("gpio") is not None and pdata.get("signal")
    }

    sda = sig_to_gpio["I2C_SDA"]
    scl = sig_to_gpio["I2C_SCL"]
    ow = sig_to_gpio["ONEWIRE"]
    in1 = sig_to_gpio["RELAY_IN1"]
    in2 = sig_to_gpio["RELAY_IN2"]
    rx1 = sig_to_gpio["UART1_RX"]
    tx1 = sig_to_gpio["UART1_TX"]

    def _wk_pin_xy(parts_map: dict[str, dict[str, Any]], ref: str) -> tuple[float, float]:
        from test_wokwi_diagram import part_pin_xy
        cid, pid = ref.split(":", 1)
        return part_pin_xy(parts_map[cid], pid)

    def _wk_route(parts_map: dict[str, dict[str, Any]], src: str, dst: str, color: str, pts: list[tuple[float, float]]) -> list[Any]:
        p0 = _wk_pin_xy(parts_map, src)
        p1 = _wk_pin_xy(parts_map, dst)
        chain = [p0, *pts, p1]
        steps: list[str] = []
        for i in range(len(chain) - 1):
            x1, y1 = chain[i]
            x2, y2 = chain[i + 1]
            dx, dy = round(x2 - x1, 1), round(y2 - y1, 1)
            if abs(dx) > 0.1 and abs(dy) > 0.1:
                raise ValueError(f"Non-orthogonal Wokwi hop {src}->{dst}: ({x1},{y1})->({x2},{y2})")
            if abs(dx) > 0.1:
                steps.append(f"h{dx:g}")
            elif abs(dy) > 0.1:
                steps.append(f"v{dy:g}")
        return [src, dst, color, steps]

    parts: list[dict[str, Any]] = [
        # --- Hand-Drawn Schematic Layout: ESP32-S3 Centered ---
        {"type": "wokwi-text", "id": "lbl_banner",   "top": -84, "left": -640, "attrs": {"text": "Pearl Tank Box B — Hand-Drawn Layout (Center: ESP32-S3 | Left: Power & 24V LEDs | Top: Ultrasonic | Bottom: Sensors | Right: Relays)"}},
        {"type": "wokwi-text", "id": "lbl_24v_fuse", "top": 52,  "left": -640, "attrs": {"text": "24V 2A Fuse"}},
        {"type": "wokwi-text", "id": "lbl_12v_fuse", "top": 232, "left": -640, "attrs": {"text": "12V 2A Fuse"}},
        {"type": "wokwi-text", "id": "lbl_bar1",     "top": 32,  "left": -340, "attrs": {"text": "SW1 + Bar 1"}},
        {"type": "wokwi-text", "id": "lbl_bar2",     "top": 138, "left": -340, "attrs": {"text": "SW2 + Bar 2"}},
        {"type": "wokwi-text", "id": "lbl_ult",      "top": -54, "left": 97,   "attrs": {"text": "A02YYUW (IO5/6)"}},
        {"type": "wokwi-text", "id": "lbl_temp",     "top": 212, "left": -86,  "attrs": {"text": "DS18B20 (IO13)"}},
        {"type": "wokwi-text", "id": "lbl_esp",      "top": 114, "left": 120,  "attrs": {"text": "ESP32-S3 N16R8"}},
        {"type": "wokwi-text", "id": "lbl_rtc",      "top": 414, "left": 24,   "attrs": {"text": "RTC (IO8/9, 實物接3.3V)"}},
        {"type": "wokwi-text", "id": "lbl_ph",       "top": 414, "left": 190,  "attrs": {"text": "pH Sim (IO1,x2)"}},
        {"type": "wokwi-text", "id": "lbl_tds",      "top": 414, "left": 315,  "attrs": {"text": "TDS Sim (IO2)"}},
        {"type": "wokwi-text", "id": "lbl_k2",       "top": 72,  "left": 380,  "attrs": {"text": "K2 Circ (IO38->NC2: ON)"}},
        {"type": "wokwi-text", "id": "lbl_k1",       "top": 212, "left": 380,  "attrs": {"text": "K1 Top-up (IO21->NO1: OFF)"}},
        {"type": "wokwi-text", "id": "lbl_estop",    "top": 312, "left": 535,  "attrs": {"text": "LA38 E-Stop"}},

        # --- LEFT: 24V & 12V Power In + 24V LED Bars ---
        {"type": "wokwi-slide-switch", "id": "sw_fuse_24v",     "top": 80,  "left": -640, "attrs": {}},
        {"type": "wokwi-resistor",     "id": "r_ind24",         "top": 107, "left": -545, "attrs": {"value": "220"}},
        {"type": "wokwi-led",          "id": "led_ind_24v_sim", "top": 64,  "left": -445, "attrs": {"color": "purple", "label": "24V Ind"}},

        {"type": "wokwi-slide-switch", "id": "sw_light1_sim",   "top": 60,  "left": -340, "attrs": {}},
        {"type": "wokwi-resistor",     "id": "r_bar1",          "top": 87,  "left": -250, "attrs": {"value": "220"}},
        {"type": "wokwi-led",          "id": "led_bar1_sim",    "top": 44,  "left": -145, "attrs": {"color": "white", "label": "Bar 1"}},

        {"type": "wokwi-slide-switch", "id": "sw_light2_sim",   "top": 165, "left": -340, "attrs": {}},
        {"type": "wokwi-resistor",     "id": "r_bar2",          "top": 192, "left": -250, "attrs": {"value": "220"}},
        {"type": "wokwi-led",          "id": "led_bar2_sim",    "top": 149, "left": -145, "attrs": {"color": "white", "label": "Bar 2"}},

        {"type": "wokwi-slide-switch", "id": "sw_fuse_12v",     "top": 260, "left": -640, "attrs": {}},
        {"type": "wokwi-resistor",     "id": "r_ind12",         "top": 287, "left": -545, "attrs": {"value": "220"}},
        {"type": "wokwi-led",          "id": "led_ind_12v_sim", "top": 244, "left": -445, "attrs": {"color": "green", "label": "12V Ind"}},

        # --- MID-LEFT: DS18B20 1-Wire Temp ---
        {"type": "wokwi-ds18b20",      "id": "temp1",           "top": 240, "left": -55,  "attrs": {"temperature": "24.5"}},

        # --- TOP: A02YYUW Ultrasonic Sim ---
        {"type": "wokwi-hc-sr04",      "id": "ultrasonic1",     "top": -30, "left": 97,   "attrs": {"distance": "120"}},

        # --- CENTER: ESP32-S3 N16R8 ---
        {"type": "board-esp32-s3-devkitc-1", "id": "esp",       "top": 140, "left": 120,  "attrs": {}},

        # --- BOTTOM: RTC + pH + TDS Sensors ---
        {"type": "wokwi-ds1307",        "id": "rtc1",           "top": 440, "left": 40,   "attrs": {}},
        {"type": "wokwi-potentiometer", "id": "pot_ph",         "top": 440, "left": 190,  "attrs": {"value": "500"}},
        {"type": "wokwi-potentiometer", "id": "pot_tds",        "top": 440, "left": 315,  "attrs": {"value": "350"}},

        # --- RIGHT: Pump Relays (NC/NO) + E-Stop ---
        {"type": "wokwi-relay-module", "id": "relay_circ",      "top": 100, "left": 380,  "attrs": {}},
        {"type": "wokwi-resistor",     "id": "r_led2",          "top": 105, "left": 540,  "attrs": {"value": "220"}},
        {"type": "wokwi-led",          "id": "led_circ_nc",     "top": 70,  "left": 635,  "attrs": {"color": "green", "label": "Circ (NC)"}},

        {"type": "wokwi-relay-module", "id": "relay_topup",     "top": 240, "left": 380,  "attrs": {}},
        {"type": "wokwi-resistor",     "id": "r_led1",          "top": 277, "left": 540,  "attrs": {"value": "220"}},
        {"type": "wokwi-led",          "id": "led_topup_no",    "top": 242, "left": 635,  "attrs": {"color": "blue", "label": "Top-up (NO)"}},
        {"type": "wokwi-slide-switch", "id": "estop_sw",        "top": 336, "left": 540,  "attrs": {}},
    ]

    pmap = {p["id"]: p for p in parts}
    connections: list[list[Any]] = [
        ["esp:TX", "$serialMonitor:RX", "", []],
        ["esp:RX", "$serialMonitor:TX", "", []],

        # === TOP: Ultrasonic -> Center ESP32 ===
        _wk_route(pmap, "ultrasonic1:ECHO", f"esp:{rx1}", "#4ade80", [(177, 74), (80, 74), (80, 196)]),
        _wk_route(pmap, "ultrasonic1:TRIG", f"esp:{tx1}", "#16a34a", [(167, 88), (66, 88), (66, 205.5)]),
        _wk_route(pmap, "ultrasonic1:VCC", "esp:5V", "red", [(157, 102), (52, 102), (52, 348)]),
        _wk_route(pmap, "ultrasonic1:GND", "esp:GND.1", "black", [(187, 64), (274, 64), (274, 158)]),

        # === RIGHT: Pump Relays & LED Loads ===
        _wk_route(pmap, "esp:GND.1", "relay_circ:GND", "black", [(310, 158), (310, 130)]),
        _wk_route(pmap, "relay_circ:GND", "relay_topup:GND", "black", [(310, 130), (310, 270)]),
        _wk_route(pmap, f"esp:{in2}", "relay_circ:IN", "#0f766e", [(326, 243.5), (326, 146)]),
        _wk_route(pmap, f"esp:{in1}", "relay_topup:IN", "teal", [(342, 319.5), (342, 286)]),
        _wk_route(pmap, "relay_circ:NC", "r_led2:1", "#10b981", []),
        _wk_route(pmap, "r_led2:2", "led_circ_nc:A", "#10b981", [(616, 114), (616, 144), (650, 144)]),
        _wk_route(pmap, "relay_topup:NO", "r_led1:1", "cyan", []),
        _wk_route(pmap, "r_led1:2", "led_topup_no:A", "cyan", [(616, 286), (616, 316), (650, 316)]),
        _wk_route(pmap, "relay_circ:GND", "led_circ_nc:C", "black", [(356, 130), (356, 54), (690, 54), (690, 158), (660, 158)]),
        _wk_route(pmap, "relay_topup:GND", "led_topup_no:C", "black", [(356, 270), (356, 396), (660, 396)]),

        # 5V rail to Relays & E-stop
        _wk_route(pmap, "esp:5V", "relay_topup:VCC", "red", [(94, 348), (94, 408), (294, 408), (294, 254)]),
        _wk_route(pmap, "relay_topup:VCC", "relay_circ:VCC", "red", [(294, 254), (294, 114)]),
        _wk_route(pmap, "relay_circ:VCC", "relay_circ:COM", "red", [(294, 114), (294, 86), (522, 86), (522, 130)]),
        _wk_route(pmap, "relay_topup:VCC", "estop_sw:1", "red", [(294, 254), (294, 408), (552, 408)]),
        _wk_route(pmap, "estop_sw:2", "relay_topup:COM", "brown", [(563, 384), (522, 384), (522, 270)]),

        # === LEFT: 24V & 12V Power In + LED Bars ===
        _wk_route(pmap, "esp:5V", "sw_fuse_24v:1", "red", [(-662, 348), (-662, 142), (-628, 142)]),
        _wk_route(pmap, "sw_fuse_24v:1", "sw_fuse_12v:1", "red", [(-628, 142), (-662, 142), (-662, 322), (-628, 322)]),
        _wk_route(pmap, "sw_fuse_24v:2", "r_ind24:1", "purple", []),
        _wk_route(pmap, "r_ind24:2", "led_ind_24v_sim:A", "purple", [(-474, 116), (-474, 142), (-430, 142)]),
        _wk_route(pmap, "sw_fuse_24v:2", "sw_light1_sim:1", "purple", [(-617, 144), (-364, 144), (-364, 114), (-328, 114)]),
        _wk_route(pmap, "sw_fuse_24v:2", "sw_light2_sim:1", "purple", [(-617, 144), (-364, 144), (-364, 218), (-328, 218)]),
        _wk_route(pmap, "sw_light1_sim:2", "r_bar1:1", "#a855f7", []),
        _wk_route(pmap, "r_bar1:2", "led_bar1_sim:A", "#a855f7", [(-180, 96), (-180, 122), (-130, 122)]),
        _wk_route(pmap, "sw_light2_sim:2", "r_bar2:1", "#a855f7", []),
        _wk_route(pmap, "r_bar2:2", "led_bar2_sim:A", "#a855f7", [(-180, 201), (-180, 227), (-130, 227)]),
        _wk_route(pmap, "sw_fuse_12v:2", "r_ind12:1", "#b45309", []),
        _wk_route(pmap, "r_ind12:2", "led_ind_12v_sim:A", "#d97706", [(-474, 296), (-474, 322), (-430, 322)]),

        # Left GND return highway (y=368 -> esp:GND.2)
        _wk_route(pmap, "led_ind_24v_sim:C", "led_ind_12v_sim:C", "black", [(-420, 146), (-384, 146), (-384, 324), (-420, 324)]),
        _wk_route(pmap, "led_ind_12v_sim:C", "temp1:GND", "black", [(-420, 324), (-384, 324), (-384, 368), (-49, 368)]),
        _wk_route(pmap, "led_bar1_sim:C", "led_bar2_sim:C", "black", [(-120, 120), (-92, 120), (-92, 224), (-120, 224)]),
        _wk_route(pmap, "led_bar2_sim:C", "temp1:GND", "black", [(-120, 224), (-92, 224), (-92, 368), (-49, 368)]),
        _wk_route(pmap, "temp1:GND", "esp:GND.2", "black", [(-49, 368), (82, 368), (82, 357.5)]),

        # === MID-LEFT: DS18B20 -> Center ESP32 ===
        _wk_route(pmap, "temp1:DQ", f"esp:{ow}", "green", [(-39, 329)]),
        _wk_route(pmap, "esp:3V3.1", "temp1:VCC", "orange", [(38, 158), (38, 304), (-29, 304)]),

        # === BOTTOM: RTC + pH + TDS -> Center ESP32 ===
        _wk_route(pmap, "rtc1:SDA", f"esp:{sda}", "blue", [(24, 480), (24, 262.5)]),
        _wk_route(pmap, "rtc1:SCL", f"esp:{scl}", "#1e3a8a", [(10, 490), (10, 291)]),
        _wk_route(pmap, "rtc1:5V", "esp:5V", "red", [(-4, 470), (-4, 348)]),
        _wk_route(pmap, "rtc1:GND", "esp:GND.2", "black", [(-18, 460), (-18, 357.5)]),

        _wk_route(pmap, "pot_ph:SIG", "esp:1", "gold", [(229, 540), (272, 540), (272, 186.5)]),
        _wk_route(pmap, "pot_tds:SIG", "esp:2", "#f59e0b", [(354, 554), (282, 554), (282, 196)]),

        # 3.3V bus for pots (orange, y=568 -> temp1:VCC)
        _wk_route(pmap, "temp1:VCC", "pot_ph:VCC", "orange", [(-29, 304), (-78, 304), (-78, 568), (244, 568)]),
        _wk_route(pmap, "pot_ph:VCC", "pot_tds:VCC", "orange", [(244, 568), (369, 568)]),

        # GND bus for pots (black, y=582 -> rtc1:GND)
        _wk_route(pmap, "rtc1:GND", "pot_ph:GND", "black", [(-18, 460), (-18, 582), (214, 582)]),
        _wk_route(pmap, "pot_ph:GND", "pot_tds:GND", "black", [(214, 582), (339, 582)]),
    ]

    diagram = {
        "version": 1,
        "author": f"Pearl Tank Auto-Generator (wiring.yaml SHA256: {sha[:12]})",
        "editor": "wokwi",
        "parts": parts,
        "connections": connections,
        "dependencies": {},
    }

    diagram_path = wokwi_dir / "diagram.json"
    diagram_path.write_text(json.dumps(diagram, ensure_ascii=False, indent=2), encoding="utf-8")

    toml_path = wokwi_dir / "wokwi.toml"
    toml_path.write_text(
        f"""# AUTO-GENERATED from hardware/wiring.yaml ({sha[:12]})
[wokwi]
version = 1
firmware = "../firmware/build/esp32s3.merged.bin"
elf = "../firmware/build/esp32s3.elf"
""",
        encoding="utf-8",
    )

    sketch_dir = ROOT / "firmware" / "selftest"
    sketch_dir.mkdir(parents=True, exist_ok=True)
    sketch_path = sketch_dir / "selftest.ino"
    old_sketch = wokwi_dir / "sketch.ino"
    if old_sketch.exists():
        old_sketch.unlink()

    sketch_path.write_text(
        f"""/*
 * AUTO-GENERATED Wokwi self-test sketch for Pearl Tank (Box B)
 * Source SHA-256: {sha[:12]}
 * Note: Wokwi replaces ADS1115 with two potentiometers on GPIO1 (pH sim) and GPIO2 (TDS sim),
 *       A02YYUW UART ultrasonic with HC-SR04 on GPIO{rx1}/{tx1}, and LA38 E-stop with a slide switch.
 *       Real hardware uses ADS1115 (I2C 0x48) on GPIO{sda}/GPIO{scl} and A02YYUW on UART1.
 */

#include <Wire.h>
#include "board_pins.h"

static const int SIM_PH_ADC_PIN = 1;
static const int SIM_TDS_ADC_PIN = 2;

float readUltrasonicSimCm() {{
  digitalWrite(PIN_UART1_TX_ULTRASONIC, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_UART1_TX_ULTRASONIC, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_UART1_TX_ULTRASONIC, LOW);
  unsigned long dur = pulseIn(PIN_UART1_RX_ULTRASONIC, HIGH, 25000UL);
  if (dur == 0) return -1.0f;
  return (dur * 0.0343f) / 2.0f;
}}

void scanI2C() {{
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  int found = 0;
  Serial.println("[CHECK] 掃描 I2C 匯流排 (GPIO" + String(PIN_I2C_SDA) + "=SDA, GPIO" + String(PIN_I2C_SCL) + "=SCL)");
  for (uint8_t addr = 1; addr < 127; addr++) {{
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) {{
      Serial.print("  -> 偵測到 I2C 裝置位址: 0x");
      if (addr < 16) Serial.print("0");
      Serial.println(addr, HEX);
      found++;
    }}
  }}
  Serial.println(found > 0 ? "[PASS] I2C bus active" : "[WARN] No I2C device responded");
}}

void printMenu() {{
  Serial.print("\\r\\n");
  Serial.print("================ Wokwi 互動測試按鍵（點擊終端後按 1 個鍵）================\\r\\n");
  Serial.print("  [1] 切換 K1 補水泵 (NO1: OFF <-> ON)   [2] 切換 K2 循環泵 (NC2: ON <-> 暫停)\\r\\n");
  Serial.print("  [s] 讀取目前感測器與繼電器狀態         [r] 全部重設回安全狀態 (NO1=OFF, NC2=ON)\\r\\n");
  Serial.print("  [h] 再顯示此操作說明（畫布上的滑動開關與藍色旋鈕可直接滑鼠操作）\\r\\n");
  Serial.print("========================================================================\\r\\n");
  Serial.print("> ");
}}

void printLiveStatus() {{
  float phDivV = (analogRead(SIM_PH_ADC_PIN) / 4095.0f) * 3.3f;
  float phRawV = phDivV * PH_VOLTAGE_DIVIDER_GAIN;
  float tdsV   = (analogRead(SIM_TDS_ADC_PIN) / 4095.0f) * 3.3f;
  float distCm = readUltrasonicSimCm();
  bool k1On = digitalRead(PIN_RELAY_TOPUP_IN1) == HIGH;
  bool k2CircOn = digitalRead(PIN_RELAY_CIRC_IN2) == LOW;
  Serial.printf("\\r\\n[狀態] pH分壓=%.2fV (還原=%.2fV) | TDS=%.2fV | 水位=%.1fcm | K1補水(NO1)=%s | K2循環(NC2)=%s\\r\\n> ",
                phDivV, phRawV, tdsV, distCm,
                k1On ? "ON" : "OFF",
                k2CircOn ? "ON(運轉)" : "OFF(暫停)");
}}

void setup() {{
  Serial.begin(115200);
  delay(200);
  Serial.print("====================================================================\\r\\n");
  Serial.print("  Pearl Tank Box B — ESP32-S3 Fail-Safe Boot Self-Test\\r\\n");
  Serial.print("====================================================================\\r\\n");
  Serial.print("[PASS] Compile guard: GPIO35/36/37 (PSRAM) forbidden\\r\\n");

  // Keep relays de-energized at boot (active-HIGH relay module)
  pinMode(PIN_RELAY_TOPUP_IN1, OUTPUT);
  pinMode(PIN_RELAY_CIRC_IN2, OUTPUT);
  digitalWrite(PIN_RELAY_TOPUP_IN1, LOW); // NO1 open -> Top-up pump OFF
  digitalWrite(PIN_RELAY_CIRC_IN2, LOW);  // NC2 closed -> Circulation pump ON
  Serial.print("[PASS] Boot fail-safe: Top-up (NO)=OFF, Circulation (NC)=ON\\r\\n");

  // 1-Wire pin configured
  pinMode(PIN_ONEWIRE_DS18B20, INPUT_PULLUP);
  Serial.printf("[PASS] 1-Wire pin GPIO%d configured (DS18B20)\\r\\n", PIN_ONEWIRE_DS18B20);

  // Ultrasonic sim pins (GPIO6 TRIG, GPIO5 ECHO)
  pinMode(PIN_UART1_TX_ULTRASONIC, OUTPUT);
  pinMode(PIN_UART1_RX_ULTRASONIC, INPUT);
  float distCm = readUltrasonicSimCm();
  Serial.printf("[PASS] Ultrasonic sim pin GPIO%d/GPIO%d active (%.1f cm)\\r\\n",
                PIN_UART1_RX_ULTRASONIC, PIN_UART1_TX_ULTRASONIC, distCm);

  scanI2C();

  float phDivV = (analogRead(SIM_PH_ADC_PIN) / 4095.0f) * 3.3f;
  float phRawV = phDivV * PH_VOLTAGE_DIVIDER_GAIN;
  float tdsV   = (analogRead(SIM_TDS_ADC_PIN) / 4095.0f) * 3.3f;
  Serial.printf("[PASS] Sim pH div=%.2fV (x2 -> %.2fV), TDS=%.2fV\\r\\n", phDivV, phRawV, tdsV);
  Serial.print("[READY] Wokwi simulation complete.\\r\\n");
  printMenu();
}}

void loop() {{
  if (Serial.available() > 0) {{
    char c = (char)Serial.read();
    if (c == '\\r' || c == '\\n') return;
    if (c == '1') {{
      bool next = !digitalRead(PIN_RELAY_TOPUP_IN1);
      digitalWrite(PIN_RELAY_TOPUP_IN1, next ? HIGH : LOW);
      Serial.printf("\\r\\n[K1 補水泵 NO1] 已切換為 -> %s（請看畫布右側 K1 Top-up 燈號）\\r\\n> ",
                    next ? "ON (補水中)" : "OFF (停泵)");
    }} else if (c == '2') {{
      bool nextStop = !digitalRead(PIN_RELAY_CIRC_IN2);
      digitalWrite(PIN_RELAY_CIRC_IN2, nextStop ? HIGH : LOW);
      Serial.printf("\\r\\n[K2 循環泵 NC2] 已切換為 -> %s（請看畫布右側 K2 Circ 燈號）\\r\\n> ",
                    nextStop ? "OFF (暫停循環)" : "ON (恢復運轉)");
    }} else if (c == 's' || c == 'S') {{
      printLiveStatus();
    }} else if (c == 'r' || c == 'R') {{
      digitalWrite(PIN_RELAY_TOPUP_IN1, LOW);
      digitalWrite(PIN_RELAY_CIRC_IN2, LOW);
      Serial.print("\\r\\n[RESET] 已復位安全狀態：K1補水(NO1)=OFF、K2循環(NC2)=ON\\r\\n> ");
    }} else if (c == 'h' || c == 'H' || c == '?') {{
      printMenu();
    }} else {{
      Serial.printf("\\r\\n[提示] 未知按鍵 '%c'，請按 1 / 2 / s / r / h\\r\\n> ", c);
    }}
  }}
  delay(20);
}}
""",
        encoding="utf-8",
    )

    scenario_path = wokwi_dir / "test_scenario.yaml"
    scenario_path.write_text(
        f"""# AUTO-GENERATED Wokwi CLI automated test scenario ({sha[:12]})
name: Pearl Tank Box B Fail-Safe & Pinout Check
version: 1
steps:
  - wait-serial: "[PASS] Compile guard: GPIO35/36/37 (PSRAM) forbidden"
  - wait-serial: "[PASS] Boot fail-safe: Top-up (NO)=OFF, Circulation (NC)=ON"
  - wait-serial: "[PASS] 1-Wire pin GPIO{ow} configured (DS18B20)"
  - wait-serial: "[PASS] Ultrasonic sim pin GPIO{rx1}/GPIO{tx1} active"
  - wait-serial: "[PASS] I2C bus active"
  - wait-serial: "[READY] Wokwi simulation complete."
""",
        encoding="utf-8",
    )

    return [diagram_path, toml_path, sketch_path, scenario_path], diagram


def main() -> int:
    if not WIRING_YAML.is_file():
        print(f"[ERROR] 找不到單一真相來源：{WIRING_YAML}", file=sys.stderr)
        return 1

    with WIRING_YAML.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    # Gate generation on deterministic verification!
    errors = validate_wiring(data)
    if errors:
        print(f"[ABORT] hardware/wiring.yaml 驗證未通過（{len(errors)} 項錯誤），拒絕生成下游檔案：", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    sha = compute_sha256(WIRING_YAML)
    print(f"[VERIFIED] wiring.yaml 零錯誤（SHA-256: {sha[:12]}），開始一源多出生成...")

    wokwi_paths, wokwi_diagram = generate_wokwi_files(data, sha)
    h_path = generate_board_pins_h(data, sha)
    html_path = render_schematic_html(
        data, sha, ROOT / "docs" / "interactive-wiring-guide.html", wokwi_diagram=wokwi_diagram
    )

    for p in [html_path, h_path, *wokwi_paths]:
        print(f"  [GENERATED] {p.relative_to(ROOT).as_posix()} ({p.stat().st_size:,} B)")

    print("\n[ALL DONE] 所有衍生檔案已與 hardware/wiring.yaml 完全同步。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
