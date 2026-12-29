#!/usr/bin/env python3
"""
Deterministic anti-hallucination hardware validator for Pearl Tank (Box B).

Pure Python + PyYAML (zero LLM dependencies).
Checks:
  1. Schema integrity, unique wire IDs, forbidden cancelled components
  2. Voltage tolerance (source.voltage <= target.max_voltage) & 3.3V protection
  3. Common ground connectivity (BFS) & galvanic isolation across gnd_domains
  4. ESP32-S3 GPIO conflict, PSRAM forbidden zone (GPIO35-37), and locked pinout
  5. Safety rules: parallel indicators after fuse, top-up NO / circ NC,
     e-stop isolation from circ pump, 1N5408 flyback diodes, pH 2:1 divider

Usage:
  python scripts/verify_wiring.py
  python scripts/verify_wiring.py --self-test
"""

from __future__ import annotations

import argparse
import copy
import re
import sys
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print("[ERROR] 缺少 PyYAML，請執行：pip install pyyaml", file=sys.stderr)
    sys.exit(1)

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_YAML = ROOT / "hardware" / "wiring.yaml"

TOLERANCE_V = 1e-6


def _parse_endpoint(ref: str) -> tuple[str, str]:
    if not isinstance(ref, str) or "." not in ref:
        raise ValueError(f"無效的端子格式：{ref!r}（應為 component.pin）")
    comp, pin = ref.split(".", 1)
    return comp.strip(), pin.strip()


def _bfs_reachable(adj: dict[str, set[str]], start: str, blocked: set[str] | None = None) -> set[str]:
    blocked = blocked or set()
    if start in blocked:
        return set()
    visited = {start}
    q = deque([start])
    while q:
        cur = q.popleft()
        for nxt in adj.get(cur, ()):
            if nxt not in visited and nxt not in blocked:
                visited.add(nxt)
                q.append(nxt)
    return visited


