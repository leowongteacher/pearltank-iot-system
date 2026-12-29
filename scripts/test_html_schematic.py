#!/usr/bin/env python3
"""
Deterministic HTML schematic validator for docs/interactive-wiring-guide.html.

Checks:
  1. SSOT voltage, pin, domain, and wire integrity against hardware/wiring.yaml
  2. Strict orthogonal wire flow (zero diagonal segments)
  3. Zero box interior penetration (no wire segment cuts inside any component box)
  4. Zero ambiguous collinear overlap (especially strict in Zone 5 pump/relay area)
  5. Zero CJK-aware text overflow inside component boxes (title + subtitle)
  6. Offline safety, relative asset existence, and embedded JS syntax (node --check)

Exit code: 0 on PASS, 1 on any error.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print("[ERROR] 缺少 PyYAML，請執行：pip install pyyaml", file=sys.stderr)
    sys.exit(1)

ROOT = Path(__file__).resolve().parent.parent
WIRING_YAML = ROOT / "hardware" / "wiring.yaml"
HTML_PATH = ROOT / "docs" / "interactive-wiring-guide.html"


def extract_embedded_data(html: str) -> dict[str, Any]:
    m = re.search(r"const\s+DATA\s*=\s*(\{[\s\S]*?\});\s*\r?\nconst\s+STORAGE_KEY", html)
    if not m:
        raise ValueError("Cannot find embedded `const DATA = {...};` JSON payload in HTML")
    return json.loads(m.group(1))


def cjk_units(text: str) -> float:
    return sum(1.75 if ord(ch) > 127 else 1.0 for ch in str(text))


def dedup_points(pts: list[list[float]]) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    for p in pts:
        tp = (float(p[0]), float(p[1]))
        if not out or abs(out[-1][0] - tp[0]) > 1e-6 or abs(out[-1][1] - tp[1]) > 1e-6:
            out.append(tp)
    return out


def seg_intersects_box_interior(
    x1: float, y1: float, x2: float, y2: float,
    box: dict[str, Any], inset: float = 1.0,
) -> bool:
    """Return True if an axis-aligned segment enters the strict interior of box."""
    bx0 = float(box["x"]) + inset
    by0 = float(box["y"]) + inset
    bx1 = float(box["x"]) + float(box["w"]) - inset
    by1 = float(box["y"]) + float(box["h"]) - inset
    if abs(x1 - x2) < 1e-6:
        # Vertical segment
        x = x1
        sy0, sy1 = min(y1, y2), max(y1, y2)
        if bx0 < x < bx1 and sy1 > by0 and sy0 < by1:
            return True
    elif abs(y1 - y2) < 1e-6:
        # Horizontal segment
        y = y1
        sx0, sx1 = min(x1, x2), max(x1, x2)
        if by0 < y < by1 and sx1 > bx0 and sx0 < bx1:
            return True
    else:
        # Diagonal: sample conservative bounding box check + parametric clip
        t0, t1 = 0.0, 1.0
        dx, dy = x2 - x1, y2 - y1
        for p, q in [(-dx, x1 - bx0), (dx, bx1 - x1), (-dy, y1 - by0), (dy, by1 - y1)]:
            if abs(p) < 1e-9:
                if q <= 0:
                    return False
            else:
                r = q / p
                if p < 0:
                    if r > t1:
                        return False
                    t0 = max(t0, r)
                else:
                    if r < t0:
                        return False
                    t1 = min(t1, r)
        return t0 < t1
    return False


def collinear_overlap_len(
    a: tuple[float, float, float, float],
    b: tuple[float, float, float, float],
) -> tuple[float, float, float, float] | None:
    """If two axis-aligned segments overlap on same line by >2px, return overlap coords."""
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    a_h = abs(ay1 - ay2) < 1e-6
    b_h = abs(by1 - by2) < 1e-6
    a_v = abs(ax1 - ax2) < 1e-6
    b_v = abs(bx1 - bx2) < 1e-6
    if a_h and b_h and abs(ay1 - by1) < 1.5:
        lo = max(min(ax1, ax2), min(bx1, bx2))
        hi = min(max(ax1, ax2), max(bx1, bx2))
        if hi - lo > 2.0:
            return (lo, ay1, hi, ay1)
    if a_v and b_v and abs(ax1 - bx1) < 1.5:
        lo = max(min(ay1, ay2), min(by1, by2))
        hi = min(max(ay1, ay2), max(by1, by2))
        if hi - lo > 2.0:
            return (ax1, lo, ax1, hi)
    return None


def main() -> int:
    if not WIRING_YAML.is_file():
        print(f"[ERROR] 找不到 {WIRING_YAML}", file=sys.stderr)
        return 1
    if not HTML_PATH.is_file():
        print(f"[ERROR] 找不到 {HTML_PATH}", file=sys.stderr)
        return 1

    yaml_data = yaml.safe_load(WIRING_YAML.read_text(encoding="utf-8"))
    html = HTML_PATH.read_text(encoding="utf-8")
    data = extract_embedded_data(html)

    checks: list[tuple[str, list[str]]] = []

    # 1. SSOT Voltage & Pin Integrity
    e1: list[str] = []
    y_comps = yaml_data["components"]
    h_comps = data["components"]
    if set(y_comps.keys()) != set(h_comps.keys()):
        e1.append(f"元件清單不一致: missing={set(y_comps)-set(h_comps)}, extra={set(h_comps)-set(y_comps)}")
    for cid, yc in y_comps.items():
        hc = h_comps.get(cid)
        if not hc:
            continue
        for pid, yp in yc["pins"].items():
            hp = hc["pins"].get(pid)
            if not hp:
                e1.append(f"{cid}.{pid} 缺失於 HTML")
                continue
            for field in ("voltage", "max_voltage", "direction", "gnd_domain"):
                if yp.get(field) != hp.get(field):
                    e1.append(f"{cid}.{pid}.{field}: YAML={yp.get(field)} vs HTML={hp.get(field)}")

    y_wires = {w["id"]: w for w in yaml_data["wires"]}
    h_wires = {w["id"]: w for w in data["wires"]}
    if set(y_wires.keys()) != set(h_wires.keys()):
        e1.append(f"電線清單不一致: missing={set(y_wires)-set(h_wires)}, extra={set(h_wires)-set(y_wires)}")
    for wid, yw in y_wires.items():
        hw = h_wires.get(wid)
        if not hw:
            continue
        for field in ("from", "to", "layer", "color_hex", "awg"):
            if yw.get(field) != hw.get(field):
                e1.append(f"{wid}.{field}: YAML={yw.get(field)} vs HTML={hw.get(field)}")
        # Check voltage safety inside embedded HTML data
        fc, fp = hw["from"].split(".")
        tc, tp = hw["to"].split(".")
        src_p = h_comps[fc]["pins"][fp]
        dst_p = h_comps[tc]["pins"][tp]
        if float(src_p["voltage"]) > float(dst_p["max_voltage"]) + 1e-6:
            e1.append(f"{wid} 耐壓超限: {hw['from']}={src_p['voltage']}V > {hw['to']} max={dst_p['max_voltage']}V")
    checks.append((f"1. SSOT 電壓 / 耐壓 / 接地域與 {len(h_wires)} 條連線資料一致性", e1))

    # Build wire polylines
    pins_xy = data["schematic_pins"]
    waypoints = data["wire_waypoints"]
    boxes = data["schematic_boxes"]

    wire_segs: dict[str, list[tuple[float, float, float, float]]] = {}
    e2: list[str] = []
    e3: list[str] = []

    for wid, hw in h_wires.items():
        if hw["from"] not in pins_xy:
            e2.append(f"{wid} 起點端子無座標: {hw['from']}")
            continue
        if hw["to"] not in pins_xy:
            e2.append(f"{wid} 終點端子無座標: {hw['to']}")
            continue
        pts = dedup_points([pins_xy[hw["from"]], *waypoints.get(wid, []), pins_xy[hw["to"]]])
        segs: list[tuple[float, float, float, float]] = []
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            if abs(x1 - x2) > 0.5 and abs(y1 - y2) > 0.5:
                e2.append(f"{wid} 第 {i+1} 段為斜線: ({x1},{y1}) -> ({x2},{y2})")
            segs.append((x1, y1, x2, y2))
            for cid, box in boxes.items():
                if seg_intersects_box_interior(x1, y1, x2, y2, box, inset=1.0):
                    is_own_wago_endpoint = (
                        cid.startswith("wago_")
                        and (
                            (i == 0 and hw["from"].startswith(cid + "."))
                            or (i == len(pts) - 2 and hw["to"].startswith(cid + "."))
                        )
                    )
                    if not is_own_wago_endpoint:
                        e3.append(f"{wid} 第 {i+1} 段 ({x1},{y1})->({x2},{y2}) 穿過元件 {cid} ({box['x']},{box['y']},{box['w']}x{box['h']})")
        wire_segs[wid] = segs

    checks.append(("2. 電線流動與正交清晰度（零斜線）", e2))
    checks.append(("3. 零穿越元件方塊（含自身起終點外擴檢查）", e3))

    # 4. Zero ambiguous collinear overlap (and strict zero overlap in Zone 5)
    e4: list[str] = []
    wids = sorted(wire_segs.keys())
    seen_pairs: set[tuple[str, str, int, int]] = set()
    for i in range(len(wids)):
        wa_id = wids[i]
        wa = h_wires[wa_id]
        for j in range(i + 1, len(wids)):
            wb_id = wids[j]
            wb = h_wires[wb_id]
            same_net = (wa["color_hex"].lower() == wb["color_hex"].lower()) and (
                wa["from"] == wb["from"] or wa["to"] == wb["to"]
                or wa["from"] == wb["to"] or wa["to"] == wb["from"]
            )
            for si, sa in enumerate(wire_segs[wa_id]):
                for sj, sb in enumerate(wire_segs[wb_id]):
                    ov = collinear_overlap_len(sa, sb)
                    if ov is None:
                        continue
                    ox1, oy1, ox2, oy2 = ov
                    in_zone5 = max(ox1, ox2) >= 1080
                    if in_zone5 or not same_net:
                        key = (wa_id, wb_id, si, sj)
                        if key not in seen_pairs:
                            seen_pairs.add(key)
                            tag = "Zone⑤" if in_zone5 else "異色/異網"
                            ov_len = abs(ox2 - ox1) + abs(oy2 - oy1)
                            e4.append(
                                f"[{tag}] {wa_id} ({wa['color_zh']}) 與 {wb_id} ({wb['color_zh']}) 共線重疊 {ov_len:.0f}px "
                                f"at ({ox1:.0f},{oy1:.0f})-({ox2:.0f},{oy2:.0f})"
                            )
    checks.append(("4. 零歧義共線重疊檢查（Zone ⑤ 嚴格零重疊）", e4))

    # 5. Text overflow check (matches render_schematic.py CJK-aware sizing)
    e5: list[str] = []
    symbol_only = {"fuse_24v", "fuse_12v", "led_ind_24v", "led_ind_12v", "sw_light_1", "sw_light_2", "diode_d1", "diode_d2", "ph_divider"}
    for cid, c in h_comps.items():
        if cid in symbol_only:
            continue
        b = boxes.get(cid)
        if not b:
            e5.append(f"{cid} 缺少 schematic_boxes 定義")
            continue
        is_bus = cid.startswith("wago_")
        title = c["name"].replace("WAGO 221 ", "WAGO ") if is_bus else c["name"]
        base_fs = 9.5 if is_bus else (9.8 if b["w"] < 105 else 11.2)
        est_w = cjk_units(title) * base_fs * 0.59
        # Check if auto-fit is present in HTML renderer; if not, fail on overflow
        has_autofit = "autoFitFontSize" in html or "titleFontSize" in html
        if not has_autofit and est_w > b["w"] - 8:
            e5.append(f"{cid} 標題「{title}」預估寬 {est_w:.1f}px > 方塊寬 {b['w']-8}px (font={base_fs})")
        elif has_autofit:
            # Verify even down to minimum readable font 7.5px it fits
            min_w = cjk_units(title) * 7.5 * 0.59
            if min_w > b["w"] - 6:
                e5.append(f"{cid} 標題「{title}」即使縮小至 7.5px 仍溢出 ({min_w:.1f}px > {b['w']-6}px)")
        if not is_bus and b["h"] >= 54:
            sub_fs = 8.0 if b["w"] < 120 else 8.8
            max_u = (b["w"] - 14) / (sub_fs * 0.62)
            # Check renderer applies dynamic truncation
            if "maxUnits" not in html:
                sub = c["part_number"][:25] + "…" if len(c["part_number"]) > 26 else c["part_number"]
                if cjk_units(sub) > max_u:
                    e5.append(f"{cid} 副標題「{sub}」未動態截斷，溢出方塊寬 {b['w']}px")

    checks.append(("5. 元件標題與副標題寬度（零文字溢出方塊）", e5))

    # 6. Offline relative paths, asset existence, and JS syntax check
    e6: list[str] = []
    leading = re.findall(r'(?:src|href)=["\']/(?!/)', html)
    if leading:
        e6.append(f"偵測到 {len(leading)} 處開頭斜線絕對路徑 (違反 file:// 與 GH Pages 離線規範)")
    # External CDN check (must be fully offline self-contained; allow outbound <a href="https://..."> only)
    ext_scripts = re.findall(r'<script[^>]+src=["\'](https?://[^"\']+)["\']', html, flags=re.I)
    if ext_scripts:
        e6.append(f"偵測到外部 CDN script（須本地化離線載入）: {ext_scripts}")
    ext_imgs = re.findall(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', html, flags=re.I)
    if ext_imgs:
        e6.append(f"偵測到外部圖片資源（須本地化離線載入）: {ext_imgs}")
    ext_links = re.findall(r'<link[^>]+href=["\'](https?://[^"\']+)["\']', html, flags=re.I)
    if ext_links:
        e6.append(f"偵測到外部 stylesheet/link 資源（須本地化離線載入）: {ext_links}")
    # Check local relative script/link assets exist with exact case
    docs_dir = HTML_PATH.parent
    local_assets = re.findall(r'<(?:script[^>]+src|link[^>]+href)=["\']([^"\']+)["\']', html, flags=re.I)
    for asset in local_assets:
        if asset.startswith(("http://", "https://", "data:", "#")):
            continue
        asset_clean = asset.split("?", 1)[0].split("#", 1)[0]
        asset_path = docs_dir / asset_clean
        if not asset_path.is_file():
            e6.append(f"本地引用檔案不存在: docs/{asset_clean}")
        else:
            # Exact case check on Windows
            parent_entries = {p.name for p in asset_path.parent.iterdir()}
            if asset_path.name not in parent_entries:
                e6.append(f"本地引用檔案大小寫不一致: {asset}")

    # 2D CAD mouse navigation check (wheel cursor zoom + middle/right pan)
    for needle, msg in [
        ("hud-2d-tip", "缺少 2D CAD 滑鼠操作提示列 .hud-2d-tip"),
        ("vb2d", "缺少 2D 原生 SVG viewBox 平移縮放狀態 vb2d"),
        ("auxclick", "缺少中鍵防自動捲動與雙擊重置事件 auxclick"),
        ("zoom2dAt", "缺少游標錨點縮放函式 zoom2dAt"),
    ]:
        if needle not in html:
            e6.append(msg)

    # Validate every inline <script> block via node --check
    scripts = re.findall(r"<script(?:\s[^>]*)?>([\s\S]*?)</script>", html, flags=re.I)
    for idx, code in enumerate(scripts):
        if not code.strip():
            continue
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
            tf.write(code)
            tmp_path = Path(tf.name)
        try:
            res = subprocess.run(["node", "--check", str(tmp_path)], capture_output=True, text=True)
            if res.returncode != 0:
                e6.append(f"內嵌 script #{idx+1} 語法錯誤: {res.stderr.strip()[:300]}")
        finally:
            tmp_path.unlink(missing_ok=True)
    checks.append(("6. 離線相對路徑 / 本地資源存在 / 內嵌 JS 語法檢查", e6))

    # 7. High-contrast wire colors check (forbid low-contrast 藍白 / #60a5fa on white canvas)
    e7: list[str] = []
    for w in data["wires"]:
        cz = str(w.get("color_zh", ""))
        ch = str(w.get("color_hex", "")).lower()
        if "藍白" in cz or ch == "#60a5fa":
            e7.append(f"{w['id']} 仍使用低對比色「{cz} / {ch}」，必須改用高對比「深藍 / #1e3a8a」與「藍 / #2563eb」")
    if "SCL(藍白)" in html or "#60a5fa" in html.lower():
        e7.append("HTML 文字或圖例仍殘留低對比「SCL(藍白)」或「#60a5fa」")
    checks.append(("7. 高對比電線配色檢查（禁藍白/#60a5fa，須用深藍/普通藍）", e7))

    # 8. BOM Purchasing List tab parity, HKD-only pricing, link-rot defense & privacy check
    e8: list[str] = []
    scripts_dir = ROOT / "scripts"
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    from render_bom_tab import load_bom_data  # noqa: E402

    bom_html = data.get("bom")
    if not isinstance(bom_html, dict):
        e8.append("HTML DATA 缺少 bom 採購清單資料")
    else:
        bom_excel = load_bom_data()
        h_items = bom_html.get("items") or []
        x_items = bom_excel.get("items") or []
        if len(h_items) != len(x_items):
            e8.append(f"BOM 筆數與 Excel 不一致：HTML={len(h_items)} vs Excel={len(x_items)}")
        for key in ("fx_rate", "threshold_hkd", "shipping_hkd"):
            if abs(float(bom_html.get(key, -1)) - float(bom_excel.get(key, -2))) > 0.01:
                e8.append(f"BOM {key} 與 Excel 不一致：HTML={bom_html.get(key)} vs Excel={bom_excel.get(key)}")
        hs = bom_html.get("summary") or {}
        xs = bom_excel.get("summary") or {}
        for key in ("box_a_hkd", "box_b_hkd", "items_hkd", "grand_total_hkd"):
            if abs(float(hs.get(key, -1)) - float(xs.get(key, -2))) > 0.01:
                e8.append(f"BOM summary.{key} 與 Excel 不一致：HTML={hs.get(key)} vs Excel={xs.get(key)}")

        cancelled_ids = {"A12", "B28", "B31", "X1", "X2", "X3", "X4"}
        bom_json_str = json.dumps(bom_html, ensure_ascii=False)
        for bad_tok in ("human review", "#ref!", "nan", "¥", "￥"):
            if bad_tok in bom_json_str.lower():
                e8.append(f"BOM JSON 殘留不應出現之字樣／貨幣符號: {bad_tok}")
        for it in h_items:
            iid = str(it.get("id", ""))
            if iid in cancelled_ids or it.get("status") == "已取消" or it.get("channel") == "已取消":
                e8.append(f"BOM 不得包含已取消項目: {iid}")
            if not str(it.get("search_keywords") or "").strip():
                e8.append(f"BOM {iid} 缺少防失效備用搜尋詞 search_keywords")
            u = str(it.get("url") or "")
            if u and not u.startswith(("http://", "https://")):
                e8.append(f"BOM {iid} 連結協定無效: {u[:40]}")
            for num_k in ("unit_hkd", "subtotal_hkd"):
                if not isinstance(it.get(num_k), (int, float)):
                    e8.append(f"BOM {iid}.{num_k} 不是合法數值: {it.get(num_k)!r}")
            # Ensure public HTML completely omits private order/PO references
            if "order_ref" in it:
                e8.append(f"BOM {iid} 仍包含私隱欄位 order_ref")
            notes_txt = str(it.get("notes") or "")
            if re.search(r"(?:Order\s+\d+|Ref:\s*\d+|PO:\s*\d+)", notes_txt, flags=re.I):
                e8.append(f"BOM {iid}.notes 仍洩漏訂單編號: {notes_txt[:60]}")

        for bad_ui in ("bomToggleOrders", "bom-order-badge"):
            if bad_ui in html:
                e8.append(f"公開 HTML 不得殘留訂單號切換介面或樣式: {bad_ui}")
        order_leak_re = re.compile(r"(?:Order\s+\d{10,}|Ref:\s*\d{6,}|PO:\s*\d{8,}|\b\d{18,20}\b)", flags=re.I)
        if order_leak_re.search(bom_json_str):
            e8.append("BOM JSON 仍偵測到淘寶或 e絡盟訂單編號")
        m_stage_bom = re.search(r'<div class="bom-stage" id="stageBom">[\s\S]*?<div class="bom-table-wrap"', html)
        if m_stage_bom and order_leak_re.search(m_stage_bom.group(0)):
            e8.append("#stageBom HTML 仍偵測到訂單編號")

        if 'target="_blank" rel="noopener noreferrer"' not in html:
            e8.append("HTML 缺少安全外連屬性 target=\"_blank\" rel=\"noopener noreferrer\"")

    # Tab ordering: bom leftmost, 2d active by default
    tab_matches = re.findall(r'<button[^>]*class="view-tab(?:\s+active)?"[^>]*data-tab="([^"]+)"', html)
    if len(tab_matches) < 2 or tab_matches[0] != "bom" or tab_matches[1] != "2d":
        e8.append(f"分頁順序錯誤（應為 bom 在最左、2d 次之）: {tab_matches}")
    if not re.search(r'<button[^>]*class="view-tab active"[^>]*data-tab="2d"', html):
        e8.append("開啟頁面時預設 active 分頁必須維持為 2D 工程原理圖 (data-tab=\"2d\")")

    checks.append(("8. 採購清單 (BOM) Excel 一致性、全港幣計價、連結防失效與私隱檢查", e8))

    # Print summary report
    print(f"=== Pearl Tank HTML 原理圖自動化驗證（{HTML_PATH.relative_to(ROOT).as_posix()}）===")
    total_errors = 0
    for name, errs in checks:
        if not errs:
            print(f"  [PASS] {name}")
        else:
            total_errors += len(errs)
            print(f"  [FAIL] {name}（{len(errs)} 項）")
            for e in errs[:25]:
                print(f"    - {e}")
            if len(errs) > 25:
                print(f"    ... 另有 {len(errs) - 25} 項未列出")

    if total_errors == 0:
        print(f"\n[ALL PASS] {len(checks)}/{len(checks)} 檢查全數通過！電壓資料、正交走線、零穿越、零重疊、文字寬度、離線 JS、高對比配色與 BOM 分頁皆合格。")
        return 0
    print(f"\n[FAIL] 共發現 {total_errors} 項問題，請修正 scripts/render_schematic.py 後重跑。", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
