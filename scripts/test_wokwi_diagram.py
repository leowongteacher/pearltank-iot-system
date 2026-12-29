#!/usr/bin/env python3
"""
Strict deterministic geometric & electrical validator for wokwi/diagram.json.

Models real Wokwi part bounding boxes and pin coordinates, reconstructs the
exact orthogonal Manhattan polyline drawn for EVERY connection (including final
pin approach segments!), and asserts:
  1. Zero invalid/unknown part attributes & zero duplicate part IDs
  2. Zero diagonal wire segments
  3. Zero collinear overlapping wire segments between distinct nets/colors
     (catches stacked horizontal/vertical pin fanouts like HC-SR04 VCC/TRIG/ECHO/GND!)
  4. Zero wires cutting through the ESP32-S3 body or unrelated part bodies
  5. Zero overlapping part bodies or wokwi-text labels
  6. 100% locked GPIO mapping matches hardware/wiring.yaml

Exit code: 0 on PASS, 1 on any error.
"""

from __future__ import annotations

import json
import re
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
DIAGRAM_JSON = ROOT / "wokwi" / "diagram.json"

# Approximate Wokwi rendered sizes (w, h) in px & pin offsets (dx, dy) from part (left, top)
# Derived from official Wokwi elements geometry.
PART_SIZES: dict[str, tuple[float, float]] = {
    "board-esp32-s3-devkitc-1": (106, 232),
    "wokwi-hc-sr04": (152, 82),
    "wokwi-ds1307": (102, 74),
    "wokwi-ds18b20": (32, 42),
    "wokwi-potentiometer": (78, 86),
    "wokwi-relay-module": (124, 62),
    "wokwi-slide-switch": (46, 36),
    "wokwi-resistor": (58, 18),
    "wokwi-led": (40, 52),
}

ALLOWED_ATTRS: dict[str, set[str]] = {
    "board-esp32-s3-devkitc-1": set(),
    "wokwi-hc-sr04": {"distance"},
    "wokwi-ds1307": set(),
    "wokwi-ds18b20": {"temperature"},
    "wokwi-potentiometer": {"value"},
    "wokwi-relay-module": set(),
    "wokwi-slide-switch": set(),
    "wokwi-resistor": {"value"},
    "wokwi-led": {"color", "label"},
    "wokwi-text": {"text"},
}