def validate_wiring(data: dict[str, Any]) -> list[str]:
    """Return a list of deterministic error messages. Empty list == PASS."""
    errors: list[str] = []

    meta = data.get("metadata", {})
    gnd_domains = data.get("gnd_domains", {})
    components = data.get("components", {})
    wires = data.get("wires", [])

    if not components or not wires:
        return ["[SCHEMA] wiring.yaml 缺少 components 或 wires 定義"]

    # ------------------------------------------------------------------
    # 1. Forbidden cancelled components check
    # ------------------------------------------------------------------
    forbidden_terms = [str(t).lower() for t in meta.get("forbidden_components", [])]
    for cid, c in components.items():
        haystack = " ".join([
            cid,
            str(c.get("name", "")),
            str(c.get("part_number", "")),
        ]).lower()
        for term in forbidden_terms:
            if term and term in haystack:
                errors.append(f"[FORBIDDEN] 偵測到已永久取消的元件 {cid!r}（命中關鍵字：{term}）")

    # ------------------------------------------------------------------
    # 2. Wire schema & endpoint integrity
    # ------------------------------------------------------------------
    seen_wids: set[str] = set()
    valid_wires: list[dict[str, Any]] = []

    def get_pin(ref: str) -> tuple[str, str, dict[str, Any]] | None:
        try:
            comp_id, pin_id = _parse_endpoint(ref)
        except ValueError as exc:
            errors.append(f"[SCHEMA] {exc}")
            return None
        if comp_id not in components:
            errors.append(f"[SCHEMA] 元件不存在：{comp_id}（引用：{ref}）")
            return None
        pins = components[comp_id].get("pins", {})
        if pin_id not in pins:
            errors.append(f"[SCHEMA] 引腳不存在：{comp_id}.{pin_id}")
            return None
        return comp_id, pin_id, pins[pin_id]

    adj: dict[str, set[str]] = defaultdict(set)
    gnd_adj: dict[str, set[str]] = defaultdict(set)
    signal_edges: list[tuple[str, str, str, str]] = []  # (wid, a, b, layer)

    for w in wires:
        wid = w.get("id", "<missing>")
        if wid in seen_wids:
            errors.append(f"[SCHEMA] 重複的線號：{wid}")
            continue
        seen_wids.add(wid)

        ep_from = get_pin(w.get("from", ""))
        ep_to = get_pin(w.get("to", ""))
        if not ep_from or not ep_to:
            continue

        c1, p1, d1 = ep_from
        c2, p2, d2 = ep_to
        n1, n2 = f"{c1}.{p1}", f"{c2}.{p2}"
        if n1 == n2:
            errors.append(f"[SCHEMA] {wid}: 起點與終點相同（{n1}）")
            continue

        valid_wires.append(w)
        adj[n1].add(n2)
        adj[n2].add(n1)
        signal_edges.append((wid, n1, n2, w.get("layer", "")))

        if d1.get("direction") == "gnd" or d2.get("direction") == "gnd":
            if d1.get("direction") == "gnd" and d2.get("direction") == "gnd":
                gnd_adj[n1].add(n2)
                gnd_adj[n2].add(n1)
            elif d1.get("direction") == "passive" or d2.get("direction") == "passive":
                # Allow passive devices (e.g., flyback diode anode) tied to pump GND
                pass
            else:
                errors.append(
                    f"[SHORT] {wid}: 非地腳直接連至 GND（{n1} [{d1.get('direction')}] ↔ {n2} [{d2.get('direction')}]）"
                )

    # ------------------------------------------------------------------
    # 3. Voltage tolerance & 3.3V anti-backfeed check
    # ------------------------------------------------------------------
    for w in valid_wires:
        wid = w["id"]
        n1, n2 = w["from"], w["to"]
        c1, p1 = _parse_endpoint(n1)
        c2, p2 = _parse_endpoint(n2)
        d1 = components[c1]["pins"][p1]
        d2 = components[c2]["pins"][p2]

        v1, max1, dir1 = float(d1.get("voltage", 0.0)), float(d1.get("max_voltage", 0.0)), d1.get("direction")
        v2, max2, dir2 = float(d2.get("voltage", 0.0)), float(d2.get("max_voltage", 0.0)), d2.get("direction")

        # Direct source-to-source voltage mismatch
        if dir1 == "source" and dir2 == "source" and abs(v1 - v2) > 0.1:
            errors.append(f"[VOLTAGE] {wid}: 兩輸出源電壓衝突 {n1} ({v1}V) ↔ {n2} ({v2}V)")

        # Check forward and reverse tolerance according to direction
        if dir1 in ("source", "bidir") and dir2 in ("sink", "bidir", "passive"):
            if v1 > max2 + TOLERANCE_V:
                errors.append(
                    f"[VOLTAGE] {wid}: 耐壓超標！{n1} ({v1:.2f}V) > {n2} 上限 ({max2:.2f}V)"
                )
        if dir2 in ("source", "bidir") and dir1 in ("sink", "bidir", "passive"):
            if v2 > max1 + TOLERANCE_V:
                errors.append(
                    f"[VOLTAGE] {wid}: 耐壓超標！{n2} ({v2:.2f}V) > {n1} 上限 ({max1:.2f}V)"
                )

        # Check passive bus voltage propagation (e.g., 5V bus feeding 3.3V pin)
        if dir1 == "passive" and dir2 in ("sink", "bidir") and v1 > max2 + TOLERANCE_V:
            errors.append(
                f"[VOLTAGE] {wid}: 匯流排電壓超標！{n1} ({v1:.2f}V) > {n2} 上限 ({max2:.2f}V)"
            )
        if dir2 == "passive" and dir1 in ("sink", "bidir") and v2 > max1 + TOLERANCE_V:
            errors.append(
                f"[VOLTAGE] {wid}: 匯流排電壓超標！{n2} ({v2:.2f}V) > {n1} 上限 ({max1:.2f}V)"
            )

    # Anti-5V-backfeed rule: specific 3.3V modules MUST receive supply from ESP32-S3 onboard 3V3
    must_be_3v3_supply = [
        ("ads1115", "VDD"),
        ("ds3231", "VCC"),
        ("ds18b20", "VCC"),
        ("a02yyuw", "VCC"),
        ("rs485_mod", "VCC"),
    ]
    esp_3v3 = "esp32_s3.PIN_3V3_OUT"
    for cid, pid in must_be_3v3_supply:
        if cid not in components or pid not in components[cid].get("pins", {}):
            errors.append(f"[3V3] 缺少必要 3.3V 保護檢查對象：{cid}.{pid}")
            continue
        target = f"{cid}.{pid}"
        # Trace through power passive bus nodes only (e.g., wago_3v3.BUS)
        power_adj: dict[str, set[str]] = defaultdict(set)
        for w in valid_wires:
            a, b = w["from"], w["to"]
            ca, pa = _parse_endpoint(a)
            cb, pb = _parse_endpoint(b)
            da, db = components[ca]["pins"][pa], components[cb]["pins"][pb]
            if da.get("direction") in ("source", "passive", "sink") and db.get("direction") in ("source", "passive", "sink"):
                if da.get("direction") == "gnd" or db.get("direction") == "gnd":
                    continue
                power_adj[a].add(b)
                power_adj[b].add(a)
        reached = _bfs_reachable(power_adj, target)
        if esp_3v3 not in reached:
            errors.append(f"[3V3] {target} 未由 ESP32-S3 板載 3V3 腳供電")
        if "ddr_15g_5.VOUT_POS" in reached:
            errors.append(f"[3V3] 防 5V 倒灌違規：{target} 竟然連通至 5V 輸出 ddr_15g_5.VOUT_POS")

    # ------------------------------------------------------------------
    # 4. Galvanic isolation & common ground connectivity (BFS)
    # ------------------------------------------------------------------
    for w in valid_wires:
        wid = w["id"]
        c1, p1 = _parse_endpoint(w["from"])
        c2, p2 = _parse_endpoint(w["to"])
        dom1 = components[c1]["pins"][p1].get("gnd_domain")
        dom2 = components[c2]["pins"][p2].get("gnd_domain")
        if dom1 != dom2:
            errors.append(
                f"[ISOLATION] {wid}: 違規跨越電氣隔離域！{w['from']} ({dom1}) ↔ {w['to']} ({dom2})"
            )

    # Add internal ground continuity for multiple GND pins on the same component in the same domain
    # (e.g., soft_start_1.VIN_NEG <-> soft_start_1.VOUT_NEG in gnd_24v_light).
    domain_gnd_pins: dict[str, list[str]] = defaultdict(list)
    for cid, c in components.items():
        by_dom: dict[str, list[str]] = defaultdict(list)
        for pid, pdata in c.get("pins", {}).items():
            if pdata.get("direction") == "gnd":
                dom = pdata.get("gnd_domain", "")
                node = f"{cid}.{pid}"
                domain_gnd_pins[dom].append(node)
                by_dom[dom].append(node)
        for dom, nodes in by_dom.items():
            for i in range(len(nodes) - 1):
                gnd_adj[nodes[i]].add(nodes[i + 1])
                gnd_adj[nodes[i + 1]].add(nodes[i])

    for dom_id, dom_meta in gnd_domains.items():
        if not dom_meta.get("is_ground_domain", True):
            continue
        pins_in_dom = sorted(domain_gnd_pins.get(dom_id, []))
        if not pins_in_dom:
            errors.append(f"[GND] 接地域 {dom_id!r} 沒有任何 GND 腳")
            continue
        root_pin = pins_in_dom[0]
        reached = _bfs_reachable(gnd_adj, root_pin)
        disconnected = [p for p in pins_in_dom if p not in reached]
        if disconnected:
            errors.append(
                f"[GND] 接地域 {dom_id!r} 未完全共地！以 {root_pin} 為基準，未連通腳位：{', '.join(disconnected)}"
            )

    # ------------------------------------------------------------------
    # 5. ESP32-S3 GPIO conflicts, forbidden zone, and locked pinout
    # ------------------------------------------------------------------
    forbidden_gpios = set(int(g) for g in meta.get("forbidden_gpios", [35, 36, 37]))
    locked_pinout = meta.get("locked_pinout", {})
    esp = components.get("esp32_s3")
    if not esp:
        errors.append("[GPIO] 缺少主控元件 esp32_s3")
    else:
        esp_pins = esp.get("pins", {})
        gpio_to_pin: dict[int, list[str]] = defaultdict(list)
        signal_to_gpio: dict[str, int] = {}

        for pid, pdata in esp_pins.items():
            g = pdata.get("gpio")
            if g is None:
                continue
            gi = int(g)
            if gi in forbidden_gpios:
                errors.append(f"[GPIO] 嚴禁使用 PSRAM 佔用腳 GPIO{gi}（{pid}）")
            gpio_to_pin[gi].append(pid)
            sig = pdata.get("signal")
            if sig:
                signal_to_gpio[sig] = gi

        # Check duplicate GPIO allocation in pins map
        for gi, plist in gpio_to_pin.items():
            if len(plist) > 1:
                errors.append(f"[GPIO] GPIO{gi} 重複分配：{', '.join(plist)}")

        # Check if any wire references a forbidden GPIO name directly
        for w in valid_wires:
            for ref in (w["from"], w["to"]):
                cid, pid = _parse_endpoint(ref)
                if cid == "esp32_s3":
                    for fg in forbidden_gpios:
                        if pid.upper() in (f"GPIO{fg}", f"IO{fg}"):
                            errors.append(f"[GPIO] {w['id']} 違規連接 PSRAM 禁區腳位 {ref}")

        # Verify locked pinout matches metadata
        for sig_name, expected_gpio in locked_pinout.items():
            actual = signal_to_gpio.get(sig_name)
            if actual != int(expected_gpio):
                errors.append(
                    f"[GPIO] 鎖定腳位不符：{sig_name} 預期 GPIO{expected_gpio}，實際 {actual}"
                )

        # Verify strict signal pairing (SDA<->SDA, SCL<->SCL, UART1 cross, UART2, 1-Wire, relays)
        strict_pairs = [
            ("esp32_s3.GPIO8",  "ads1115.SDA",   "I²C SDA↔SDA (ADS1115)"),
            ("esp32_s3.GPIO9",  "ads1115.SCL",   "I²C SCL↔SCL (ADS1115)"),
            ("esp32_s3.GPIO8",  "ds3231.SDA",    "I²C SDA↔SDA (DS3231)"),
            ("esp32_s3.GPIO9",  "ds3231.SCL",    "I²C SCL↔SCL (DS3231)"),
            ("esp32_s3.GPIO13", "ds18b20.DQ",    "1-Wire DS18B20"),
            ("a02yyuw.TX",      "esp32_s3.GPIO5", "UART1 交叉 A02YYUW TX → GPIO5(RX)"),
            ("esp32_s3.GPIO6",  "a02yyuw.RX",    "UART1 交叉 GPIO6(TX) → A02YYUW RX"),
            ("esp32_s3.GPIO14", "rs485_mod.TXD", "UART2 GPIO14(TX) → RS485 TXD"),
            ("rs485_mod.RXD",   "esp32_s3.GPIO15", "UART2 RS485 RXD → GPIO15(RX)"),
            ("esp32_s3.GPIO21", "relay_2ch.IN1", "補水泵繼電器 GPIO21 → IN1"),
            ("esp32_s3.GPIO38", "relay_2ch.IN2", "循環泵繼電器 GPIO38 → IN2"),
        ]
        for a, b, label in strict_pairs:
            if b not in adj.get(a, set()):
                errors.append(f"[PINMAP] 缺少或錯接：{label}（預期 {a} ↔ {b}）")

        # Explicitly reject swapped I2C
        for bad_a, bad_b in [
            ("esp32_s3.GPIO8", "ads1115.SCL"),
            ("esp32_s3.GPIO9", "ads1115.SDA"),
            ("esp32_s3.GPIO8", "ds3231.SCL"),
            ("esp32_s3.GPIO9", "ds3231.SDA"),
        ]:
            if bad_b in adj.get(bad_a, set()):
                errors.append(f"[PINMAP] I²C SDA/SCL 反接：{bad_a} ↔ {bad_b}")

    # ------------------------------------------------------------------
    # 6. Safety Rules
    # ------------------------------------------------------------------
    def _passive_bus_reach(start: str, stop_at: set[str] | None = None) -> set[str]:
        """Reachability through wires and WAGO passive BUS nodes ONLY (no passing through loads)."""
        stop_at = stop_at or set()
        visited = {start}
        q = deque([start])
        while q:
            cur = q.popleft()
            for nxt in adj.get(cur, ()):
                if nxt in visited or nxt in stop_at:
                    continue
                visited.add(nxt)
                nc, np = _parse_endpoint(nxt)
                if nc.startswith("wago_") and np == "BUS":
                    q.append(nxt)
        return visited

    # 6a. Parallel 24V indicator after fuse_24v.OUT
    r24 = _passive_bus_reach("fuse_24v.OUT")
    if "led_ind_24v.POS" not in r24:
        errors.append("[SAFETY] 24V 導軌指示燈正極未直接並聯於 fuse_24v.OUT")
    for load_pin in ("sw_light_1.NC22_POS", "sw_light_2.NC22_POS"):
        if load_pin not in r24:
            errors.append(f"[SAFETY] 24V 燈光負載 {load_pin} 未直接並聯取電自 fuse_24v.OUT（疑誤接為串聯指示燈）")
    if "led_ind_24v.NEG" in adj.get("sw_light_1.NC22_POS", set()) or "led_ind_24v.NEG" in adj.get("sw_light_2.NC22_POS", set()):
        errors.append("[SAFETY] 嚴禁將 24V 指示燈與負載串聯！")

    # 6b. Parallel 12V indicator after fuse_12v.OUT
    r12 = _passive_bus_reach("fuse_12v.OUT")
    if "led_ind_12v.POS" not in r12:
        errors.append("[SAFETY] 12V 導軌指示燈正極未直接並聯於 fuse_12v.OUT")
    for load_pin in ("ddr_15g_5.VIN_POS", "orp_sensor.VCC_12V"):
        if load_pin not in r12:
            errors.append(f"[SAFETY] 12V 負載 {load_pin} 未直接並聯取電自 fuse_12v.OUT（疑誤接為串聯指示燈）")
    if "led_ind_12v.NEG" in adj.get("ddr_15g_5.VIN_POS", set()) or "led_ind_12v.NEG" in adj.get("orp_sensor.VCC_12V", set()):
        errors.append("[SAFETY] 嚴禁將 12V 指示燈與負載串聯！")

    # 6c. Pump fail-safe relay contacts: Pump 1 (top-up) MUST be NO1; Pump 2 (circ) MUST be NC2
    if "pump1_topup.POS" not in adj.get("relay_2ch.NO1", set()):
        errors.append("[SAFETY] 補水泵（pump1_topup.POS）必須接繼電器第 1 路 NO1（常開）防淹水！")
    if adj.get("relay_2ch.NC1", set()):
        errors.append(f"[SAFETY] 補水泵繼電器 NC1 必須空置，實際連接：{sorted(adj['relay_2ch.NC1'])}")

    if "pump2_circ.POS" not in adj.get("relay_2ch.NC2", set()):
        errors.append("[SAFETY] 主循環泵（pump2_circ.POS）必須接繼電器第 2 路 NC2（常閉）保溶氧！")
    if adj.get("relay_2ch.NO2", set()):
        errors.append(f"[SAFETY] 主循環泵繼電器 NO2 必須空置，實際連接：{sorted(adj['relay_2ch.NO2'])}")

    # E-stop MUST NOT interrupt circulation pump
    estop_neighbors = adj.get("estop_la38.IN", set()) | adj.get("estop_la38.OUT", set())
    for forbidden_estop in ("psu_pump2.V_POS", "relay_2ch.COM2", "relay_2ch.NC2", "pump2_circ.POS"):
        if forbidden_estop in estop_neighbors:
            errors.append(f"[SAFETY] LA38 急停按鈕嚴禁串接主循環泵迴路（連至 {forbidden_estop}）！")

    # 6d. Flyback diodes (1N5408: CATHODE -> POS, ANODE -> NEG)
    flyback_checks = [
        ("diode_d1", "pump1_topup", "補水泵"),
        ("diode_d2", "pump2_circ", "主循環泵"),
    ]
    for d_id, p_id, label in flyback_checks:
        if f"{p_id}.POS" not in adj.get(f"{d_id}.CATHODE", set()):
            errors.append(f"[SAFETY] {label}續流二極管 {d_id}.CATHODE 必須接 {p_id}.POS（防反接）")
        if f"{p_id}.NEG" not in adj.get(f"{d_id}.ANODE", set()):
            errors.append(f"[SAFETY] {label}續流二極管 {d_id}.ANODE 必須接 {p_id}.NEG（防反接）")

    # 6e. pH-4502C 2:1 voltage divider before ADS1115 AIN0
    if "ads1115.AIN0" in adj.get("ph_4502c.PO", set()):
        errors.append("[SAFETY] pH-4502C PO 嚴禁直連 ADS1115 AIN0，必須經過 10kΩ+10kΩ 2:1 分壓器！")
    if "ph_divider.IN" not in adj.get("ph_4502c.PO", set()):
        errors.append("[SAFETY] pH-4502C PO 未接至 ph_divider.IN")
    if "ads1115.AIN0" not in adj.get("ph_divider.OUT", set()):
        errors.append("[SAFETY] ph_divider.OUT 未接至 ads1115.AIN0")
    div_params = components.get("ph_divider", {}).get("params", {})
    r_top = float(div_params.get("r_top_ohm", 0.0))
    r_bot = float(div_params.get("r_bottom_ohm", 0.0))
    v_in = float(div_params.get("vin_worst_v", 5.0))
    if r_top != 10000.0 or r_bot != 10000.0:
        errors.append(f"[SAFETY] pH 分壓電阻必須為 10kΩ + 10kΩ，實際：{r_top}Ω / {r_bot}Ω")
    else:
        v_div = v_in * r_bot / (r_top + r_bot)
        if v_div > 3.3 + TOLERANCE_V:
            errors.append(f"[SAFETY] pH 分壓輸出 {v_div:.2f}V 超過 3.3V 上限")

    # 6f. Wire Gauge (AWG) ampacity safety check (smaller AWG number = thicker wire)
    power_5v_ids = {"W24", "W25", "W26", "W27", "W29", "W30", "W32", "W33", "W34", "W35"}
    pump_load_ids = {f"W{n}" for n in range(62, 73)}
    for w in valid_wires:
        wid = w["id"]
        awg_raw = str(w.get("awg", "")).strip()
        m_awg = re.search(r"(\d+)", awg_raw)
        if not m_awg:
            errors.append(f"[AWG] {wid}: 缺少有效線徑規格 ({awg_raw!r})")
            continue
        awg_num = int(m_awg.group(1))
        layer = w.get("layer", "")
        if layer in ("light_24v", "power_12v") or wid in pump_load_ids:
            max_awg = 20
        elif wid in power_5v_ids:
            max_awg = 22
        else:
            max_awg = 24
        if awg_num > max_awg:
            errors.append(
                f"[AWG] {wid} ({layer}) 線徑過幼：{awg_num} AWG（安全上限為 ≤ {max_awg} AWG，數字越小越粗）"
            )

    # 6g. Physical one-wire-per-hole terminal capacity check (WAGO 221 / DIN busbars)
    pin_wire_counts: dict[str, list[str]] = defaultdict(list)
    for w in valid_wires:
        pin_wire_counts[w["from"]].append(w["id"])
        pin_wire_counts[w["to"]].append(w["id"])
    for cid, c in components.items():
        params = c.get("params", {}) or {}
        max_ports = params.get("max_ports")
        if max_ports is not None:
            bus_ref = f"{cid}.BUS"
            attached = pin_wire_counts.get(bus_ref, [])
            if len(attached) > int(max_ports):
                errors.append(
                    f"[CAPACITY] {cid}（{c.get('part_number', '')}）違反一孔一線原則："
                    f"已接 {len(attached)} 條線 ({', '.join(attached)})，超過實體可用孔數上限 {int(max_ports)} 孔！"
                )
        elif cid.startswith("wago_"):
            errors.append(f"[CAPACITY] 匯流排元件 {cid} 缺少 params.max_ports 實體孔數定義")

    # 6h. Mean Well DDR-15G-5 official datasheet terminal orientation lock
    ddr = components.get("ddr_15g_5", {})
    ddr_p = ddr.get("params", {}) or {}
    if (
        ddr_p.get("terminal_layout") != "top_output_bottom_input"
        or ddr_p.get("pin1_top_left") != "VOUT_POS"
        or ddr_p.get("pin2_top_right") != "VOUT_NEG"
        or ddr_p.get("pin3_bottom_left") != "VIN_NEG"
        or ddr_p.get("pin4_bottom_right") != "VIN_POS"
    ):
        errors.append(
            "[DATASHEET] ddr_15g_5 端子方向未鎖定原廠下入上出規格"
            "（頂 Pin1=+Vo/Pin2=-Vo，底 Pin3=-Vin/Pin4=+Vin）"
        )

    # 6i. Global single-port terminal capacity check (every non-max_ports pin <= 1 wire unless allowlisted)
    default_allow_multi = {
        "esp32_s3.GPIO8",
        "esp32_s3.GPIO9",
        "pump1_topup.POS",
        "pump1_topup.NEG",
        "pump2_circ.POS",
        "pump2_circ.NEG",
    }
    allow_multi = set(meta.get("allow_multi_wire_pins") or default_allow_multi)
    for pin_ref, attached in sorted(pin_wire_counts.items()):
        cid, pid = _parse_endpoint(pin_ref)
        params = components.get(cid, {}).get("params", {}) or {}
        if params.get("max_ports") is not None and pid == "BUS":
            continue  # Already verified by Rule 6g
        if len(attached) > 1 and pin_ref not in allow_multi:
            errors.append(
                f"[CAPACITY_SINGLE] 非匯流排單孔端子 {pin_ref} 違反一孔一線原則："
                f"塞入 {len(attached)} 條線 ({', '.join(attached)})！請增設 WAGO 分線排或列入合法豁免白名單。"
            )

    # 6j. Physical enclosure width/depth budget check for din_rail & wago_zone
    enc = meta.get("enclosure", {}) or {}
    usable_rail_w = float(enc.get("usable_rail_width_mm", 250.0))
    usable_wago_w = float(enc.get("usable_wago_zone_width_mm", 255.0))
    usable_depth = float(enc.get("usable_depth_mm", 90.0))
    end_clamp_mm = float(enc.get("end_clamp_total_mm", 16.0))

    din_w_sum = 0.0
    wago_w_sum = 0.0
    for cid, c in components.items():
        mnt = c.get("mounting")
        params = c.get("params", {}) or {}
        if mnt in ("din_rail", "wago_zone"):
            w_mm = params.get("width_mm")
            d_mm = params.get("depth_mm")
            if w_mm is None or d_mm is None:
                errors.append(f"[ENCLOSURE_DIM] {cid} ({mnt}) 缺少實物寬深尺寸 params.width_mm / depth_mm")
                continue
            w_f, d_f = float(w_mm), float(d_mm)
            if d_f > usable_depth:
                errors.append(f"[ENCLOSURE_DEPTH] {cid} 實深 {d_f:.1f}mm 超過箱體可用淨深 {usable_depth:.1f}mm")
            if mnt == "din_rail":
                din_w_sum += w_f
            else:
                wago_w_sum += w_f
    if din_w_sum + end_clamp_mm > usable_rail_w:
        errors.append(
            f"[ENCLOSURE_WIDTH] 上排 35mm DIN 導軌總寬 {din_w_sum + end_clamp_mm:.1f}mm "
            f"（含端擋 {end_clamp_mm:.0f}mm）超出可用淨寬 {usable_rail_w:.1f}mm！"
        )
    if wago_w_sum > usable_wago_w:
        errors.append(
            f"[ENCLOSURE_WIDTH] 中排 WAGO 分線區總寬 {wago_w_sum:.1f}mm 超出可用淨寬 {usable_wago_w:.1f}mm！"
        )

    # 6k. Datasheet specs & firmware RGB static ban
    rs485 = components.get("rs485_mod", {})
    rs485_p = rs485.get("params", {}) or {}
    rs485_pn = str(rs485.get("part_number", ""))
    if (
        "TTL TO RS485 (C)" not in rs485_pn
        or not bool(rs485_p.get("isolated", False))
        or not bool(rs485_p.get("power_iso", False))
        or not bool(rs485_p.get("signal_iso", False))
    ):
        errors.append(
            "[RS485_ISO] rs485_mod 必須為已確實之 TTL TO RS485 (C) 一體電源+數字雙隔離模組"
        )
    stale_rs485_terms = ("小紅板", "淘寶紅板", "隔離紅板", "2500Vrms")
    for text_src, txt in [
        ("rs485_mod.notes", str(rs485.get("notes", ""))),
        ("W44.notes", next((str(w.get("notes", "")) for w in valid_wires if w.get("id") == "W44"), "")),
    ]:
        for term in stale_rs485_terms:
            if term in txt:
                errors.append(f"[RS485_ISO] {text_src} 殘留過時或未佐證字樣：{term!r}")

    ph_comp = components.get("ph_4502c", {})
    ph_order = (ph_comp.get("params", {}) or {}).get("pin_order")
    if ph_order != ["V+", "G", "G", "Po", "Do", "To"]:
        errors.append(
            f"[DATASHEET] ph_4502c.params.pin_order 必須鎖定實物 6 針 ['V+', 'G', 'G', 'Po', 'Do', 'To']，實際：{ph_order}"
        )

    rel_comp = components.get("relay_2ch", {})
    rel_p = rel_comp.get("params", {}) or {}
    if rel_p.get("trigger_mode") != "active_high" or int(rel_p.get("pulldown_ohm", 0)) != 10000:
        errors.append(
            "[RELAY_MODE] relay_2ch 必須鎖定 trigger_mode: 'active_high' 且 pulldown_ohm: 10000"
        )

    # Static firmware scan: forbid onboard RGB LED APIs when GPIO38 drives Relay IN2
    circ_gpio = (components.get("esp32_s3", {}).get("pins", {}).get("GPIO38", {}) or {}).get("gpio")
    fw_dir = ROOT / "firmware"
    if circ_gpio == 38 and fw_dir.is_dir():
        rgb_pat = re.compile(r"\b(neopixelWrite|rgbLedWrite|RGB_BUILTIN|FastLED|Adafruit_NeoPixel)\b")
        for fw_file in sorted(fw_dir.rglob("*")):
            if fw_file.suffix.lower() not in (".ino", ".h", ".hpp", ".c", ".cpp"):
                continue
            raw = fw_file.read_text(encoding="utf-8", errors="ignore")
            # Strip comments before scanning so warning comments don't trigger false positives
            stripped = re.sub(r"/\*[\s\S]*?\*/", "", raw)
            stripped = re.sub(r"//.*", "", stripped)
            m_rgb = rgb_pat.search(stripped)
            if m_rgb:
                errors.append(
                    f"[FW_RGB_BAN] {fw_file.relative_to(ROOT).as_posix()} 在 GPIO38 用作循環泵繼電器時呼叫禁用 RGB API：{m_rgb.group(1)}"
                )

    # 6l. Hard PSU overload guard (>125% = FAIL; 80%-125% = WARN via collect_warnings)
    psu_loads = _compute_psu_loads(data)
    for psu_id, info in psu_loads.items():
        if info["ratio"] > 1.25:
            errors.append(
                f"[PSU_OVERLOAD] {psu_id} 負載 {info['i_load']:.2f}A 遠超額定 {info['rated_a']:.2f}A "
                f"({info['ratio']*100:.1f}% > 125% 上限)！"
            )

    return errors


