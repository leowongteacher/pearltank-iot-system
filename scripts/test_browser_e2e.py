#!/usr/bin/env python3
"""
Isolated Real-Chrome CDP E2E Verifier for Pearl Tank (docs/interactive-wiring-guide.html).

Zero external dependencies (Python stdlib only — no Playwright/Selenium install required).
Why this exists:
  Pressing F5 on an HTML file in the IDE launches a temporary-profile debug Chrome on port 9222
  without --remote-allow-origins=* or the default-profile DevToolsActivePort file, causing the
  IDE's /browser tool to fail with "DevToolsActivePort not found" / HTTP 403.
  This script spawns a dedicated isolated headless Chrome instance on an OS-assigned free port
  with its own temporary profile, so it NEVER conflicts with F5, port 9222, or user browsing.

Usage:
  python scripts/test_browser_e2e.py
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
WIRING_YAML = ROOT / "hardware" / "wiring.yaml"
HTML_PATH = ROOT / "docs" / "interactive-wiring-guide.html"
SHOT_DIR = ROOT / "backups" / "raw_part_textures"


def load_expected_counts() -> tuple[int, int]:
    try:
        import yaml
        data = yaml.safe_load(WIRING_YAML.read_text(encoding="utf-8"))
        return len(data.get("components", {})), len(data.get("wires", []))
    except Exception:
        return 38, 73

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def find_browser() -> str:
    for p in CHROME_CANDIDATES:
        if Path(p).is_file():
            return p
    raise FileNotFoundError("找不到 Chrome 或 Edge 執行檔，無法執行實機瀏覽器驗證。")


def pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class CDPClient:
    """Minimal RFC 6455 WebSocket client speaking Chrome DevTools Protocol."""

    def __init__(self, ws_url: str, timeout: float = 20.0) -> None:
        u = urllib.parse.urlparse(ws_url)
        host = u.hostname or "127.0.0.1"
        port = u.port or 80
        path = u.path or "/"
        if u.query:
            path += "?" + u.query

        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))

        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("WebSocket handshake closed prematurely")
            buf += chunk
        header_raw, self._rx_buf = buf.split(b"\r\n\r\n", 1)
        header_txt = header_raw.decode("latin1")
        if "101" not in header_txt.splitlines()[0]:
            raise RuntimeError(f"WebSocket handshake failed: {header_txt.splitlines()[0]}")
        expected = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        if expected.lower() not in header_txt.lower():
            raise RuntimeError("WebSocket Sec-WebSocket-Accept mismatch")

        self._next_id = 1
        self.console_errors: list[str] = []
        self.console_warnings: list[str] = []
        self.exceptions: list[str] = []
        self.failed_loads: list[str] = []

    def _read_exact(self, n: int) -> bytes:
        while len(self._rx_buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise EOFError("WebSocket connection closed")
            self._rx_buf += chunk
        out = self._rx_buf[:n]
        self._rx_buf = self._rx_buf[n:]
        return out

    def _send_frame(self, opcode: int, payload: bytes) -> None:
        mask = os.urandom(4)
        length = len(payload)
        hdr = bytearray([0x80 | opcode])
        if length < 126:
            hdr.append(0x80 | length)
        elif length < 65536:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack("!H", length))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack("!Q", length))
        hdr.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
        self.sock.sendall(bytes(hdr) + masked)

    def _recv_message(self) -> dict[str, Any]:
        chunks: list[bytes] = []
        while True:
            b1, b2 = self._read_exact(2)
            fin = bool(b1 & 0x80)
            opcode = b1 & 0x0F
            masked = bool(b2 & 0x80)
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._read_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._read_exact(8))[0]
            mask = self._read_exact(4) if masked else b""
            data = self._read_exact(length)
            if masked:
                data = bytes(b ^ mask[i & 3] for i, b in enumerate(data))

            if opcode == 0x8:  # close
                raise EOFError("WebSocket closed by browser")
            if opcode == 0x9:  # ping -> pong
                self._send_frame(0xA, data)
                continue
            if opcode == 0xA:  # pong
                continue
            if opcode in (0x0, 0x1):
                chunks.append(data)
                if fin:
                    return json.loads(b"".join(chunks).decode("utf-8"))

    def _record_event(self, msg: dict[str, Any]) -> None:
        method = msg.get("method")
        params = msg.get("params", {})
        if method == "Runtime.exceptionThrown":
            det = params.get("exceptionDetails", {})
            txt = det.get("text", "")
            exc_desc = (det.get("exception") or {}).get("description", "")
            self.exceptions.append(f"{txt} {exc_desc}".strip())
        elif method == "Runtime.consoleAPICalled":
            ctype = params.get("type")
            args = " ".join(str(a.get("value", a.get("description", ""))) for a in params.get("args", [])).strip()
            if ctype == "error":
                self.console_errors.append(args)
            elif ctype == "warning":
                self.console_warnings.append(args)
        elif method == "Log.entryAdded":
            ent = params.get("entry", {})
            lvl = ent.get("level")
            txt = f"[{ent.get('source', '')}] {ent.get('text', '')}".strip()
            if lvl == "error":
                self.console_errors.append(txt)
            elif lvl == "warning":
                self.console_warnings.append(txt)
        elif method == "Network.loadingFailed":
            if not params.get("canceled"):
                self.failed_loads.append(f"{params.get('type', '')}: {params.get('errorText', '')}".strip())

    def call(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        cid = self._next_id
        self._next_id += 1
        body = {"id": cid, "method": method}
        if params:
            body["params"] = params
        self._send_frame(0x1, json.dumps(body).encode("utf-8"))
        while True:
            msg = self._recv_message()
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method} error: {msg['error']}")
                return msg.get("result", {})
            self._record_event(msg)

    def eval_js(self, expr: str, await_promise: bool = False) -> Any:
        res = self.call("Runtime.evaluate", {
            "expression": expr,
            "returnByValue": True,
            "awaitPromise": await_promise,
        })
        if "exceptionDetails" in res:
            raise RuntimeError(f"JS eval exception: {res['exceptionDetails']}")
        return (res.get("result") or {}).get("value")

    def screenshot(self, out_path: Path) -> None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        res = self.call("Page.captureScreenshot", {"format": "png"})
        out_path.write_bytes(base64.b64decode(res["data"]))

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


def wait_for_page_ws(port: int, timeout: float = 15.0) -> str:
    deadline = time.time() + timeout
    url = f"http://127.0.0.1:{port}/json/list"
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2.0) as resp:
                targets = json.loads(resp.read().decode("utf-8"))
                for t in targets:
                    if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                        return str(t["webSocketDebuggerUrl"])
        except Exception:
            time.sleep(0.25)
    raise TimeoutError(f"等待 Chrome CDP 端點逾時（port {port}）")


def main() -> int:
    if not HTML_PATH.is_file():
        print(f"[ERROR] 找不到檔案：{HTML_PATH}", file=sys.stderr)
        return 1

    browser_exe = find_browser()
    exp_comp, exp_wire = load_expected_counts()
    port = pick_free_port()
    tmp_dir = Path(tempfile.mkdtemp(prefix="pearl_chrome_e2e_"))
    file_url = HTML_PATH.resolve().as_uri()
    SHOT_DIR.mkdir(parents=True, exist_ok=True)

    cmd = [
        browser_exe,
        "--headless=new",
        f"--remote-debugging-port={port}",
        "--remote-allow-origins=*",
        f"--user-data-dir={tmp_dir}",
        "--use-gl=angle",
        "--use-angle=swiftshader",
        "--enable-webgl",
        "--enable-unsafe-swiftshader",
        "--ignore-gpu-blocklist",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-gpu-sandbox",
        "--window-size=1920,1080",
        "about:blank",
    ]

    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    client: CDPClient | None = None
    checks: list[tuple[str, list[str]]] = []

    try:
        ws_url = wait_for_page_ws(port)
        client = CDPClient(ws_url)
        client.call("Page.enable")
        client.call("Runtime.enable")
        client.call("Log.enable")
        client.call("Network.enable")

        client.call("Page.navigate", {"url": file_url})
        for _ in range(40):
            if client.eval_js("document.readyState") == "complete":
                break
            time.sleep(0.15)
        time.sleep(0.6)

        # 1. Tab 1 — 2D Schematic & CAD Mouse Controls (+ cold-start check for __PEARL_3D_SHARED__)
        e1: list[str] = []
        shared_cold = bool(client.eval_js("Boolean(window.__PEARL_3D_SHARED__)"))
        if not shared_cold:
            e1.append("初始頁面尚未定義 window.__PEARL_3D_SHARED__（Tab 5 冷啟動將無法即時繪製）")
        n_comp = client.eval_js("document.querySelectorAll('.comp-group').length")
        n_wire = client.eval_js("document.querySelectorAll('.wire-path').length")
        has_tip = bool(client.eval_js("!!document.querySelector('.hud-2d-tip')"))
        if n_comp != exp_comp:
            e1.append(f"2D 元件數錯誤：預期 {exp_comp}，實際 {n_comp}")
        if n_wire != exp_wire:
            e1.append(f"2D 電線數錯誤：預期 {exp_wire}，實際 {n_wire}")
        if not has_tip:
            e1.append("缺少 2D CAD 操作提示列 .hud-2d-tip")
        # Test wheel cursor zoom + reset
        before_zoom = client.eval_js("document.getElementById('btnZoomReset').textContent")
        after_zoom = client.eval_js("""(() => {
          const st = document.getElementById('svgStage');
          const r = st.getBoundingClientRect();
          st.dispatchEvent(new WheelEvent('wheel', { deltaY: -120, clientX: r.left + r.width/2, clientY: r.top + r.height/2, bubbles: true, cancelable: true }));
          return document.getElementById('btnZoomReset').textContent;
        })()""")
        reset_zoom = client.eval_js("(() => { document.getElementById('btnZoomReset').click(); return document.getElementById('btnZoomReset').textContent; })()")
        if before_zoom != "100%" or after_zoom == "100%" or reset_zoom != "100%":
            e1.append(f"2D 滾輪縮放異常: before={before_zoom}, after={after_zoom}, reset={reset_zoom}")
        client.screenshot(SHOT_DIR / "_e2e_tab1_2d.png")
        checks.append((f"1. Tab 1 — 2D 工程原理圖（{exp_comp} 元件 / {exp_wire} 線 / CAD 滾輪縮放重置）", e1))

        # 1b. Tab 0 — BOM Purchasing List (leftmost, HKD-only, privacy toggle, copy keywords, search/filter, received checklist)
        e0: list[str] = []
        tab_order = client.eval_js("Array.from(document.querySelectorAll('.view-tab')).map(b => b.dataset.tab)")
        active_tab_init = client.eval_js("document.querySelector('.view-tab.active')?.dataset.tab")
        if not tab_order or tab_order[0] != "bom" or active_tab_init != "2d":
            e0.append(f"初始分頁順序或預設 active 異常: order={tab_order}, active={active_tab_init}")
        client.eval_js("document.querySelector('.view-tab[data-tab=\"bom\"]').click()")
        time.sleep(0.45)
        bom_dbg = client.eval_js("window.__PEARL_BOM_DEBUG__")
        if not bom_dbg:
            e0.append("window.__PEARL_BOM_DEBUG__ 未初始化")
        else:
            bom_active = bool(client.eval_js("document.getElementById('stageBom').classList.contains('active') && document.querySelector('.workspace').classList.contains('tab-bom')"))
            if not bom_active:
                e0.append("點擊 BOM 分頁後 #stageBom.active 或 .workspace.tab-bom 未生效")
            row_cnt = client.eval_js("document.querySelectorAll('#bomTableBody tr').length")
            if row_cnt != bom_dbg.get("totalItems"):
                e0.append(f"BOM 預設展開列數異常: rendered={row_cnt} vs total={bom_dbg.get('totalItems')}")
            # Verify strictly HK$ pricing & zero NaN/undefined/yen
            bad_prices = client.eval_js("""(() => {
              const bad = [];
              document.querySelectorAll('#bomTableBody tr').forEach(tr => {
                const tds = tr.querySelectorAll('td.num');
                tds.forEach(td => {
                  const t = td.textContent.trim();
                  if (!t.startsWith('HK$') || /NaN|undefined|¥|￥/.test(t)) bad.push(t);
                });
              });
              return bad;
            })()""")
            if bad_prices:
                e0.append(f"BOM 發現非 HK$ 或異常金額欄位: {bad_prices[:10]}")
            stage_text = client.eval_js("document.getElementById('stageBom').innerText")
            if "¥" in stage_text or "￥" in stage_text:
                e0.append("BOM 畫面文字殘留人民幣符號 ¥ / ￥")
            # Public sanitization check: zero order IDs or toggle controls in DOM or DATA.bom
            has_toggle = bool(client.eval_js("document.getElementById('bomToggleOrders') !== null"))
            if has_toggle:
                e0.append("公開版不應出現 #bomToggleOrders 顯示訂單號按鈕")
            ord_badges = client.eval_js("document.querySelectorAll('.bom-order-badge').length")
            if ord_badges != 0:
                e0.append(f"公開版不應出現 .bom-order-badge，偵測到 {ord_badges} 個")
            order_leak = client.eval_js("""(() => {
              const re = /Order\\s+\\d{10,}|Ref:\\s*\\d{6,}|PO:\\s*\\d{8,}|\\b\\d{18,20}\\b/i;
              const txt = document.getElementById('stageBom')?.innerText || '';
              const raw = JSON.stringify((typeof DATA !== 'undefined' && DATA.bom) ? DATA.bom : {});
              return re.test(txt) || re.test(raw);
            })()""")
            if order_leak:
                e0.append("公開版 #stageBom 或 DATA.bom 仍偵測到淘寶或 e絡盟訂單編號")
            # Table horizontal overflow check at 1920x1080
            ov_info = client.eval_js("(() => { const w = document.getElementById('bomTableWrap'); return { sw: w.scrollWidth, cw: w.clientWidth }; })()")
            if ov_info and ov_info["sw"] > ov_info["cw"] + 4:
                e0.append(f"BOM 表格在 1920px 出現橫向溢位: scrollWidth={ov_info['sw']} > clientWidth={ov_info['cw']}")
            # Top screenshot (full expanded table + KPI cards)
            client.eval_js("document.getElementById('stageBom').scrollTop = 0;")
            time.sleep(0.25)
            client.screenshot(SHOT_DIR / "_e2e_tab0_bom_top.png")
            # Scrolled screenshot (bottom section + tfoot totals)
            client.eval_js("(() => { const s = document.getElementById('stageBom'); s.scrollTop = s.scrollHeight; })()")
            time.sleep(0.25)
            client.screenshot(SHOT_DIR / "_e2e_tab0_bom_scrolled.png")
            # Test search filter & reset
            client.eval_js("(() => { const i = document.getElementById('bomSearchInput'); i.value = 'ESP32'; i.dispatchEvent(new Event('input')); })()")
            time.sleep(0.15)
            esp_cnt = client.eval_js("document.querySelectorAll('#bomTableBody tr').length")
            if esp_cnt <= 0 or esp_cnt >= row_cnt:
                e0.append(f"BOM 搜尋 'ESP32' 篩選異常: {esp_cnt} / {row_cnt}")
            client.eval_js("document.getElementById('bomResetFilters').click()")
            time.sleep(0.15)
            rst_cnt = client.eval_js("document.querySelectorAll('#bomTableBody tr').length")
            if rst_cnt != row_cnt:
                e0.append(f"BOM 重置篩選後筆數未還原: {rst_cnt} vs {row_cnt}")
            # Test copy fallback keywords button (wait briefly for async clipboard promise)
            client.eval_js("document.querySelector('.bom-copy-btn').click();")
            time.sleep(0.25)
            copied_txt = client.eval_js("document.querySelector('.bom-copy-btn').textContent")
            if "已複製" not in str(copied_txt):
                e0.append(f"點擊複製搜尋詞按鈕後狀態異常: {copied_txt}")
            # Test received checkbox persistence
            before_recv = client.eval_js("document.getElementById('bomRecvSummary').textContent")
            client.eval_js("document.querySelector('.bom-recv-cb').click()")
            time.sleep(0.15)
            after_recv = client.eval_js("document.getElementById('bomRecvSummary').textContent")
            stored_raw = client.eval_js("localStorage.getItem('pearl_tank_bom_received_v1')")
            if before_recv == after_recv or not stored_raw:
                e0.append(f"BOM 到貨勾選進度未更新或未存入 localStorage: {before_recv} -> {after_recv}")
            client.eval_js("localStorage.removeItem('pearl_tank_bom_received_v1'); window.pearlBomEnsureReady();")
        # Return to 2d tab for remaining tests
        client.eval_js("document.querySelector('.view-tab[data-tab=\"2d\"]').click()")
        time.sleep(0.25)
        checks.append((f"1b. Tab 0 — 採購清單 (BOM)（全港幣、{bom_dbg.get('totalItems') if bom_dbg else 0} 項展開、私隱遮蔽、複製搜尋詞）", e0))

        # 2. Tab 2 — 3D Hybrid Mode, WAGO fanout, Pin Anchors & Fault Animations
        e2: list[str] = []
        client.eval_js("document.querySelector('.view-tab[data-tab=\"3d\"]').click()")
        time.sleep(1.8)
        dbg3d = client.eval_js("window.__PEARL_3D_DEBUG__")
        if not dbg3d:
            e2.append("window.__PEARL_3D_DEBUG__ 未初始化（可能 WebGL 啟動失敗）")
        else:
            if dbg3d.get("componentsBuilt") != exp_comp:
                e2.append(f"3D componentsBuilt={dbg3d.get('componentsBuilt')} (應為 {exp_comp})")
            if dbg3d.get("texturesLoaded") != exp_comp:
                e2.append(f"3D texturesLoaded={dbg3d.get('texturesLoaded')} (應為 {exp_comp})")
            if dbg3d.get("wiresBuilt") != exp_wire:
                e2.append(f"3D wiresBuilt={dbg3d.get('wiresBuilt')} (應為 {exp_wire})")
            if (dbg3d.get("pinAnchorsBuilt") or 0) < 90:
                e2.append(f"3D pinAnchorsBuilt={dbg3d.get('pinAnchorsBuilt')} (應 ≥90)")
            if dbg3d.get("hasFloatingTank") is not False or dbg3d.get("hasFloatingDripLoop") is not False:
                e2.append("預設 3D 畫面仍殘留浮空魚缸或假滴水彎")
            if dbg3d.get("emiZoneVisible") is not False:
                e2.append("預設 3D 畫面 EMI 黃色方塊必須隱藏（僅導覽步驟③顯示）")
            client.screenshot(SHOT_DIR / "_e2e_tab2_3d_clean.png")

            # Helper to assert #callout3d has zero overlap with any SVG badge rect
            def check_callout_overlap(tag: str) -> None:
                ov = client.eval_js("""(() => {
                  const c = document.getElementById('callout3d');
                  if (!c || c.style.display !== 'block') return -1;
                  const cr = c.getBoundingClientRect();
                  const badges = document.querySelectorAll('#overlayBadges rect, #overlay3d > rect');
                  let hits = 0;
                  badges.forEach(r => {
                    const br = r.getBoundingClientRect();
                    if (!(br.right < cr.left || cr.right < br.left || br.bottom < cr.top || cr.bottom < br.top)) hits++;
                  });
                  return hits;
                })()""")
                if ov and ov > 0:
                    e2.append(f"{tag} #callout3d 與 {ov} 個孔位標籤發生重疊")

            # DIN rail + WAGO 11-wire fanout screenshot + callout zero-overlap assertion
            client.eval_js("window.__PEARL_3D_DEBUG__.setCameraPreset('din'); window.__PEARL_3D_DEBUG__.selectComp('wago_gnd_logic');")
            time.sleep(0.6)
            callout_vis = client.eval_js("document.getElementById('callout3d').style.display")
            if callout_vis != "block":
                e2.append("選取 wago_gnd_logic 後 #callout3d 未顯示")
            else:
                check_callout_overlap("wago_gnd_logic")
            client.screenshot(SHOT_DIR / "_e2e_tab2_3d_wago.png")

            # Permanent 4-zone zoomed screenshots (without selection dimming)
            client.eval_js("document.getElementById('btnClearSel').click();")
            time.sleep(0.2)
            client.eval_js("window.__PEARL_3D_DEBUG__.setCameraPreset('lighting');")
            time.sleep(0.4)
            client.screenshot(SHOT_DIR / "_e2e_zone0_lighting.png")

            client.eval_js("window.__PEARL_3D_DEBUG__.setCameraPreset('din');")
            time.sleep(0.4)
            client.screenshot(SHOT_DIR / "_e2e_zone1_din.png")

            client.eval_js("window.__PEARL_3D_DEBUG__.setCameraPreset('esp');")
            time.sleep(0.4)
            client.screenshot(SHOT_DIR / "_e2e_zone2_esp32.png")

            client.eval_js("window.__PEARL_3D_DEBUG__.setCameraPreset('sensor'); window.__PEARL_3D_DEBUG__.selectComp('ph_4502c');")
            time.sleep(0.4)
            check_callout_overlap("ph_4502c")
            if not client.eval_js("window.__PEARL_3D_DEBUG__.isCompInExternalGroup('ph_4502c') && window.__PEARL_3D_DEBUG__.isCompInExternalGroup('tds_sen0244')"):
                e2.append("ph_4502c 與 tds_sen0244 未納入 Tab 2 externalGroup（外部元件群組）")
            client.eval_js("document.getElementById('btnToggleExternal').click();")
            time.sleep(0.15)
            ext_hidden = client.eval_js("window.__PEARL_3D_DEBUG__.externalGroupVisible")
            client.eval_js("document.getElementById('btnToggleExternal').click();")
            time.sleep(0.15)
            ext_shown = client.eval_js("window.__PEARL_3D_DEBUG__.externalGroupVisible")
            if ext_hidden is not False or ext_shown is not True:
                e2.append(f"#btnToggleExternal 切換異常: hidden={ext_hidden}, shown={ext_shown}")
            client.eval_js("document.getElementById('btnClearSel').click(); window.__PEARL_3D_DEBUG__.setCameraPreset('esp');")
            time.sleep(0.3)
            client.screenshot(SHOT_DIR / "_e2e_zone3_sensors.png")

            client.eval_js("window.__PEARL_3D_DEBUG__.setCameraPreset('pump');")
            time.sleep(0.4)
            client.screenshot(SHOT_DIR / "_e2e_zone4_pumps_ext.png")

            client.eval_js("window.__PEARL_3D_DEBUG__.setCameraPreset('sensor');")
            time.sleep(0.4)
            client.screenshot(SHOT_DIR / "_e2e_zone5_sensors.png")

            # Single-wire click highlight + halo + callout avoidance
            client.eval_js("window.__PEARL_3D_DEBUG__.setCameraPreset('overview');")
            time.sleep(0.3)
            client.eval_js("window.__PEARL_3D_DEBUG__.selectWire('W01');")
            time.sleep(0.45)
            has_halo = bool(client.eval_js("window.__PEARL_3D_DEBUG__.hasActiveWireHalo()"))
            wire_callout = client.eval_js("document.getElementById('callout3d').style.display")
            if not has_halo:
                e2.append("選取單線 W01 後未產生 activeWireHalo 光暈")
            if wire_callout != "block":
                e2.append("選取單線 W01 後 #callout3d 未顯示")
            client.screenshot(SHOT_DIR / "_e2e_tab2_3d_wire_focus.png")
            client.eval_js("document.getElementById('btnClearSel').click();")
            time.sleep(0.2)

            # Oblique angle + clickable Pin Anchor selection screenshot
            client.eval_js("window.__PEARL_3D_DEBUG__.setCameraPreset('angle'); window.__PEARL_3D_DEBUG__.selectPin('relay_2ch.NO1');")
            time.sleep(0.5)
            insp_tag = client.eval_js("document.getElementById('inspectorTag').textContent")
            if insp_tag != "relay_2ch.NO1":
                e2.append(f"選取 Pin Anchor 後右側面板標籤錯誤：{insp_tag}")
            client.screenshot(SHOT_DIR / "_e2e_tab2_3d_angle.png")

            # Fault preset 1: 5V -> 3.3V smoke
            client.eval_js("document.querySelector('.fault-btn[data-fault=\"overvolt\"]').click()")
            time.sleep(0.7)
            f1 = client.eval_js("window.__PEARL_3D_DEBUG__.activeFaultType")
            b1 = client.eval_js("document.getElementById('faultBanner3d').style.display")
            if f1 != "smoke" or b1 != "block":
                e2.append(f"5V 灌 3.3V 故障模擬異常: type={f1}, banner={b1}")
            client.screenshot(SHOT_DIR / "_e2e_tab2_3d_fault_smoke.png")

            # Fault preset 2: Series pilot lamp blackout
            client.eval_js("document.querySelector('.fault-btn[data-fault=\"series\"]').click()")
            time.sleep(0.4)
            f2 = client.eval_js("window.__PEARL_3D_DEBUG__.activeFaultType")
            if f2 != "blackout":
                e2.append(f"指示燈串聯故障模擬異常: type={f2}")

            # Fault preset 3: Top-up pump NC overflow
            client.eval_js("document.querySelector('.fault-btn[data-fault=\"overflow\"]').click()")
            time.sleep(0.7)
            f3 = client.eval_js("window.__PEARL_3D_DEBUG__.activeFaultType")
            if f3 != "overflow":
                e2.append(f"補水泵接 NC 故障模擬異常: type={f3}")
            client.screenshot(SHOT_DIR / "_e2e_tab2_3d_fault_overflow.png")

            # Reset
            client.eval_js("document.getElementById('btnResetFault').click()")
            time.sleep(0.3)
            fr = client.eval_js("window.__PEARL_3D_DEBUG__.activeFaultType")
            br = client.eval_js("document.getElementById('faultBanner3d').style.display")
            if fr != "none" or br != "none":
                e2.append(f"恢復正常按鈕異常: type={fr}, banner={br}")

            # Test draggable & dismissible #callout3d on relay_2ch
            client.eval_js("window.__PEARL_3D_DEBUG__.setCameraPreset('pump'); window.__PEARL_3D_DEBUG__.selectComp('relay_2ch');")
            time.sleep(0.45)
            client.screenshot(SHOT_DIR / "_e2e_tab2_3d_relay_callout.png")
            closed_disp = client.eval_js("(() => { const b = document.querySelector('#callout3d .c3d-close'); if (!b) return 'MISSING'; b.click(); return document.getElementById('callout3d').style.display; })()")
            if closed_disp != "none":
                e2.append(f"#callout3d 關閉按鈕異常: {closed_disp}")
            client.eval_js("document.getElementById('btnClearSel').click();")
            time.sleep(0.2)

            # Confirm old embedded tour modal/overlays are removed from Tab 2
            if dbg3d.get("tourModalOpen") is not False or dbg3d.get("standoffHighlightVisible") is not False:
                e2.append("Tab 2 仍殘留舊版浮動導覽 Modal 或尼龍隔離柱高亮狀態")

        checks.append(("2. Tab 2 — Three.js 3D 乾淨四區、WAGO 分孔、單線高亮與 3 種故障動畫", e2))

        # 3. Tab 3 — Safety Guide
        e3: list[str] = []
        client.eval_js("document.querySelector('.view-tab[data-tab=\"safety\"]').click()")
        time.sleep(0.3)
        sh = client.eval_js("document.getElementById('stageSafety').getBoundingClientRect().height")
        if not sh or sh < 300:
            e3.append(f"Tab 3 安全指南高度異常：{sh}")
        client.screenshot(SHOT_DIR / "_e2e_tab3_safety.png")
        client.eval_js("document.getElementById('stageSafety').scrollTop = 580;")
        time.sleep(0.25)
        client.screenshot(SHOT_DIR / "_e2e_tab3_safety_site.png")
        client.eval_js("document.getElementById('stageSafety').scrollTop = 1650;")
        time.sleep(0.25)
        client.screenshot(SHOT_DIR / "_e2e_tab3_safety_cards.png")
        client.eval_js("document.getElementById('stageSafety').scrollTop = 0;")
        checks.append(("3. Tab 3 — 電阻、保護與安全指南渲染檢查", e3))

        # 4. Tab 4 — Embedded Wokwi Simulator Visual Canvas & Terminal
        e4: list[str] = []
        client.eval_js("document.querySelector('.view-tab[data-tab=\"wokwi\"]').click()")
        time.sleep(0.5)
        dbgw = client.eval_js("window.__PEARL_WOKWI_DEBUG__")
        if not dbgw:
            e4.append("window.__PEARL_WOKWI_DEBUG__ 未初始化")
        else:
            if (dbgw.get("partsRendered") or 0) < 24:
                e4.append(f"Wokwi 元件數不足：{dbgw.get('partsRendered')}")
            if (dbgw.get("wiresRendered") or 0) < 40:
                e4.append(f"Wokwi 電線數不足：{dbgw.get('wiresRendered')}")
            client.screenshot(SHOT_DIR / "_e2e_tab4_wokwi.png")
            # Click 24V Fuse toggle & confirm live state + terminal update
            client.eval_js("document.getElementById('wkFuse24').click()")
            time.sleep(0.2)
            fuse_after = client.eval_js("window.__PEARL_WOKWI_DEBUG__.state.fuse24")
            has_live = bool(client.eval_js("document.getElementById('wkTerm').textContent.includes('[LIVE]')"))
            if fuse_after is not False or not has_live:
                e4.append(f"Wokwi 互動開關異常: fuse24={fuse_after}, has_live={has_live}")
        checks.append(("4. Tab 4 — 內嵌 Wokwi Simulator 深色畫布、互動開關與即時終端機", e4))

        # 5. Tab 5 — Standalone 3D Step-by-Step Assembly Guide (measure instant startup!)
        e5g: list[str] = []
        t5_start = time.time()
        client.eval_js("document.querySelector('.view-tab[data-tab=\"guide\"]').click()")
        t5_ready = client.eval_js("window.__PEARL_GUIDE_DEBUG__ && window.__PEARL_GUIDE_DEBUG__.ready3d")
        t5_ms = (time.time() - t5_start) * 1000.0
        if not t5_ready:
            e5g.append("點擊 Tab 5 後 3D 預覽未即時完成初始化（ready3d !== true）")
        time.sleep(0.45)
        gh = client.eval_js("document.getElementById('stageGuide').getBoundingClientRect().height")
        if not gh or gh < 300:
            e5g.append(f"Tab 5 3D 互動施工導覽高度異常：{gh}")
        has_go = bool(client.eval_js("typeof window.pearlGuideGoStep === 'function'"))
        if not has_go:
            e5g.append("缺少 window.pearlGuideGoStep(idx) 跳轉介面")
        else:
            # Check locked non-scrolling outer container
            ov_style = client.eval_js("getComputedStyle(document.getElementById('stageGuide')).overflow")
            if ov_style != "hidden":
                e5g.append(f"Tab 5 外層 overflow 應為 hidden（實際：{ov_style}）")

            # Verify Step 1 (empty box, 0 comps), 10 steps & CAD mouse controls
            client.eval_js("window.pearlGuideGoStep(0); if (window.__PEARL_GUIDE_DEBUG__.ensureComps) window.__PEARL_GUIDE_DEBUG__.ensureComps();")
            time.sleep(0.35)
            d1 = client.eval_js("window.__PEARL_GUIDE_DEBUG__")
            if not d1 or not d1.get("ready3d") or d1.get("visibleComps") != 0:
                e5g.append(f"Step 1 空箱狀態異常: {d1}")
            if not d1 or d1.get("totalSteps") != 13:
                e5g.append(f"Tab 5 步驟數應為 13（實際: {d1}）")
            if not d1 or (d1.get("mouseControls") or {}).get("rotate") != "right" or (d1.get("mouseControls") or {}).get("pan") != "middle":
                e5g.append(f"Tab 5 CAD 滑鼠操作綁定異常: {d1}")
            if not d1 or (d1.get("texturesLoaded") or 0) < 38:
                e5g.append(f"Tab 5 共用真實貼圖載入不足（應 38）: {d1}")
            client.screenshot(SHOT_DIR / "_e2e_tab5_3d_step1.png")

            # Verify Step 2c (index 3: CMK420 20-port real assembly close-up)
            client.eval_js("window.pearlGuideGoStep(3);")
            time.sleep(0.45)
            client.screenshot(SHOT_DIR / "_e2e_tab5_3d_step2c_cmk420.png")

            # Verify Step 3 (index 4: 19 Box B internal parts + nylon standoffs)
            client.eval_js("window.pearlGuideGoStep(4);")
            time.sleep(0.45)
            d3 = client.eval_js("window.__PEARL_GUIDE_DEBUG__")
            if not d3 or not d3.get("standoffsVisible") or d3.get("visibleComps") != 19:
                e5g.append(f"Step 3 隔離柱與 19 件箱內零件狀態異常: {d3}")
            client.screenshot(SHOT_DIR / "_e2e_tab5_3d_step3.png")

            # Verify Step 4c (index 7: 12V->5V power test, 11 new wires, cumulative 26)
            client.eval_js("window.pearlGuideGoStep(7);")
            time.sleep(0.45)
            d6 = client.eval_js("window.__PEARL_GUIDE_DEBUG__")
            if not d6 or d6.get("visibleWires") != 26 or d6.get("newWiresCount") != 11:
                e5g.append(f"Step 4c 12V→5V 電源試電線數異常: {d6}")
            client.screenshot(SHOT_DIR / "_e2e_tab5_3d_step6_power.png")

            # Verify Step 4f (index 10: all 38 comps & all 73/73 wires)
            client.eval_js("window.pearlGuideGoStep(10);")
            time.sleep(0.45)
            d9 = client.eval_js("window.__PEARL_GUIDE_DEBUG__")
            if not d9 or d9.get("visibleComps") != 38 or d9.get("visibleWires") != 73:
                e5g.append(f"Step 4f 全機完成狀態異常（應 38 件 / 73 線）: {d9}")
            if not d9 or not d9.get("miniBoxVisible"):
                e5g.append(f"Step 4f 未顯示 B42 防濺小盒: {d9}")
            client.screenshot(SHOT_DIR / "_e2e_tab5_3d_step9_all.png")

            # Verify Step 4g (index 11: Dedicated 4-Probe + B42 Waterproof Box Mounting & Order Scene)
            client.eval_js("window.pearlGuideGoStep(11);")
            time.sleep(0.55)
            d4g = client.eval_js("window.__PEARL_GUIDE_DEBUG__")
            if not d4g or not d4g.get("sensorsSceneVisible"):
                e5g.append(f"Step 4g 上方 4 探頭＋B42 實體安裝專圖未顯示: {d4g}")
            client.screenshot(SHOT_DIR / "_e2e_tab5_3d_step4g_sensors.png")

            # Verify Step 5 (index 12: Photorealistic School Real-Site 3D Pearl Tank + Pumps + Ultrasonic Loop)
            client.eval_js("window.pearlGuideGoStep(12);")
            time.sleep(0.55)
            d10 = client.eval_js("window.__PEARL_GUIDE_DEBUG__")
            if not d10 or not d10.get("siteSceneVisible"):
                e5g.append(f"Step 5 學校實景 3D 珍珠缸未顯示: {d10}")
            sd = (d10 or {}).get("siteDetails") or {}
            for k in ("hasCircPump", "hasTopupPump", "hasUltrasonicSonar", "hasB42MiniBox", "hasDripLoops"):
                if not sd.get(k):
                    e5g.append(f"Step 5 實景珍珠缸缺少關鍵元件標記 {k}: {sd}")
            client.screenshot(SHOT_DIR / "_e2e_tab5_3d_step10_site.png")
            # Close-up of lower cabinet: Sump, Red Valve, A02YYUW Sonar, 24V Circ Pump, 12V Top-Up Pump & Box B
            client.eval_js("window.__PEARL_GUIDE_DEBUG__.focusSiteCam(0.06, 1.48, 38, 0.5, -10.2, 1.0);")
            time.sleep(0.45)
            client.screenshot(SHOT_DIR / "_e2e_tab5_3d_step10_sump.png")
            # Close-up of Box B front face, LA38 E-stop, bottom cable glands & U-drip loops
            client.eval_js("window.__PEARL_GUIDE_DEBUG__.focusSiteCam(0.05, 1.50, 26, 13.8, -11.4, 2.8);")
            time.sleep(0.45)
            client.screenshot(SHOT_DIR / "_e2e_tab5_3d_step10_boxb.png")

            # Verify checklist toggle updates progress pill
            before_prog = client.eval_js("document.getElementById('guideProgPill').textContent")
            client.eval_js("document.querySelector('#guideChecklist input[type=\"checkbox\"]').click();")
            time.sleep(0.2)
            after_prog = client.eval_js("document.getElementById('guideProgPill').textContent")
            if before_prog == after_prog:
                e5g.append(f"勾選檢查項後進度條未更新: {before_prog} -> {after_prog}")
            # Restore clean state
            client.eval_js("localStorage.removeItem('pearl_tank_guide_progress_v2'); window.pearlGuideGoStep(0);")

        checks.append((f"5. Tab 5 — 共用 Tab 2 引擎、CAD 操作與 13 步導覽（即時啟動 {t5_ms:.0f}ms、19→38 件、73/73 線）", e5g))

        # 6. Zero Console / JS Exception / Network Error / Texture Warning Gate
        e5: list[str] = []
        e5.extend(f"ConsoleError: {x}" for x in client.console_errors)
        e5.extend(f"JSException: {x}" for x in client.exceptions)
        e5.extend(f"NetworkError: {x}" for x in client.failed_loads)
        tex_warns = [w for w in client.console_warnings if "Texture marked for update" in w]
        if tex_warns:
            e5.append(f"偵測到 {len(tex_warns)} 筆 Three.js 'Texture marked for update' 警告（應為 0）")
        checks.append(("6. 真實 Chrome Console / JS / 離線資源 0 錯誤 + 0 貼圖警告檢查", e5))

    finally:
        if client:
            client.close()
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print(f"=== Pearl Tank 隔離式真實 Chrome E2E 驗證（port={port}, exe={Path(browser_exe).name}）===")
    total_err = 0
    for name, errs in checks:
        if not errs:
            print(f"  [PASS] {name}")
        else:
            total_err += len(errs)
            print(f"  [FAIL] {name}（{len(errs)} 項）")
            for err in errs:
                print(f"    - {err}")

    if total_err == 0:
        print(f"\n[ALL PASS] 真實 Chrome E2E 檢查 {len(checks)}/{len(checks)} 全數通過！")
        print(f"[SCREENSHOTS] 已輸出至 {SHOT_DIR.relative_to(ROOT).as_posix()}/_e2e_*.png")
        return 0
    print(f"\n[FAIL] 真實 Chrome E2E 共發現 {total_err} 項問題。", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