def part_pin_xy(part: dict[str, Any], pin: str) -> tuple[float, float]:
    t = part["type"]
    x, y = float(part["left"]), float(part["top"])
    if t == "board-esp32-s3-devkitc-1":
        left_order = ["3V3.1", "3V3.2", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10", "11", "12", "13", "14", "5V", "GND.2"]
        right_order = ["GND.1", "TX", "RX", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0", "45", "48", "47", "21", "20", "19", "GND.3", "GND.4"]
        if pin in left_order:
            return (x, y + 18 + left_order.index(pin) * 9.5)
        if pin in right_order:
            return (x + 106, y + 18 + right_order.index(pin) * 9.5)
    elif t == "wokwi-hc-sr04":
        m = {"VCC": (60, 82), "TRIG": (70, 82), "ECHO": (80, 82), "GND": (90, 82)}
        if pin in m:
            return (x + m[pin][0], y + m[pin][1])
    elif t == "wokwi-ds1307":
        m = {"GND": (0, 20), "5V": (0, 30), "SDA": (0, 40), "SCL": (0, 50)}
        if pin in m:
            return (x + m[pin][0], y + m[pin][1])
    elif t == "wokwi-ds18b20":
        m = {"GND": (6, 42), "DQ": (16, 42), "VCC": (26, 42)}
        if pin in m:
            return (x + m[pin][0], y + m[pin][1])
    elif t == "wokwi-potentiometer":
        m = {"GND": (24, 86), "SIG": (39, 86), "VCC": (54, 86)}
        if pin in m:
            return (x + m[pin][0], y + m[pin][1])
    elif t == "wokwi-relay-module":
        m = {"VCC": (0, 14), "GND": (0, 30), "IN": (0, 46), "NC": (124, 14), "COM": (124, 30), "NO": (124, 46)}
        if pin in m:
            return (x + m[pin][0], y + m[pin][1])
    elif t == "wokwi-slide-switch":
        m = {"1": (12, 36), "2": (23, 36), "3": (34, 36)}
        if pin in m:
            return (x + m[pin][0], y + m[pin][1])
    elif t == "wokwi-resistor":
        m = {"1": (0, 9), "2": (58, 9)}
        if pin in m:
            return (x + m[pin][0], y + m[pin][1])
    elif t == "wokwi-led":
        m = {"A": (15, 52), "C": (25, 52)}
        if pin in m:
            return (x + m[pin][0], y + m[pin][1])
    return (x, y)


def build_wokwi_polyline(p0: tuple[float, float], p1: tuple[float, float], steps: list[str]) -> list[tuple[float, float]]:
    pts = [p0]
    cx, cy = p0
    for s in steps:
        m = re.fullmatch(r"([hv])(-?\d+(?:\.\d+)?)", str(s))
        if not m:
            continue
        axis, val = m.group(1), float(m.group(2))
        if axis == "h":
            cx += val
        else:
            cy += val
        pts.append((cx, cy))
    # Wokwi auto-joins final point orthogonally if misaligned
    if abs(cx - p1[0]) > 0.5 and abs(cy - p1[1]) > 0.5:
        pts.append((p1[0], cy))
    pts.append(p1)
    # Deduplicate consecutive equal points
    out: list[tuple[float, float]] = []
    for p in pts:
        if not out or abs(out[-1][0] - p[0]) > 0.5 or abs(out[-1][1] - p[1]) > 0.5:
            out.append(p)
    return out


def collinear_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    if abs(ay1 - ay2) < 0.5 and abs(by1 - by2) < 0.5 and abs(ay1 - by1) < 2.0:
        return max(0.0, min(max(ax1, ax2), max(bx1, bx2)) - max(min(ax1, ax2), min(bx1, bx2)))
    if abs(ax1 - ax2) < 0.5 and abs(bx1 - bx2) < 0.5 and abs(ax1 - bx1) < 2.0:
        return max(0.0, min(max(ay1, ay2), max(by1, by2)) - max(min(ay1, ay2), min(by1, by2)))
    return 0.0


def seg_cuts_rect(x1: float, y1: float, x2: float, y2: float, rx: float, ry: float, rw: float, rh: float, inset: float = 3.0) -> bool:
    bx0, by0, bx1, by1 = rx + inset, ry + inset, rx + rw - inset, ry + rh - inset
    if abs(x1 - x2) < 0.5:
        return bx0 < x1 < bx1 and max(y1, y2) > by0 and min(y1, y2) < by1
    if abs(y1 - y2) < 0.5:
        return by0 < y1 < by1 and max(x1, x2) > bx0 and min(x1, x2) < bx1
    return False


def main() -> int:
    diag = json.loads(DIAGRAM_JSON.read_text(encoding="utf-8"))
    wiring = yaml.safe_load(WIRING_YAML.read_text(encoding="utf-8"))

    parts_by_id: dict[str, dict[str, Any]] = {}
    e1: list[str] = []
    for p in diag["parts"]:
        pid = p["id"]
        if pid in parts_by_id:
            e1.append(f"重複元件 ID: {pid}")
        parts_by_id[pid] = p
        allowed = ALLOWED_ATTRS.get(p["type"])
        if allowed is not None:
            bad = set((p.get("attrs") or {}).keys()) - allowed
            if bad:
                e1.append(f"{pid} ({p['type']}) 含不支援屬性: {sorted(bad)}")

    # Build polylines
    e2: list[str] = []
    e3: list[str] = []
    e4: list[str] = []
    wire_segs: list[tuple[str, str, str, str, list[tuple[float, float, float, float]]]] = []

    for c in diag["connections"]:
        src, dst, color, steps = c[0], c[1], c[2], c[3]
        if dst.startswith("$") or src.startswith("$"):
            continue
        sc, sp = src.split(":", 1)
        dc, dp = dst.split(":", 1)
        if sc not in parts_by_id or dc not in parts_by_id:
            e1.append(f"連線引用不存在元件: {src} -> {dst}")
            continue
        p0 = part_pin_xy(parts_by_id[sc], sp)
        p1 = part_pin_xy(parts_by_id[dc], dp)
        pts = build_wokwi_polyline(p0, p1, steps)
        segs: list[tuple[float, float, float, float]] = []
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            if abs(x1 - x2) > 0.5 and abs(y1 - y2) > 0.5:
                e2.append(f"{src}->{dst} 第{i+1}段斜線: ({x1:.0f},{y1:.0f})->({x2:.0f},{y2:.0f})")
            segs.append((x1, y1, x2, y2))
            # Check penetration into non-endpoint part bodies (especially esp!)
            for pid, part in parts_by_id.items():
                if part["type"] == "wokwi-text":
                    continue
                if pid in (sc, dc) and (i == 0 or i == len(pts) - 2):
                    continue
                w, h = PART_SIZES.get(part["type"], (40, 40))
                if seg_cuts_rect(x1, y1, x2, y2, float(part["left"]), float(part["top"]), w, h):
                    e4.append(f"{src}->{dst} 第{i+1}段 ({x1:.0f},{y1:.0f})->({x2:.0f},{y2:.0f}) 穿越 {pid}")
        wire_segs.append((src, dst, color, f"{src}->{dst}", segs))

    # Strict zero collinear overlap between wires of DIFFERENT endpoints/nets (len > 4px)
    for i in range(len(wire_segs)):
        s1, d1, c1, lbl1, segs1 = wire_segs[i]
        for j in range(i + 1, len(wire_segs)):
            s2, d2, c2, lbl2, segs2 = wire_segs[j]
            same_net = ({s1, d1} & {s2, d2}) and (c1 == c2)
            for a in segs1:
                for b in segs2:
                    ov = collinear_overlap(a, b)
                    if ov > 4.0 and not same_net:
                        e3.append(f"{lbl1} ({c1}) 與 {lbl2} ({c2}) 共線重疊 {ov:.0f}px")

    # Part body & text overlap checks
    e5: list[str] = []
    phys = [p for p in diag["parts"] if p["type"] != "wokwi-text"]
    for i in range(len(phys)):
        a = phys[i]
        aw, ah = PART_SIZES.get(a["type"], (40, 40))
        ax, ay = float(a["left"]), float(a["top"])
        for j in range(i + 1, len(phys)):
            b = phys[j]
            bw, bh = PART_SIZES.get(b["type"], (40, 40))
            bx, by = float(b["left"]), float(b["top"])
            if ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
                e5.append(f"元件方塊重疊: {a['id']} vs {b['id']}")

    texts = [p for p in diag["parts"] if p["type"] == "wokwi-text"]
    for i in range(len(texts)):
        a = texts[i]
        ax, ay, at = float(a["left"]), float(a["top"]), a["attrs"]["text"]
        aw = len(at) * 6.8
        for j in range(i + 1, len(texts)):
            b = texts[j]
            bx, by, bt = float(b["left"]), float(b["top"]), b["attrs"]["text"]
            bw = len(bt) * 6.8
            if abs(ay - by) < 18 and ax < bx + bw and bx < ax + aw:
                e5.append(f"文字標籤重疊: {a['id']} vs {b['id']}")

    # Locked GPIO mapping check against wiring.yaml
    e6: list[str] = []
    esp_pins = wiring["components"]["esp32_s3"]["pins"]
    sig_gpio = {pd["signal"]: int(pd["gpio"]) for pd in esp_pins.values() if pd.get("gpio") is not None and pd.get("signal")}
    conns = {(c[0], c[1]) for c in diag["connections"]} | {(c[1], c[0]) for c in diag["connections"]}
    expected_pairs = [
        (f"esp:{sig_gpio['I2C_SDA']}", "rtc1:SDA"),
        (f"esp:{sig_gpio['I2C_SCL']}", "rtc1:SCL"),
        (f"esp:{sig_gpio['ONEWIRE']}", "temp1:DQ"),
        (f"esp:{sig_gpio['UART1_RX']}", "ultrasonic1:ECHO"),
        (f"esp:{sig_gpio['UART1_TX']}", "ultrasonic1:TRIG"),
        (f"esp:{sig_gpio['RELAY_IN1']}", "relay_topup:IN"),
        (f"esp:{sig_gpio['RELAY_IN2']}", "relay_circ:IN"),
    ]
    for a, b in expected_pairs:
        if (a, b) not in conns:
            e6.append(f"缺少鎖定腳位連線: {a} <-> {b}")

    # 7. Hand-drawn centered-ESP32 topology check
    e7: list[str] = []
    left_ids = ["sw_fuse_24v", "sw_fuse_12v", "sw_light1_sim", "led_bar1_sim", "sw_light2_sim", "led_bar2_sim", "temp1"]
    top_ids = ["ultrasonic1"]
    bottom_ids = ["rtc1", "pot_ph", "pot_tds"]
    relay_ids = ["relay_circ", "led_circ_nc", "relay_topup", "led_topup_no", "estop_sw"]

    if all(k in parts_by_id for k in left_ids + top_ids + bottom_ids + relay_ids + ["esp"]):
        esp_left = float(parts_by_id["esp"]["left"])
        esp_top = float(parts_by_id["esp"]["top"])
        esp_right = esp_left + PART_SIZES["board-esp32-s3-devkitc-1"][0]
        esp_bottom = esp_top + PART_SIZES["board-esp32-s3-devkitc-1"][1]

        left_max_x = max(float(parts_by_id[k]["left"]) + PART_SIZES[parts_by_id[k]["type"]][0] for k in left_ids)
        rel_min_x = min(float(parts_by_id[k]["left"]) for k in relay_ids)
        ult_bottom = float(parts_by_id["ultrasonic1"]["top"]) + PART_SIZES["wokwi-hc-sr04"][1]
        bot_min_y = min(float(parts_by_id[k]["top"]) for k in bottom_ids)

        if not (left_max_x < esp_left):
            e7.append(f"左側電源／燈光／溫度未全數置於 ESP32 左側（left_max_x={left_max_x:.0f} >= esp_left={esp_left:.0f}）")
        if not (esp_right < rel_min_x):
            e7.append(f"水泵繼電器群組未置於 ESP32 右側（esp_right={esp_right:.0f} >= rel_min_x={rel_min_x:.0f}）")
        if not (ult_bottom < esp_top):
            e7.append(f"超聲波 A02YYUW 未置於 ESP32 上方（ult_bottom={ult_bottom:.0f} >= esp_top={esp_top:.0f}）")
        if not (bot_min_y > esp_bottom):
            e7.append(f"RTC/pH/TDS 未置於 ESP32 下方（bot_min_y={bot_min_y:.0f} <= esp_bottom={esp_bottom:.0f}）")
    else:
        e7.append("缺少部分功能群組元件，無法完成拓撲分區檢查")

    # Render visual layout preview JPG for manual inspection via read_file
    try:
        from PIL import Image, ImageDraw
        preview_path = ROOT / "backups" / "raw_part_textures" / "_wokwi_layout_preview.jpg"
        preview_path.parent.mkdir(parents=True, exist_ok=True)
        pad = 40
        min_x, max_x, min_y, max_y = -700, 740, -110, 620
        scale = 1.0
        W = int((max_x - min_x) * scale) + pad * 2
        H = int((max_y - min_y) * scale) + pad * 2
        img = Image.new("RGB", (W, H), (26, 32, 44))
        d = ImageDraw.Draw(img)

        def tx(px: float) -> int:
            return int((px - min_x) * scale) + pad

        def ty(py: float) -> int:
            return int((py - min_y) * scale) + pad

        color_map = {
            "red": (239, 68, 68),
            "black": (15, 23, 42),
            "orange": (249, 115, 22),
            "blue": (59, 130, 246),
            "green": (34, 197, 94),
            "teal": (20, 184, 166),
            "purple": (168, 85, 247),
            "cyan": (6, 182, 212),
            "gold": (234, 179, 8),
            "brown": (161, 98, 7),
        }

        def parse_col(c: str) -> tuple[int, int, int]:
            if c in color_map:
                return color_map[c]
            if c.startswith("#") and len(c) == 7:
                return (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16))
            return (203, 213, 225)

        # Subtle zone highlight rectangles (ESP32 centered hand-drawn layout)
        zones = [
            (-670, -82, 24, 336, (168, 85, 247), "LEFT: 24V/12V POWER & LEDs"),
            (84, 262, -62, 62, (34, 197, 94), "TOP: ULTRASONIC"),
            (108, 238, 108, 384, (249, 115, 22), "CENTER: ESP32-S3"),
            (28, 405, 406, 540, (59, 130, 246), "BOTTOM: SENSORS"),
            (370, 700, 62, 392, (20, 184, 166), "RIGHT: RELAYS & PUMPS"),
        ]
        for zx0, zx1, zy0, zy1, zc, _ in zones:
            d.rectangle([tx(zx0), ty(zy0), tx(zx1), ty(zy1)], outline=zc, width=1)

        # Draw wires (with slight bright backing for black wires on dark canvas)
        for c in diag["connections"]:
            src, dst, color, steps = c[0], c[1], c[2], c[3]
            if dst.startswith("$") or src.startswith("$"):
                continue
            sc, sp = src.split(":", 1)
            dc, dp = dst.split(":", 1)
            if sc not in parts_by_id or dc not in parts_by_id:
                continue
            pts = build_wokwi_polyline(part_pin_xy(parts_by_id[sc], sp), part_pin_xy(parts_by_id[dc], dp), steps)
            rgb = parse_col(color)
            xy_pts = [(tx(px), ty(py)) for px, py in pts]
            if color == "black":
                d.line(xy_pts, fill=(100, 116, 139), width=4)
            d.line(xy_pts, fill=rgb, width=2)

        # Draw parts
        for p in phys:
            w, h = PART_SIZES.get(p["type"], (40, 40))
            x0, y0 = tx(float(p["left"])), ty(float(p["top"]))
            x1, y1 = tx(float(p["left"]) + w), ty(float(p["top"]) + h)
            fill = (51, 65, 85)
            if p["type"] == "board-esp32-s3-devkitc-1":
                fill = (30, 64, 58)
            elif p["type"] == "wokwi-relay-module":
                fill = (30, 58, 138)
            elif p["type"] == "wokwi-led":
                fill = parse_col((p.get("attrs") or {}).get("color", "white")) if (p.get("attrs") or {}).get("color") != "white" else (241, 245, 249)
            d.rectangle([x0, y0, x1, y1], fill=fill, outline=(226, 232, 240), width=2)
            txt_col = (15, 23, 42) if fill == (241, 245, 249) else (248, 250, 252)
            d.text((x0 + 3, y0 + 3), p["id"], fill=txt_col)

        # Draw wokwi-text labels
        for t in texts:
            d.text((tx(float(t["left"])), ty(float(t["top"]))), t["attrs"]["text"], fill=(253, 224, 71))

        img.save(preview_path, quality=92)
    except Exception as exc:
        e7.append(f"無法產生 Wokwi 排版預覽圖: {exc}")

    checks = [
        ("1. 元件 ID 唯一性與合法屬性檢查", e1),
        ("2. 電線正交性檢查（零斜線）", e2),
        ("3. 嚴格零異色／異網共線重疊檢查（含 HC-SR04 針腳扇出）", e3),
        ("4. 零穿越 ESP32-S3 或無關元件本體檢查", e4),
        ("5. 元件與文字標籤零重疊檢查", e5),
        ("6. 鎖定 ESP32-S3 GPIO 對應一致性檢查", e6),
        ("7. 手繪電路圖拓撲分區檢查（ESP32 置中：左電源燈光／上超聲波／下感測／右繼電器）", e7),
    ]

    print("=== Pearl Tank Wokwi diagram.json 嚴格幾何與腳位驗證 ===")
    total = 0
    for name, errs in checks:
        if not errs:
            print(f"  [PASS] {name}")
        else:
            total += len(errs)
            print(f"  [FAIL] {name}（{len(errs)} 項）")
            for e in errs[:25]:
                print(f"    - {e}")
    if total == 0:
        print(f"\n[ALL PASS] Wokwi diagram.json {len(checks)}/{len(checks)} 全數通過！")
        return 0
    print(f"\n[FAIL] 共發現 {total} 項問題，請修正 scripts/generate_all.py 後重跑。", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