def _compute_psu_loads(data: dict[str, Any]) -> dict[str, dict[str, float]]:
    comps = data.get("components", {})
    out: dict[str, dict[str, float]] = {}

    psu24 = comps.get("psu_24v_light", {})
    r24 = float((psu24.get("params") or {}).get("rated_a", 0.0))
    if r24 > 0:
        v24 = float((psu24.get("params") or {}).get("vout_v", 24.0))
        i_load = 0.0
        for lid in ("led_bar_1", "led_bar_2", "led_ind_24v"):
            req = float(((comps.get(lid, {}).get("params") or {}).get("r_eq_ohm", 0.0)))
            if req > 0:
                i_load += v24 / req
        out["psu_24v_light"] = {"i_load": i_load, "rated_a": r24, "ratio": i_load / r24}

    psu12 = comps.get("psu_12v_main", {})
    r12 = float((psu12.get("params") or {}).get("rated_a", 0.0))
    if r12 > 0:
        v12 = float((psu12.get("params") or {}).get("vout_v", 12.0))
        i_load = 0.0
        r_ind = float(((comps.get("led_ind_12v", {}).get("params") or {}).get("r_eq_ohm", 0.0)))
        if r_ind > 0:
            i_load += v12 / r_ind
        # DDR-15G-5 peak ~15W / 0.86 eff / 12V ≈ 1.45A + ORP sensor ~0.05A
        i_load += 1.45 + 0.05
        out["psu_12v_main"] = {"i_load": i_load, "rated_a": r12, "ratio": i_load / r12}

    return out


def collect_warnings(data: dict[str, Any]) -> list[str]:
    """Return non-fatal engineering warnings (e.g. PSU >80% derating, busbars nearly full)."""
    warns: list[str] = []
    comps = data.get("components", {})
    wires = data.get("wires", [])

    # PSU derating warning (>80% rated)
    for psu_id, info in _compute_psu_loads(data).items():
        if info["ratio"] > 0.80:
            warns.append(
                f"[WARN][PSU_DERATING] {psu_id} ({comps[psu_id].get('name', '')}) 估算負載 "
                f"{info['i_load']:.2f}A / 額定 {info['rated_a']:.2f}A = {info['ratio']*100:.1f}% "
                f"（超過長期 80% 降額建議；下單前必核實實物瓦數或升級至 ≥2.5A 款）"
            )

    # Busbar capacity warning (0 or 1 spare port)
    pin_counts: dict[str, int] = defaultdict(int)
    for w in wires:
        pin_counts[w["from"]] += 1
        pin_counts[w["to"]] += 1
    for cid, c in comps.items():
        mp = (c.get("params") or {}).get("max_ports")
        if mp is not None:
            used = pin_counts.get(f"{cid}.BUS", 0)
            spare = int(mp) - used
            if spare <= 1:
                warns.append(f"[WARN][BUSBAR_TIGHT] {cid} 已用 {used}/{int(mp)} 孔（剩餘 {spare} 孔）")
    return warns


def run_self_test(base_data: dict[str, Any]) -> bool:
    """Inject 6 known hardware faults and confirm validator catches every single one."""
    cases: list[tuple[str, Any, str]] = []

    # 1. Direct 5V pH -> AIN0
    d1 = copy.deepcopy(base_data)
    d1["wires"] = [w for w in d1["wires"] if w["id"] not in ("W57", "W58")]
    d1["wires"].append({"id": "W99", "layer": "signals", "from": "ph_4502c.PO", "to": "ads1115.AIN0"})
    cases.append(("直接將 5V pH PO 灌入 ADS1115 AIN0", d1, "VOLTAGE"))

    # 2. Forbidden GPIO36 (PSRAM)
    d2 = copy.deepcopy(base_data)
    d2["components"]["esp32_s3"]["pins"]["GPIO36"] = {
        "voltage": 3.3, "max_voltage": 3.6, "direction": "source", "gnd_domain": "gnd_logic", "gpio": 36
    }
    cases.append(("違規使用 PSRAM 佔用腳 GPIO36", d2, "GPIO36"))

    # 3. Series 24V indicator
    d3 = copy.deepcopy(base_data)
    for w in d3["wires"]:
        if w["id"] == "W05":
            w["from"] = "led_ind_24v.NEG"
    cases.append(("24V 指示燈誤接為串聯負載", d3, "串聯"))

    # 4. Top-up pump wired to NC1
    d4 = copy.deepcopy(base_data)
    for w in d4["wires"]:
        if w["id"] == "W64":
            w["from"] = "relay_2ch.NC1"
    cases.append(("補水泵誤接 NC1（當機恐淹水）", d4, "NO1"))

    # 5. Circulation pump wired to NO2
    d5 = copy.deepcopy(base_data)
    for w in d5["wires"]:
        if w["id"] == "W69":
            w["from"] = "relay_2ch.NO2"
    cases.append(("主循環泵誤接 NO2（斷電缺氧）", d5, "NC2"))

    # 6. Disconnected ADS1115 GND
    d6 = copy.deepcopy(base_data)
    d6["wires"] = [w for w in d6["wires"] if w["id"] != "W37"]
    cases.append(("ADS1115 GND 斷線未共地", d6, "ads1115.GND"))

    # 7. Undersized wire gauge on 24V trunk (28 AWG)
    d7 = copy.deepcopy(base_data)
    for w in d7["wires"]:
        if w["id"] == "W01":
            w["awg"] = "28 AWG"
    cases.append(("24V 主幹線誤用過幼線徑 (28 AWG)", d7, "AWG"))

    # 8. One-wire-per-hole capacity overflow (e.g., 11 wires stuffed into 8-port bridged WAGO)
    d8 = copy.deepcopy(base_data)
    d8["components"]["wago_gnd_logic"]["params"]["max_ports"] = 8
    cases.append(("邏輯 GND 11 條線硬塞進 8 孔 WAGO（違反一孔一線）", d8, "CAPACITY"))

    # 9. DDR-15G-5 datasheet terminal orientation tampering
    d9 = copy.deepcopy(base_data)
    d9["components"]["ddr_15g_5"]["params"]["terminal_layout"] = "top_input_bottom_output"
    cases.append(("DDR-15G-5 上下輸入輸出規格倒置", d9, "DATASHEET"))

    # 10. Single screw hole stuffed with 3 wires (fuse_24v.OUT)
    d10 = copy.deepcopy(base_data)
    for w in d10["wires"]:
        if w["id"] in ("W05", "W06"):
            w["from"] = "fuse_24v.OUT"
    cases.append(("單孔螺絲端子 fuse_24v.OUT 硬塞 3 條線", d10, "CAPACITY_SINGLE"))

    # 11. DIN rail width overflow (>250mm usable)
    d11 = copy.deepcopy(base_data)
    d11["components"]["wago_gnd_logic"]["params"]["width_mm"] = 180.0
    cases.append(("上排 35mm DIN 導軌總寬超標 (>250mm)", d11, "ENCLOSURE_WIDTH"))

    # 12. RS485 non-isolated regression
    d12 = copy.deepcopy(base_data)
    d12["components"]["rs485_mod"]["part_number"] = "Generic TTL-RS485"
    d12["components"]["rs485_mod"]["params"]["isolated"] = False
    cases.append(("RS485 退化為非隔離模組（破壞 12V ORP 隔離）", d12, "RS485_ISO"))

    print("=== verify_wiring.py 負向故障注入自我測試 ===")
    all_ok = True
    for name, mutated, keyword in cases:
        errs = validate_wiring(mutated)
        caught = any(keyword in e for e in errs)
        status = "PASS（成功攔截）" if caught else "FAIL（漏網）"
        print(f"  [{status}] {name}")
        if not caught:
            all_ok = False
            print(f"      預期包含：{keyword!r}，實際錯誤：{errs}")
    return all_ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Pearl Tank 確定性硬體安全驗證器")
    parser.add_argument("yaml_path", nargs="?", default=str(DEFAULT_YAML), help="wiring.yaml 路徑")
    parser.add_argument("--self-test", action="store_true", help="執行 6 項故障注入自我測試")
    args = parser.parse_args()

    path = Path(args.yaml_path)
    if not path.is_file():
        print(f"[ERROR] 找不到檔案：{path}", file=sys.stderr)
        return 1

    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if args.self_test:
        ok = run_self_test(data)
        print(f"\n自我測試結果：{'12/12 全部攔截成功' if ok else '存在未攔截項目'}")
        return 0 if ok else 1

    errors = validate_wiring(data)
    n_comp = len(data.get("components", {}))
    n_wire = len(data.get("wires", []))

    print(f"=== Pearl Tank 硬體規則驗證（{path.name}：{n_comp} 元件 / {n_wire} 連線）===")
    if errors:
        print(f"[FAIL] 偵測到 {len(errors)} 項錯誤：")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("  [PASS] 禁用舊元件檢查（DDR-15G-3.3 / 滅火貼 / 門縫風扇 / UKK80A 不存在）")
    print("  [PASS] 耐壓與 3.3V 防倒灌檢查（所有連線 source.V <= target.max_V）")
    print("  [PASS] 5 個獨立接地域共地連通性與電氣隔離檢查（BFS）")
    print("  [PASS] ESP32-S3 腳位衝突、PSRAM 禁區（GPIO35-37）與鎖定腳位表檢查")
    print("  [PASS] 24V/12V 導軌指示燈並聯、補水泵 NO / 循環泵 NC、急停隔離、1N5408 續流、pH 2:1 分壓與 AWG 線徑安全檢查")
    print("  [PASS] 全域一孔一線 (6i)、雙排寬深預算 (6j)、Waveshare(C)/PH-4502C/繼電器/韌體禁 RGB (6k)、火牛負載上限 (6l)")
    warnings = collect_warnings(data)
    if warnings:
        print(f"\n[WARNINGS] 偵測到 {len(warnings)} 項工程提醒：")
        for wn in warnings:
            print(f"  - {wn}")
    print("\n[ALL PASS] 零錯誤！可進入 SPICE 驗算與一鍵生成。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
