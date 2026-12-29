#!/usr/bin/env python3
"""
Backup, auto-crop white studio margins, remove edge-connected white backdrop
(preserving interior white/silver parts), synthesize studio PBR textures for the
5 external parts that hit image-gen 429 quota, resize/compress to RGBA WebP,
and pack all 18 textures as offline Base64 Data URIs into docs/vendor/part_textures.js.
"""

from __future__ import annotations

import base64
import json
import shutil
import sys
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
BACKUP_DIR = ROOT / "backups" / "raw_part_textures"
MANIFEST_PATH = BACKUP_DIR / "manifest.json"
OUT_PARTS_DIR = ROOT / "docs" / "assets" / "parts"
OUT_JS_PATH = ROOT / "docs" / "vendor" / "part_textures.js"
CONTACT_SHEET = BACKUP_DIR / "_contact_sheet.jpg"

HERO_KEYS = {"esp32_s3", "relay_2ch", "ddr_15g_5", "ph_4502c", "ds18b20", "orp_sensor", "a02yyuw"}


def autocrop_white(img: Image.Image, threshold: int = 242, margin: int = 4) -> Image.Image:
    rgb = img.convert("RGB")
    gray = ImageOps.grayscale(rgb)
    mask = gray.point(lambda p: 255 if p < threshold else 0)
    bbox = mask.getbbox()
    if not bbox:
        return rgb
    x0 = max(0, bbox[0] - margin)
    y0 = max(0, bbox[1] - margin)
    x1 = min(rgb.width, bbox[2] + margin)
    y1 = min(rgb.height, bbox[3] + margin)
    return rgb.crop((x0, y0, x1, y1))


def knockout_edge_white(img: Image.Image, threshold: int = 236) -> Image.Image:
    """BFS flood-fill from outer border to turn white studio background transparent."""
    rgba = img.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()
    visited = bytearray(w * h)
    q: deque[tuple[int, int]] = deque()

    def is_bg(r: int, g: int, b: int) -> bool:
        return r >= threshold and g >= threshold and b >= threshold and abs(r - g) < 18 and abs(g - b) < 18

    for x in range(w):
        for y in (0, h - 1):
            idx = y * w + x
            if not visited[idx]:
                r, g, b, _ = px[x, y]
                if is_bg(r, g, b):
                    visited[idx] = 1
                    q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            idx = y * w + x
            if not visited[idx]:
                r, g, b, _ = px[x, y]
                if is_bg(r, g, b):
                    visited[idx] = 1
                    q.append((x, y))

    while q:
        x, y = q.popleft()
        r, g, b, _ = px[x, y]
        px[x, y] = (r, g, b, 0)
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                idx = ny * w + nx
                if not visited[idx]:
                    visited[idx] = 1
                    nr, ng, nb, _ = px[nx, ny]
                    if is_bg(nr, ng, nb):
                        q.append((nx, ny))
    return rgba


def _cyl_grad(draw: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, base: tuple[int, int, int], hi: tuple[int, int, int], lo: tuple[int, int, int]) -> None:
    h = max(1, y1 - y0)
    for y in range(y0, y1):
        t = (y - y0) / h
        if t < 0.35:
            u = t / 0.35
            c = tuple(int(base[i] * (1 - u) + hi[i] * u) for i in range(3))
        else:
            u = (t - 0.35) / 0.65
            c = tuple(int(hi[i] * (1 - u) + lo[i] * u) for i in range(3))
        draw.line([(x0, y), (x1, y)], fill=(*c, 255))


def _load_small_font(size: int = 9) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        r"C:\Windows\Fonts\msjhbd.ttc",
        r"C:\Windows\Fonts\consolab.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
    ):
        p = Path(candidate)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                pass
    return ImageFont.load_default()


def synthesize_studio_textures() -> dict[str, Image.Image]:
    """Synthesize clean studio RGBA textures for external/DIN/missing parts + single-row 10-pin ADS1115."""
    out: dict[str, Image.Image] = {}
    f_xs = _load_small_font(9)
    f_sm = _load_small_font(11)
    f_md = _load_small_font(14)
    f_lg = _load_small_font(18)

    # 1. 4 labeled external PSU textures (brand-free model labels)
    psu_specs = [
        ("psu_gst36b24", (124, 58, 237, 255), "GST36B24-P1J", "24V 1.50A / 36W · BS1363→C7", "燈光專用 (35cm 10W×2=20W)"),
        ("psu_gst25b12", (217, 119, 6, 255),  "GST25B12-P1J", "12V 2.08A / 25W · BS1363→C7", "主邏輯 / ORP 專用 (Class II)"),
        ("psu_pump_12v", (15, 118, 110, 255), "補水泵專用火牛 (12V)",    "12V DC 1.0A · 獨立隔離",     "經 LA38 急停 → 繼電器 NO1"),
        ("psu_pump_24v", (4, 120, 87, 255),   "循環泵專用火牛 (24V)",    "24V DC 1.5A · 獨立隔離",     "直入繼電器 NC2 (斷電續轉)"),
    ]
    for pkey, accent_c, line1, line2, line3 in psu_specs:
        im = Image.new("RGBA", (360, 180), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([6, 8, 354, 172], radius=16, fill=(28, 33, 41, 255), outline=(65, 74, 88, 255), width=3)
        d.rounded_rectangle([14, 16, 346, 164], radius=12, fill=(34, 41, 51, 255))
        for rx in range(28, 332, 16):
            d.line([(rx, 24), (rx, 156)], fill=(48, 56, 68, 255), width=2)
            d.line([(rx + 3, 24), (rx + 3, 156)], fill=(20, 24, 30, 255), width=2)
        # Top colored band
        d.rounded_rectangle([18, 18, 342, 34], radius=5, fill=accent_c)
        # Crisp nameplate label
        d.rounded_rectangle([32, 46, 294, 148], radius=8, fill=(15, 23, 42, 245), outline=accent_c, width=2)
        d.text((163, 72), line1, fill=(255, 255, 255, 255), font=f_lg if len(line1) < 20 else f_md, anchor="mm")
        d.text((163, 102), line2, fill=(254, 240, 138, 255), font=f_sm, anchor="mm")
        d.text((163, 128), line3, fill=(186, 230, 253, 255), font=f_xs, anchor="mm")
        d.ellipse([308, 126, 328, 146], fill=(34, 197, 94, 255), outline=(187, 247, 208, 255), width=2)
        d.ellipse([313, 130, 321, 138], fill=(220, 252, 231, 255))
        out[pkey] = im

    # fuse_rt18, ads1115, din_ind_24v, din_ind_12v, lxw20_sw now use real product photographs from manifest.json!

    # 2. pump_dc (Submersible brushless DC pump with top nozzle & intake grille)
    im = Image.new("RGBA", (360, 250), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([115, 16, 175, 92], fill=(15, 118, 110, 255), outline=(17, 94, 89, 255), width=3)
    d.rectangle([120, 18, 136, 90], fill=(45, 212, 191, 200))
    d.rounded_rectangle([108, 12, 182, 28], radius=5, fill=(13, 148, 136, 255))
    _cyl_grad(d, 58, 76, 322, 218, (17, 94, 89), (20, 184, 166), (11, 45, 48))
    d.rounded_rectangle([54, 72, 326, 222], radius=24, outline=(15, 23, 42, 255), width=3)
    d.rounded_rectangle([24, 92, 92, 202], radius=14, fill=(24, 31, 41, 255), outline=(71, 85, 105, 255), width=2)
    for gy in range(106, 194, 14):
        d.rounded_rectangle([32, gy, 84, gy + 7], radius=3, fill=(9, 13, 20, 255))
    d.rounded_rectangle([72, 216, 306, 238], radius=6, fill=(15, 23, 42, 255))
    out["pump_dc"] = im

    # 3. diode_1n5408 (Horizontal axial power diode w/ crisp silver cathode band on LEFT)
    im = Image.new("RGBA", (360, 110), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    _cyl_grad(d, 6, 48, 354, 62, (148, 163, 184), (241, 245, 249), (71, 85, 105))
    _cyl_grad(d, 90, 20, 270, 90, (24, 24, 27), (82, 82, 91), (9, 9, 11))
    d.rounded_rectangle([88, 18, 272, 92], radius=10, outline=(15, 23, 42, 255), width=2)
    _cyl_grad(d, 108, 20, 142, 90, (203, 213, 225), (255, 255, 255), (148, 163, 184))
    out["diode_1n5408"] = im

    # 4 & 5. ds18b20, orp_sensor, soft_start_24v now use real studio/product photographs from manifest.json!

    # 11. led_bar_24v (35cm brushed silver aluminum double-row magnetic waterproof LED bar, 10W)
    im = Image.new("RGBA", (420, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Brushed aluminum U-channel housing with magnetic mounting tabs
    for mx in (64, 316):
        d.rounded_rectangle([mx - 16, 4, mx + 16, 92], radius=4, fill=(71, 85, 105, 255), outline=(30, 41, 59, 255), width=1)
    _cyl_grad(d, 10, 12, 386, 84, (148, 163, 184), (248, 250, 252), (100, 116, 139))
    d.rounded_rectangle([8, 10, 388, 86], radius=8, outline=(71, 85, 105, 255), width=2)
    # Dark waterproof rubber end caps
    d.rounded_rectangle([6, 10, 26, 86], radius=6, fill=(24, 24, 27, 255))
    d.rounded_rectangle([370, 10, 390, 86], radius=6, fill=(24, 24, 27, 255))
    # Crystal-clear silicone epoxy potting cavity with DOUBLE ROW of warm-white SMD 2835 chips
    d.rounded_rectangle([30, 20, 366, 76], radius=6, fill=(254, 249, 195, 255), outline=(234, 179, 8, 255), width=2)
    d.line([(32, 23), (364, 23)], fill=(255, 255, 255, 220), width=2)  # glossy epoxy specular highlight
    for lx in range(38, 358, 16):
        for ly in (28, 52):
            d.rounded_rectangle([lx, ly, lx + 11, ly + 15], radius=2, fill=(255, 251, 235, 255), outline=(245, 158, 11, 255), width=1)
            d.rectangle([lx + 2, ly + 3, lx + 9, ly + 12], fill=(253, 224, 71, 255))
    # Right-end waterproof cable stubs (+24V red u=0.95, v=0.32; - black u=0.95, v=0.68)
    d.line([(388, 31), (414, 31)], fill=(220, 38, 38, 255), width=6)
    d.line([(388, 65), (414, 65)], fill=(15, 23, 42, 255), width=6)
    d.text((399, 16), "+24V", fill=(220, 38, 38, 255), font=f_xs, anchor="mm")
    d.text((399, 81), "−", fill=(15, 23, 42, 255), font=f_sm, anchor="mm")
    d.rounded_rectangle([142, 40, 254, 56], radius=4, fill=(15, 23, 42, 185))
    d.text((198, 48), "35cm 雙排強磁 10W", fill=(254, 240, 138, 255), font=f_xs, anchor="mm")
    out["led_bar_24v"] = im

    # 12. din_gnd_busbar (Photorealistic high-res CMK420 20-port assembly: 1040x410 RGBA,
    #     molded PA66 grey body, 3D sky-blue curved flip levers, recessed 1-10 marker strip,
    #     3D bright RED 10-pos comb jumper bridge bar, screw DIN end clamps — ZERO brand!)
    w_cmk, h_cmk = 1040, 410
    im = Image.new("RGBA", (w_cmk, h_cmk), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f_cmk_num = _load_small_font(21)

    def _fill_vgrad(box, stops):
        x0, y0, x1, y1 = [int(round(v)) for v in box]
        hh = max(1, y1 - y0)
        for yy in range(y0, y1):
            t = (yy - y0) / hh
            for si in range(len(stops) - 1):
                t0, c0 = stops[si]
                t1, c1 = stops[si + 1]
                if t0 <= t <= t1:
                    u = (t - t0) / max(1e-6, t1 - t0)
                    col = tuple(int(c0[k] * (1 - u) + c1[k] * u) for k in range(3)) + (255,)
                    d.line([(x0, yy), (x1, yy)], fill=col)
                    break

    def _fill_hgrad(box, stops):
        x0, y0, x1, y1 = [int(round(v)) for v in box]
        ww = max(1, x1 - x0)
        for xx in range(x0, x1):
            t = (xx - x0) / ww
            for si in range(len(stops) - 1):
                t0, c0 = stops[si]
                t1, c1 = stops[si + 1]
                if t0 <= t <= t1:
                    u = (t - t0) / max(1e-6, t1 - t0)
                    col = tuple(int(c0[k] * (1 - u) + c1[k] * u) for k in range(3)) + (255,)
                    d.line([(xx, y0), (xx, y1)], fill=col)
                    break

    # Left & right molded grey DIN-rail screw end stoppers (固定件) — keep exact UV proportions
    for ex0, ex1 in ((7, 56), (984, 1033)):
        d.rounded_rectangle([ex0, 26, ex1, 384], radius=7, fill=(138, 146, 158, 255), outline=(66, 74, 86, 255), width=3)
        _fill_vgrad([ex0 + 5, 32, ex1 - 5, 378], [
            (0.0, (198, 204, 212)), (0.12, (176, 184, 194)), (0.50, (158, 166, 176)), (0.88, (138, 146, 158)), (1.0, (112, 120, 132)),
        ])
        d.rounded_rectangle([ex0 + 7, 132, ex1 - 7, 278], radius=5, fill=(122, 130, 142, 255), outline=(88, 96, 108, 255), width=2)
        d.line([(ex0 + 4, 30), (ex0 + 4, 380)], fill=(214, 220, 228, 180), width=2)
        for sy in (78, 332):
            cx_s = (ex0 + ex1) // 2
            # Recessed screw well
            d.ellipse([cx_s - 15, sy - 15, cx_s + 15, sy + 15], fill=(82, 90, 102, 255), outline=(54, 62, 74, 255), width=2)
            # Brushed metallic Phillips screw head
            d.ellipse([cx_s - 11, sy - 11, cx_s + 11, sy + 11], fill=(210, 216, 224, 255), outline=(100, 110, 124, 255), width=2)
            d.arc([cx_s - 9, sy - 9, cx_s + 9, sy + 9], start=200, end=340, fill=(248, 250, 252, 240), width=2)
            d.line([(cx_s - 6, sy), (cx_s + 6, sy)], fill=(48, 56, 68, 255), width=3)
            d.line([(cx_s, sy - 6), (cx_s, sy + 6)], fill=(48, 56, 68, 255), width=3)
            d.ellipse([cx_s - 2, sy - 2, cx_s + 2, sy + 2], fill=(28, 34, 44, 255))

    # 10 grey modular CMK420 terminal blocks packed edge-to-edge (exact UV match to CMK420_COL_U!)
    x_start = w_cmk * (32.0 / 560.0)
    x_end = w_cmk * (528.0 / 560.0)
    bw = (x_end - x_start) / 10.0
    for i in range(10):
        x0 = int(round(x_start + i * bw))
        x1 = int(round(x_start + (i + 1) * bw)) - 2
        cx = (x0 + x1) // 2

        # Molded PA66 light/mid-grey block body with bevel highlights & subtle AO shadow
        d.rounded_rectangle([x0, 6, x1, 404], radius=6, fill=(166, 173, 182, 255), outline=(86, 94, 106, 255), width=2)
        _fill_hgrad([x0 + 2, 8, x1 - 2, 402], [
            (0.0, (206, 212, 220)), (0.14, (186, 192, 200)), (0.50, (172, 178, 188)), (0.86, (152, 159, 170)), (1.0, (124, 132, 144)),
        ])
        # Subtle vertical partition seam shadow & specular lip
        d.line([(x0 + 2, 10), (x0 + 2, 400)], fill=(224, 230, 236, 170), width=2)
        d.line([(x1 - 1, 10), (x1 - 1, 400)], fill=(78, 86, 98, 190), width=2)

        # Top & Bottom deep recessed circular wire-entry sockets (v = 0.085 -> y=35, v = 0.915 -> y=375)
        for wy, is_top in ((35, True), (375, False)):
            d.ellipse([cx - 21, wy - 21, cx + 21, wy + 21], fill=(116, 124, 136, 255), outline=(72, 80, 92, 255), width=2)
            d.ellipse([cx - 17, wy - 17, cx + 17, wy + 17], fill=(26, 32, 40, 255), outline=(52, 60, 72, 255), width=2)
            # Inner funnel shadow ring + metallic steel/copper spring-cage clip glint
            d.arc([cx - 15, wy - 15, cx + 15, wy + 15], start=(20 if is_top else 200), end=(160 if is_top else 340), fill=(96, 106, 120, 170), width=2)
            d.rounded_rectangle([cx - 9, wy - 6, cx + 9, wy + 6], radius=2, fill=(148, 163, 184, 220))
            d.line([(cx - 7, wy - 2), (cx + 7, wy - 2)], fill=(241, 245, 249, 235), width=2)
            d.line([(cx - 6, wy + 3), (cx + 6, wy + 3)], fill=(180, 124, 72, 160), width=2)

        # Top recessed well & sculpted 3D sky-blue curved flip lever
        d.rounded_rectangle([cx - 26, 62, cx + 26, 152], radius=7, fill=(64, 72, 84, 255), outline=(112, 120, 132, 255), width=2)
        d.rounded_rectangle([cx - 22, 66, cx + 22, 146], radius=6, fill=(42, 145, 212, 255), outline=(18, 76, 122, 255), width=2)
        _fill_vgrad([cx - 20, 68, cx + 20, 144], [
            (0.0, (124, 208, 250)), (0.24, (74, 176, 236)), (0.62, (38, 138, 206)), (0.86, (22, 94, 148)), (1.0, (14, 62, 104)),
        ])
        d.rounded_rectangle([cx - 17, 72, cx + 17, 86], radius=3, fill=(148, 218, 252, 180))
        d.line([(cx - 15, 114), (cx + 15, 114)], fill=(16, 68, 110, 215), width=3)
        d.line([(cx - 15, 117), (cx + 15, 117)], fill=(116, 198, 246, 135), width=2)
        d.line([(cx - 15, 128), (cx + 15, 128)], fill=(16, 68, 110, 215), width=3)
        d.line([(cx - 15, 131), (cx + 15, 131)], fill=(116, 198, 246, 135), width=2)

        # Bottom recessed well & sculpted 3D sky-blue curved flip lever
        d.rounded_rectangle([cx - 26, 258, cx + 26, 348], radius=7, fill=(64, 72, 84, 255), outline=(112, 120, 132, 255), width=2)
        d.rounded_rectangle([cx - 22, 264, cx + 22, 344], radius=6, fill=(42, 145, 212, 255), outline=(18, 76, 122, 255), width=2)
        _fill_vgrad([cx - 20, 266, cx + 20, 342], [
            (0.0, (14, 62, 104)), (0.14, (22, 94, 148)), (0.38, (38, 138, 206)), (0.76, (74, 176, 236)), (1.0, (124, 208, 250)),
        ])
        d.rounded_rectangle([cx - 17, 324, cx + 17, 338], radius=3, fill=(148, 218, 252, 180))
        d.line([(cx - 15, 279), (cx + 15, 279)], fill=(116, 198, 246, 135), width=2)
        d.line([(cx - 15, 282), (cx + 15, 282)], fill=(16, 68, 110, 215), width=3)
        d.line([(cx - 15, 293), (cx + 15, 293)], fill=(116, 198, 246, 135), width=2)
        d.line([(cx - 15, 296), (cx + 15, 296)], fill=(16, 68, 110, 215), width=3)

        # Sunken white snap-in marker strip (1..10) with inner top shadow
        d.rectangle([x0 + 5, 158, x1 - 5, 190], fill=(246, 248, 252, 255), outline=(128, 138, 152, 255), width=2)
        d.line([(x0 + 7, 160), (x1 - 7, 160)], fill=(203, 213, 225, 220), width=2)
        d.text((cx, 174), str(i + 1), fill=(15, 23, 42, 255), font=f_cmk_num, anchor="mm")

    # Center 3D-shaded bright RED 10-position comb jumper bridge bar (連接條)
    jx0, jy0, jx1, jy1 = int(x_start + 8), 197, int(x_end - 8), 238
    # Drop shadow cast onto grey blocks underneath bridge
    d.rounded_rectangle([jx0 + 2, jy0 + 5, jx1 + 2, jy1 + 8], radius=6, fill=(58, 66, 78, 150))
    # Main molded red comb body with 3D vertical bevel shading
    d.rounded_rectangle([jx0, jy0, jx1, jy1], radius=6, fill=(214, 42, 42, 255), outline=(124, 20, 20, 255), width=3)
    _fill_vgrad([jx0 + 3, jy0 + 3, jx1 - 3, jy1 - 3], [
        (0.0, (252, 118, 118)), (0.18, (238, 68, 68)), (0.56, (212, 38, 38)), (0.86, (172, 24, 24)), (1.0, (128, 18, 18)),
    ])
    d.line([(jx0 + 8, jy0 + 6), (jx1 - 8, jy0 + 6)], fill=(254, 178, 178, 220), width=3)
    for i in range(10):
        cx = int(round(x_start + (i + 0.5) * bw))
        # Red jumper tooth dipping into recessed bridge slot
        d.rounded_rectangle([cx - 10, jy1 - 4, cx + 10, jy1 + 16], radius=3, fill=(182, 26, 26, 255), outline=(112, 18, 18, 255), width=2)
        d.line([(cx - 6, jy1 + 12), (cx + 6, jy1 + 12)], fill=(212, 176, 128, 190), width=2)  # subtle brass/tin contact glint
        # Molded slot detent on bar face
        d.rounded_rectangle([cx - 6, jy0 + 13, cx + 6, jy0 + 27], radius=2, fill=(138, 20, 20, 255))
        d.line([(cx - 4, jy0 + 15), (cx + 4, jy0 + 15)], fill=(248, 113, 113, 140), width=1)
    out["din_gnd_busbar"] = im

    # 13. din_rail_c45 (Realistic 35mm slotted yellow-zinc C45 steel DIN rail)
    rw, rh = 640, 96
    rail = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    dr = ImageDraw.Draw(rail)
    # Metallic iridescent yellow-zinc vertical gradient matching real C45 steel DIN rail
    for y in range(rh):
        t = y / (rh - 1)
        if t < 0.14:
            # Top folded lip (bright pale gold-silver)
            u = t / 0.14
            c = (int(208 + 30 * u), int(196 + 32 * u), int(122 + 30 * u))
        elif t < 0.22:
            # Upper crease shadow
            u = (t - 0.14) / 0.08
            c = (int(142 - 18 * u), int(128 - 20 * u), int(62 - 10 * u))
        elif t < 0.78:
            # Inner flat channel (warm yellow-zinc with subtle horizontal sheen)
            u = abs(t - 0.50) / 0.28
            c = (int(228 - 32 * u), int(218 - 34 * u), int(134 - 28 * u))
        elif t < 0.86:
            # Lower crease shadow
            u = (t - 0.78) / 0.08
            c = (int(132 - 16 * u), int(118 - 18 * u), int(56 - 10 * u))
        else:
            # Bottom folded lip
            u = (t - 0.86) / 0.14
            c = (int(220 - 30 * u), int(206 - 28 * u), int(126 - 22 * u))
        dr.line([(0, y), (rw, y)], fill=(*c, 255))
    # Subtle iridescent green-pink chromate vertical sheen bands
    overlay = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    do = ImageDraw.Draw(overlay)
    for bx in range(0, rw, 96):
        do.rectangle([bx, 18, bx + 42, 78], fill=(170, 210, 140, 22))
        do.rectangle([bx + 48, 18, bx + 84, 78], fill=(224, 178, 128, 22))
    rail = Image.alpha_composite(rail, overlay)
    dr = ImageDraw.Draw(rail)
    dr.line([(0, 0), (rw, 0)], fill=(120, 102, 50, 255), width=2)
    dr.line([(0, rh - 1), (rw, rh - 1)], fill=(120, 102, 50, 255), width=2)
    # Evenly spaced oval mounting slots along the centerline (matching real slotted C45 DIN rail)
    for sx in range(34, rw - 20, 56):
        dr.rounded_rectangle([sx - 18, 36, sx + 18, 60], radius=12, fill=(58, 64, 74, 255), outline=(102, 88, 44, 255), width=2)
        dr.rounded_rectangle([sx - 15, 39, sx + 15, 57], radius=9, fill=(38, 44, 52, 255))
    out["din_rail_c45"] = rail

    return out


def fix_ddr15g5_silkscreen(rgba: Image.Image) -> Image.Image:
    """Fix DDR-15G-5 silkscreen (TOP=Output +Vo/-Vo, BOTTOM=Input -Vin/+Vin) & strip MW brand logo."""
    im = rgba.copy()
    w, h = im.size
    draw = ImageDraw.Draw(im)
    f_pin = _load_small_font(10)
    f_tag = _load_small_font(8)
    # Strip MW logo left of DDR-15G-5 text
    lbl_bg = im.getpixel((int(w * 0.30), int(h * 0.31)))
    draw.rectangle([int(w * 0.14), int(h * 0.335), int(w * 0.345), int(h * 0.388)], fill=(lbl_bg[0], lbl_bg[1], lbl_bg[2], 255))

    # Top band (below top green terminal block): DC OUTPUT 5V (Pin 1 left +Vo, Pin 2 right -Vo)
    top_bg = im.getpixel((w // 2, 74))
    draw.rectangle([16, 58, w - 16, 90], fill=(top_bg[0], top_bg[1], top_bg[2], 255))
    draw.text((int(w * 0.36), 66), "+Vo", fill=(15, 118, 110, 255), font=f_pin, anchor="mm")
    draw.text((int(w * 0.66), 66), "-Vo", fill=(51, 65, 85, 255), font=f_pin, anchor="mm")
    draw.rounded_rectangle([22, 75, w - 22, 88], radius=3, fill=(15, 118, 110, 255))
    draw.text((w // 2, 81), "OUT 5V (上出)", fill=(255, 255, 255, 255), font=f_tag, anchor="mm")

    # Bottom band (above bottom green terminal block): DC INPUT 12V (Pin 3 left -Vin, Pin 4 right +Vin)
    bot_bg = im.getpixel((w // 2, 405))
    draw.rectangle([16, 390, w - 16, 420], fill=(bot_bg[0], bot_bg[1], bot_bg[2], 255))
    draw.rounded_rectangle([20, 391, w - 20, 404], radius=3, fill=(180, 83, 9, 255))
    draw.text((w // 2, 397), "IN 12V (下入)", fill=(255, 255, 255, 255), font=f_tag, anchor="mm")
    draw.text((int(w * 0.35), 412), "-Vin", fill=(51, 65, 85, 255), font=f_pin, anchor="mm")
    draw.text((int(w * 0.67), 412), "+Vin", fill=(180, 83, 9, 255), font=f_pin, anchor="mm")
    return im


def build_wago_221_x2(wago_single: Image.Image) -> Image.Image:
    """Composite two 5-port WAGO 221-415 blocks with an orange bridge jumper wire (4+4 = 8 usable ports)."""
    blk_w, blk_h = 300, 194
    gap = 16
    total_w = blk_w * 2 + gap
    total_h = blk_h + 36
    im = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    blk = wago_single.resize((blk_w, blk_h), Image.Resampling.LANCZOS)
    im.paste(blk, (0, 0), blk)
    im.paste(blk, (blk_w + gap, 0), blk)
    d = ImageDraw.Draw(im)
    # Draw orange bridge jumper from Left Port 5 (u=0.87 of left block) to Right Port 1 (u=0.13 of right block)
    x_l = int(blk_w * 0.87)
    x_r = blk_w + gap + int(blk_w * 0.13)
    y_port = int(blk_h * 0.90)
    y_loop = total_h - 10
    d.line([(x_l, y_port), (x_l, y_loop), (x_r, y_loop), (x_r, y_port)], fill=(234, 88, 12, 255), width=8, joint="curve")
    d.line([(x_l, y_port), (x_l, y_loop), (x_r, y_loop), (x_r, y_port)], fill=(254, 215, 170, 255), width=2)
    f_xs = _load_small_font(12)
    d.rounded_rectangle([total_w // 2 - 58, y_loop - 14, total_w // 2 + 58, y_loop + 6], radius=5, fill=(15, 23, 42, 235), outline=(234, 88, 12, 255), width=2)
    d.text((total_w // 2, y_loop - 4), "過橋跳線 (8 可用孔)", fill=(254, 240, 138, 255), font=f_xs, anchor="mm")
    return im


def fix_esp32_silkscreen(rgba: Image.Image) -> Image.Image:
    """Replace AI-hallucinated silkscreen on esp32_s3 with exact official 44-pin Espressif J1/J3 labels."""
    im = rgba.copy()
    w, h = im.size
    draw = ImageDraw.Draw(im)
    # Sample exact solid opaque PCB green from top-center margin (never transparent corner!)
    g_col = im.getpixel((w // 2, 16))
    pcb_green = (g_col[0], g_col[1], g_col[2], 255)
    # Cleanly repaint ONLY the outer silkscreen text strips (never touch screw heads!)
    draw.rectangle([3, 34, 26, h - 34], fill=pcb_green)
    draw.rectangle([w - 27, 34, w - 4, h - 34], fill=pcb_green)

    left_labels = [
        "3V3", "3V3", "RST", "IO4", "IO5", "IO6", "IO7", "IO15", "IO16", "IO17", "IO18",
        "IO8", "IO3", "IO46", "IO9", "IO10", "IO11", "IO12", "IO13", "IO14", "5V", "GND",
    ]
    right_labels = [
        "GND", "TX", "RX", "IO1", "IO2", "IO42", "IO41", "IO40", "IO39", "IO38", "X37",
        "X36", "X35", "IO0", "IO45", "IO48", "IO47", "IO21", "IO20", "IO19", "GND", "GND",
    ]
    # Measured exact screw centers on 343x480 esp32_s3.webp (L01=45.9 .. L22=434.9)
    y_start, y_end = 45.7, 434.8
    font = _load_small_font(9)
    f_tiny = _load_small_font(7)
    for i in range(22):
        cy = y_start + (y_end - y_start) * (i / 21.0)
        ll = left_labels[i]
        rl = right_labels[i]
        draw.text((14, cy), ll, fill=(255, 255, 255, 255), font=font, anchor="mm")
        if rl == "IO38":
            # v1.1 GPIO38 connects to onboard WS2812 RGB LED — highlight amber!
            draw.rectangle([w - 28, cy - 6, w - 3, cy + 6], fill=(217, 119, 6, 255), outline=(254, 240, 138, 255), width=1)
            draw.text((w - 15, cy), rl, fill=(15, 23, 42, 255), font=font, anchor="mm")
            draw.rounded_rectangle([w - 72, cy - 6, w - 30, cy + 6], radius=2, fill=(180, 83, 9, 235))
            draw.text((w - 51, cy), "RGB禁", fill=(254, 240, 138, 255), font=f_tiny, anchor="mm")
        elif rl.startswith("X"):
            draw.rectangle([w - 26, cy - 6, w - 5, cy + 6], fill=(185, 28, 28, 255))
            draw.text((w - 15, cy), rl, fill=(254, 240, 138, 255), font=font, anchor="mm")
        else:
            draw.text((w - 15, cy), rl, fill=(255, 255, 255, 255), font=font, anchor="mm")
    return im


def fix_ph4502c_silkscreen(rgba: Image.Image) -> Image.Image:
    """Redraw PH-4502C 6-pin silkscreen to match real hardware: V+ / G / G / Po / Do / To (Po is pin 4)."""
    im = rgba.copy()
    draw = ImageDraw.Draw(im)
    f_pin = _load_small_font(10)
    f_sm = _load_small_font(8)
    # Clean PCB blue sampled near header
    pcb_blue = (12, 76, 114, 255)
    draw.rectangle([372, 41, 416, 148], fill=pcb_blue)
    # Protruding gold pins measured on 480x200: [52.5, 69.5, 86.0, 103.0, 120.0, 136.5]
    pin_rows = [
        ("V+", 52.5,  (234, 88, 12, 255),  (255, 255, 255, 255)),
        ("G",  69.5,  (30, 41, 59, 255),   (226, 232, 240, 255)),
        ("G",  86.0,  (30, 41, 59, 255),   (226, 232, 240, 255)),
        ("Po", 103.0, (202, 138, 4, 255),  (254, 249, 195, 255)),
        ("Do", 120.0, (15, 23, 42, 200),   (203, 213, 225, 255)),
        ("To", 136.5, (15, 23, 42, 200),   (203, 213, 225, 255)),
    ]
    for lbl, py, bg, fg in pin_rows:
        draw.rounded_rectangle([386, py - 7, 414, py + 7], radius=3, fill=bg)
        draw.text((400, py), lbl, fill=fg, font=f_pin, anchor="mm")
    # Bracket joining both G pins (parallel common GND)
    draw.line([(383, 69), (378, 69), (378, 86), (383, 86)], fill=(125, 211, 252, 255), width=2)
    # Compact top note banner
    draw.rounded_rectangle([140, 6, 368, 22], radius=4, fill=(15, 23, 42, 235))
    draw.text((254, 14), "實物6針: V+/G/G/Po(第4針)/Do/To", fill=(254, 240, 138, 255), font=f_sm, anchor="mm")
    return im


def fix_relay2ch_silkscreen(rgba: Image.Image) -> Image.Image:
    """Fix D1/D2 typo, right-edge NO1/NC2 clipping, strip SONGLE brand, and add H/L + JD-VCC badge."""
    im = rgba.copy()
    w, h = im.size
    draw = ImageDraw.Draw(im)
    f_xs = _load_small_font(9)
    f_pin = _load_small_font(8)
    # 0. Paint out SONGLE logo text on both blue relay cubes
    rel_blue = im.getpixel((int(w * 0.56), int(h * 0.34)))
    draw.rectangle([int(w * 0.45), int(h * 0.39), int(w * 0.72), int(h * 0.465)], fill=(rel_blue[0], rel_blue[1], rel_blue[2], 255))
    draw.rectangle([int(w * 0.45), int(h * 0.82), int(w * 0.72), int(h * 0.895)], fill=(rel_blue[0], rel_blue[1], rel_blue[2], 255))
    # 1. Cover duplicate bottom "D1" typo next to LED2 (x=122..152, y=282..324)
    draw.rectangle([120, 282, 152, 326], fill=(1, 67, 111, 255))
    # 2. Clean right-edge contact labels (NO1/COM1/NC1, NO2/COM2/NC2) so zero edge clipping
    right_lbls = [
        ("NC1",  0.18),
        ("COM1", 0.30),
        ("NO1",  0.42),
        ("NC2",  0.57),
        ("COM2", 0.69),
        ("NO2",  0.81),
    ]
    draw.rectangle([438, 20, w - 1, 316], fill=(2, 60, 86, 255))
    for lbl, v in right_lbls:
        cy = int(h * v)
        col = (254, 240, 138, 255) if lbl in ("NO1", "NC2", "COM1", "COM2") else (203, 213, 225, 255)
        draw.text((458, cy), lbl, fill=col, font=f_xs, anchor="mm")
    # 3. Amber finalized decision badge over JD-VCC jumper area
    draw.rounded_rectangle([6, 208, 122, 268], radius=5, fill=(120, 53, 15, 242), outline=(251, 191, 36, 255), width=2)
    draw.text((64, 221), "定案: H/L款設H", fill=(254, 240, 138, 255), font=f_xs, anchor="mm")
    draw.text((64, 237), "+ 10kΩ 下拉 ×2", fill=(255, 255, 255, 255), font=f_pin, anchor="mm")
    draw.text((64, 253), "低電平必拔跳帽", fill=(253, 186, 116, 255), font=f_pin, anchor="mm")
    return im


def annotate_ds18b20(rgba: Image.Image) -> Image.Image:
    """Pad left of real DS18B20 studio photo with crisp VCC / DQ / GND terminal badges."""
    pad_l = 52
    im = Image.new("RGBA", (rgba.width + pad_l, max(rgba.height, 96)), (0, 0, 0, 0))
    y_off = (im.height - rgba.height) // 2
    im.paste(rgba, (pad_l, y_off), rgba)
    d = ImageDraw.Draw(im)
    f_xs = _load_small_font(9)
    h = im.height
    for lbl, v, bg in (("VCC", 0.283, (234, 88, 12, 255)), ("DQ", 0.500, (22, 163, 74, 255)), ("GND", 0.717, (30, 41, 59, 255))):
        cy = int(h * v)
        d.rounded_rectangle([4, cy - 10, 46, cy + 10], radius=4, fill=bg, outline=(255, 255, 255, 220), width=1)
        d.text((25, cy), lbl, fill=(255, 255, 255, 255), font=f_xs, anchor="mm")
    return im


def annotate_orp_sensor(rgba: Image.Image) -> Image.Image:
    """Pad left of real industrial RS485 ORP studio photo with crisp 12V+ / GND / A+ / B- badges matching the 4 leads."""
    pad_l = 56
    im = Image.new("RGBA", (rgba.width + pad_l, max(rgba.height, 112)), (0, 0, 0, 0))
    y_off = (im.height - rgba.height) // 2
    im.paste(rgba, (pad_l, y_off), rgba)
    d = ImageDraw.Draw(im)
    f_xs = _load_small_font(9)
    h = im.height
    # Matches photo wire order top->bottom: red (12V+), black (GND), yellow (RS485 A+), green (RS485 B-)
    leads = [
        ("12V+", 0.22, (180, 83, 9, 255),   (255, 255, 255, 255)),
        ("GND",  0.41, (30, 41, 59, 255),   (255, 255, 255, 255)),
        ("A+",   0.60, (202, 138, 4, 255),  (255, 255, 255, 255)),
        ("B-",   0.79, (21, 128, 61, 255),  (255, 255, 255, 255)),
    ]
    for lbl, v, bg, fg in leads:
        cy = int(h * v)
        d.rounded_rectangle([4, cy - 10, 48, cy + 10], radius=4, fill=bg, outline=(255, 255, 255, 220), width=1)
        d.text((26, cy), lbl, fill=fg, font=f_xs, anchor="mm")
    return im


def clean_fuse_rt18(rgba: Image.Image) -> Image.Image:
    """Paint out CHYSN brand mark above RT18-32X using matched white body color."""
    im = rgba.copy()
    w, h = im.size
    d = ImageDraw.Draw(im)
    bg = im.getpixel((w // 2, int(h * 0.24)))
    d.rectangle([int(w * 0.08), int(h * 0.275), int(w * 0.92), int(h * 0.345)], fill=(bg[0], bg[1], bg[2], 255))
    return im


def clean_rs485_mod(rgba: Image.Image) -> Image.Image:
    """Paint out W logo and Waveshare text on TTL TO RS485 (C) PCB while preserving pinout & model name."""
    im = rgba.copy()
    w, h = im.size
    d = ImageDraw.Draw(im)
    pcb_blk = im.getpixel((int(w * 0.28), int(h * 0.16)))
    d.rectangle([int(w * 0.35), int(h * 0.08), int(w * 0.65), int(h * 0.60)], fill=(pcb_blk[0], pcb_blk[1], pcb_blk[2], 255))
    f_sub = _load_small_font(10)
    d.text((w // 2, int(h * 0.38)), "雙隔離通訊模組", fill=(203, 213, 225, 255), font=f_sub, anchor="mm")
    return im


def clean_soft_start_24v(raw_img: Image.Image) -> Image.Image:
    """Extract clean HD RGBA white ZXL-H12 module + 4 bottom leads; wipe entire faceplate & redraw crisp vector TTF."""
    rgb = raw_img.convert("RGB")
    w, h = rgb.size
    # Exact same crop box so PIN_UV_MAP.soft_start_1/2 stays locked to the 4 bottom leads!
    x0, y0, x1, y1 = int(w * 0.08), int(h * 0.01), int(w * 0.98), h
    crop = rgb.crop((x0, y0, x1, y1)).convert("RGBA")
    # Upscale immediately to high-res target height 680 so text & crisp vector dividers render razor sharp
    target_h = 680
    target_w = int(round(crop.width * (target_h / crop.height)))
    crop = crop.resize((target_w, target_h), Image.Resampling.LANCZOS)
    cw, ch = crop.size
    px = crop.load()
    # Knock out blurry beige background cleanly outside white casing (y < 0.76*ch) and between leads (y >= 0.76*ch)
    for y in range(ch):
        for x in range(cw):
            r, g, b, a = px[x, y]
            if y < int(ch * 0.76):
                if (x < int(cw * 0.04) or x > int(cw * 0.96) or (y < int(ch * 0.095) and (x < int(cw * 0.34) or x > int(cw * 0.66)))):
                    if (r - b) > 12 or r < 210:
                        px[x, y] = (r, g, b, 0)
            else:
                is_red = r > 110 and r > g + 45 and r > b + 45
                is_blk = r < 68 and g < 68 and b < 72
                is_ear = y < int(ch * 0.825) and int(cw * 0.36) < x < int(cw * 0.62) and r > 195 and g > 195 and b > 195
                if not (is_red or is_blk or is_ear):
                    px[x, y] = (r, g, b, 0)

    # Extract crisp circular patch of ONLY the round black tactile button before wiping faceplate
    btn_cx, btn_cy, btn_r = int(cw * 0.785), int(ch * 0.453), int(cw * 0.056)
    btn_box = (btn_cx - btn_r, btn_cy - btn_r, btn_cx + btn_r, btn_cy + btn_r)
    btn_patch = crop.crop(btn_box).copy()
    btn_mask = Image.new("L", btn_patch.size, 0)
    ImageDraw.Draw(btn_mask).ellipse([1, 1, btn_patch.width - 2, btn_patch.height - 2], fill=255)

    # Wipe the ENTIRE inner faceplate cleanly (removes brand logo, QR code, "手册", AND right-edge tick marks!)
    d = ImageDraw.Draw(crop)
    face_bg = (234, 236, 240, 255)
    d.rounded_rectangle([int(cw * 0.095), int(ch * 0.100), int(cw * 0.905), int(ch * 0.708)], radius=10, fill=face_bg)
    # Paste back ONLY the clean circular black tactile button
    crop.paste(btn_patch, btn_box[:2], btn_mask)

    f_title = _load_small_font(34)
    f_spec = _load_small_font(20)
    f_sm = _load_small_font(16)
    f_xs = _load_small_font(14)
    f_pin = _load_small_font(22)

    d.text((int(cw * 0.50), int(ch * 0.170)), "燈帶緩啟動器", fill=(15, 23, 42, 255), font=f_title, anchor="mm")
    d.text((int(cw * 0.50), int(ch * 0.245)), "型號: ZXL-H12", fill=(30, 41, 59, 255), font=f_spec, anchor="mm")
    d.text((int(cw * 0.50), int(ch * 0.300)), "DC 12-24V · 最大 240W", fill=(51, 65, 85, 255), font=f_sm, anchor="mm")
    d.text((int(cw * 0.50), int(ch * 0.350)), "1 / 3 / 5 / 8 秒 四檔漸亮", fill=(109, 40, 217, 255), font=f_sm, anchor="mm")

    d.rounded_rectangle([int(cw * 0.13), int(ch * 0.415), int(cw * 0.63), int(ch * 0.560)], radius=9, fill=(248, 250, 252, 255), outline=(148, 163, 184, 255), width=2)
    d.text((int(cw * 0.38), int(ch * 0.462)), "防驚嚇珍珠蚌", fill=(15, 23, 42, 255), font=f_sm, anchor="mm")
    d.text((int(cw * 0.38), int(ch * 0.515)), "鋁基板・阻燃外殼", fill=(51, 65, 85, 255), font=f_xs, anchor="mm")
    d.text((btn_cx, int(ch * 0.506)), "緩啟動時間", fill=(51, 65, 85, 255), font=f_xs, anchor="mm")

    # Crisp bottom wiring labels + clean horizontal & vertical divider lines
    d.line([(int(cw * 0.11), int(ch * 0.598)), (int(cw * 0.89), int(ch * 0.598))], fill=(51, 65, 85, 255), width=2)
    d.line([(int(cw * 0.495), int(ch * 0.612)), (int(cw * 0.495), int(ch * 0.698))], fill=(30, 41, 59, 255), width=3)
    d.text((int(cw * 0.30), int(ch * 0.628)), "進線 12/24V", fill=(15, 23, 42, 255), font=f_sm, anchor="mm")
    d.text((int(cw * 0.70), int(ch * 0.628)), "出線 12/24V", fill=(15, 23, 42, 255), font=f_sm, anchor="mm")
    d.text((int(cw * 0.21), int(ch * 0.674)), "V-", fill=(15, 23, 42, 255), font=f_pin, anchor="mm")
    d.text((int(cw * 0.36), int(ch * 0.674)), "V+", fill=(220, 38, 38, 255), font=f_pin, anchor="mm")
    d.text((int(cw * 0.62), int(ch * 0.674)), "V+", fill=(220, 38, 38, 255), font=f_pin, anchor="mm")
    d.text((int(cw * 0.78), int(ch * 0.674)), "V-", fill=(15, 23, 42, 255), font=f_pin, anchor="mm")
    return crop


def annotate_a02yyuw(raw_img: Image.Image) -> Image.Image:
    """Extract real matte-black dual-transducer head + strain-relief boot from a02yyuw_front.png
    onto a clean 520x320 RGBA canvas and render a photorealistic 3D-shaded cable splitting cleanly
    into 4 straight horizontal leads (Red VCC / Yellow TX / White RX / Black GND) with exact tip UVs."""
    import math
    rgb = raw_img.convert("RGB")
    # Real sensor head + dual mounting ears + molded ribbed boot (exclude tangled lower coil)
    head_rgb = rgb.crop((40, 24, 428, 220))
    head_rgba = knockout_edge_white(head_rgb, threshold=232)
    hw, hh = head_rgba.size
    hpx = head_rgba.load()

    # Punch out the two interior mounting-ear screw holes cleanly (zero flood-fill into dark body)
    def _punch_hole(x0, x1, y0, y1):
        vis = bytearray(hw * hh)
        q: deque[tuple[int, int]] = deque()
        for y in range(y0, y1):
            for x in range(x0, x1):
                r, g, b, a = hpx[x, y]
                if a > 0 and r >= 220 and g >= 220 and b >= 220 and abs(r - g) < 20 and abs(g - b) < 20:
                    idx = y * hw + x
                    if not vis[idx]:
                        vis[idx] = 1
                        q.append((x, y))
        while q:
            x, y = q.popleft()
            r, g, b, _ = hpx[x, y]
            hpx[x, y] = (r, g, b, 0)
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < hw and 0 <= ny < hh:
                    idx = ny * hw + nx
                    if not vis[idx]:
                        nr, ng, nb, na = hpx[nx, ny]
                        if na > 0 and nr >= 220 and ng >= 220 and nb >= 220 and abs(nr - ng) < 20 and abs(ng - nb) < 20:
                            vis[idx] = 1
                            q.append((nx, ny))

    _punch_hole(22, 68, 52, 102)
    _punch_hole(324, 370, 52, 102)

    # Also trim thin coiled cable tail pixels below the ribbed boot (keep only centered boot x ∈ [172..218] at y > 186)
    for y in range(180, hh):
        for x in range(hw):
            if y > 188 and (x < 174 or x > 218):
                r, g, b, _ = hpx[x, y]
                hpx[x, y] = (r, g, b, 0)

    # Resize crisp real head to width 340 -> 340 x 172 and place top-right on 520x320 RGBA canvas
    out_w, out_h = 520, 320
    im = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    head_fit = head_rgba.resize((340, 172), Image.Resampling.LANCZOS)
    x_paste, y_paste = 172, 10
    im.paste(head_fit, (x_paste, y_paste), head_fit)

    # Exact bottom center of molded ribbed strain-relief boot
    boot_x = x_paste + int(round(340 * ((235 - 40) / (428 - 40))))  # ~343
    boot_y = y_paste + 166                                           # ~176
    sleeve_x1 = 258
    sleeve_x0 = 208
    mid_y = 226  # exact center of the 4 horizontal leads v = [0.54, 0.65, 0.76, 0.87]

    d = ImageDraw.Draw(im)

    # Helper: draw smooth 3D-shaded cable polyline (dark casing + subtle upper specular ridge)
    def draw_shaded_cable(pts, width, base_col, hi_col, rim_col):
        d.line(pts, fill=rim_col, width=width + 2, joint="curve")
        d.line(pts, fill=base_col, width=width, joint="curve")
        hi_pts = [(px, py - max(1, width // 4)) for (px, py) in pts]
        d.line(hi_pts, fill=hi_col, width=max(1, width // 3), joint="curve")

    # Smooth 90° curved black waterproof jacket cable from boot_x/boot_y down to mid_y, then left to breakout sleeve
    cable_r = 24
    turn_pts = [(boot_x, boot_y - 3), (boot_x, mid_y - cable_r)]
    for step in range(1, 13):
        ang = (step / 12.0) * (math.pi / 2.0)
        cx = (boot_x - cable_r) + cable_r * math.cos(ang)
        cy = (mid_y - cable_r) + cable_r * math.sin(ang)
        turn_pts.append((cx, cy))
    turn_pts.append((sleeve_x1 - 2, mid_y))
    draw_shaded_cable(turn_pts, 14, (28, 32, 38, 255), (84, 92, 106, 255), (10, 12, 16, 255))

    # 4 straight horizontal insulated wire leads (EXACT tip u=0.055 -> x=29, v=[0.54,0.65,0.76,0.87] -> y=[173,208,243,278])
    tip_x = int(round(out_w * 0.055))  # 29
    lead_specs = [
        ("VCC", int(round(out_h * 0.54)), (220, 38, 38, 255),   (252, 165, 165, 255), (127, 29, 29, 255), (255, 255, 255, 255)),
        ("TX",  int(round(out_h * 0.65)), (234, 179, 8, 255),   (254, 240, 138, 255), (133, 77, 14, 255), (15, 23, 42, 255)),
        ("RX",  int(round(out_h * 0.76)), (236, 240, 245, 255), (255, 255, 255, 255), (100, 116, 139, 255), (15, 23, 42, 255)),
        ("GND", int(round(out_h * 0.87)), (30, 36, 44, 255),    (100, 112, 128, 255), (9, 12, 16, 255),   (255, 255, 255, 255)),
    ]
    f_tag = _load_small_font(12)
    for idx, (lbl, ly, base_c, hi_c, rim_c, txt_c) in enumerate(lead_specs):
        start_y = mid_y + int((idx - 1.5) * 9)
        pts = [(sleeve_x0 + 4, start_y), (176, ly), (tip_x + 12, ly)]
        draw_shaded_cable(pts, 7, base_c, hi_c, rim_c)
        # Shiny silver tinned stripped/ferruled metal tip centered at (tip_x, ly)
        d.rounded_rectangle([tip_x - 4, ly - 4, tip_x + 14, ly + 4], radius=2,
                            fill=(203, 213, 225, 255), outline=(71, 85, 105, 255), width=1)
        d.line([(tip_x - 2, ly - 2), (tip_x + 12, ly - 2)], fill=(255, 255, 255, 240), width=2)
        # Compact crisp micro-tag seated right on the lead (zero floating detached box!)
        d.rounded_rectangle([94, ly - 10, 138, ly + 10], radius=4, fill=base_c, outline=rim_c, width=1)
        d.text((116, ly), lbl, fill=txt_c, font=f_tag, anchor="mm")

    # Molded black heat-shrink breakout sleeve drawn ON TOP of wire origins for seamless industrial look
    d.rounded_rectangle([sleeve_x0, mid_y - 16, sleeve_x1, mid_y + 16], radius=6,
                        fill=(22, 26, 32, 255), outline=(64, 72, 86, 255), width=2)
    d.rounded_rectangle([sleeve_x0 + 6, mid_y - 12, sleeve_x1 - 6, mid_y - 4], radius=3, fill=(58, 66, 78, 175))
    d.line([(sleeve_x0 + 10, mid_y - 16), (sleeve_x0 + 10, mid_y + 16)], fill=(15, 18, 24, 220), width=2)
    d.line([(sleeve_x1 - 10, mid_y - 16), (sleeve_x1 - 10, mid_y + 16)], fill=(15, 18, 24, 220), width=2)
    return im


def annotate_lxw20_sw(rgba: Image.Image) -> Image.Image:
    """Clean red vendor text from blue LXW20-11M and draw 4 real bottom 6.3mm silver male spade tabs (13 / 21- / 22+ / 14)."""
    body = rgba.copy()
    bw, bh = body.size
    db = ImageDraw.Draw(body)
    # Sample exact blue plastic housing between Ith 16A and schematic, paint out red vendor text
    blue_bg = body.getpixel((int(bw * 0.50), int(bh * 0.665)))
    db.rectangle([int(bw * 0.085), int(bh * 0.678), int(bw * 0.90), int(bh * 0.768)], fill=(blue_bg[0], blue_bg[1], blue_bg[2], 255))

    pad_b = 58
    im = Image.new("RGBA", (bw, bh + pad_b), (0, 0, 0, 0))
    im.paste(body, (0, 0), body)
    d = ImageDraw.Draw(im)
    f_xs = _load_small_font(10)
    # Exact horizontal positions matching 13, 21, 22, 14 markings on the blue faceplate
    tabs = [
        ("13",    0.165, False),
        ("21(-)", 0.345, True),
        ("22(+)", 0.655, True),
        ("14",    0.835, False),
    ]
    for lbl, u, active in tabs:
        cx = int(bw * u)
        # Flat metallic 6.3mm silver male spade tab descending out of bottom
        tab_w = 10
        d.rounded_rectangle([cx - tab_w // 2, bh - 4, cx + tab_w // 2, bh + 34], radius=2,
                            fill=(203, 213, 225, 255), outline=(71, 85, 105, 255), width=2)
        d.line([(cx - 2, bh - 2), (cx - 2, bh + 30)], fill=(248, 250, 252, 255), width=2)
        d.ellipse([cx - 2, bh + 18, cx + 2, bh + 22], fill=(71, 85, 105, 255))
        if active:
            bg_c = (185, 28, 28, 255) if "+" in lbl else (30, 41, 59, 255)
            d.rounded_rectangle([cx - 20, bh + 37, cx + 20, bh + 54], radius=4, fill=bg_c, outline=(254, 240, 138, 255), width=1)
            d.text((cx, bh + 45), lbl, fill=(255, 255, 255, 255), font=f_xs, anchor="mm")
        else:
            d.rounded_rectangle([cx - 12, bh + 38, cx + 12, bh + 53], radius=3, fill=(148, 163, 184, 220))
            d.text((cx, bh + 45), lbl, fill=(15, 23, 42, 255), font=f_xs, anchor="mm")
    return im


def annotate_ph_divider(rgba: Image.Image) -> Image.Image:
    """Stamp crisp non-overlapping pH PO / GND / OUT→AIN0 badges + top banner on ph_divider."""
    im = rgba.copy()
    w, h = im.size
    draw = ImageDraw.Draw(im)
    f_badge = _load_small_font(10)
    f_top = _load_small_font(10)
    # Clean compact top banner without covering the two 10kΩ color-coded resistors
    draw.rounded_rectangle([14, 6, w - 14, 24], radius=5, fill=(15, 23, 42, 230))
    draw.text((w // 2, 15), "2:1 分壓 (10kΩ+10kΩ) | pH PO / GND / OUT→AIN0", fill=(254, 240, 138, 255), font=f_top, anchor="mm")
    # Three green terminal screws sit at u ≈ 0.39, 0.50, 0.61 — stagger GND slightly higher to avoid overlap!
    for label, u, v, hw, bg in (
        ("pH PO",    0.39, 0.69, 21, (180, 83, 9, 240)),
        ("GND",      0.50, 0.59, 18, (15, 23, 42, 240)),
        ("OUT→AIN0", 0.61, 0.69, 31, (15, 118, 110, 240)),
    ):
        cx = int(w * u)
        cy = int(h * v)
        draw.rounded_rectangle([cx - hw, cy - 9, cx + hw, cy + 9], radius=4, fill=bg)
        draw.text((cx, cy), label, fill=(255, 255, 255, 255), font=f_badge, anchor="mm")
    return im


def main() -> int:
    if not MANIFEST_PATH.is_file():
        print(f"[ERROR] 找不到 {MANIFEST_PATH}", file=sys.stderr)
        return 1

    manifest: dict[str, str] = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PARTS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JS_PATH.parent.mkdir(parents=True, exist_ok=True)

    packed: dict[str, str] = {}
    thumb_map: dict[str, Image.Image] = {}
    total_before = 0
    total_after = 0

    # 1. Process all real generated studio photographs (keep backup of old ads1115.jpg untouched!)
    for key, src_str in sorted(manifest.items()):
        src = Path(src_str)
        if src.parent.resolve() == BACKUP_DIR.resolve() and src.is_file():
            bak = src
        else:
            bak = BACKUP_DIR / f"{key}{src.suffix.lower() or '.png'}"
            if not bak.exists():
                if not src.is_file():
                    print(f"[ERROR] 圖片不存在: {key} -> {src}", file=sys.stderr)
                    return 1
                shutil.copy2(src, bak)

        # All real studio/manufacturer photographs (including newly upgraded ads1115, fuse_rt18, din_ind_24v/12v, lxw20_sw!)
        before_sz = bak.stat().st_size
        total_before += before_sz

        img = Image.open(bak)
        if key == "soft_start_24v":
            rgba = clean_soft_start_24v(img)
        elif key == "a02yyuw":
            rgba = annotate_a02yyuw(img)
        else:
            cropped = autocrop_white(img)
            rgba = knockout_edge_white(cropped)
        max_edge = 680 if key == "soft_start_24v" else (520 if key == "a02yyuw" else (480 if key in HERO_KEYS else 360))
        if max(rgba.width, rgba.height) > max_edge:
            rgba.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
        if key == "esp32_s3":
            rgba = fix_esp32_silkscreen(rgba)
        elif key == "ddr_15g_5":
            rgba = fix_ddr15g5_silkscreen(rgba)
        elif key == "fuse_rt18":
            rgba = clean_fuse_rt18(rgba)
        elif key == "rs485_mod":
            rgba = clean_rs485_mod(rgba)
        elif key == "ph_divider":
            rgba = annotate_ph_divider(rgba)
        elif key == "ph_4502c":
            rgba = fix_ph4502c_silkscreen(rgba)
        elif key == "relay_2ch":
            rgba = fix_relay2ch_silkscreen(rgba)
        elif key == "ds18b20":
            rgba = annotate_ds18b20(rgba)
        elif key == "orp_sensor":
            rgba = annotate_orp_sensor(rgba)
        elif key == "lxw20_sw":
            rgba = annotate_lxw20_sw(rgba)

        out_webp = OUT_PARTS_DIR / f"{key}.webp"
        rgba.save(out_webp, format="WEBP", quality=92 if key == "soft_start_24v" else 84, method=6)
        raw_bytes = out_webp.read_bytes()
        after_sz = len(raw_bytes)
        total_after += after_sz

        packed[key] = f"data:image/webp;base64,{base64.b64encode(raw_bytes).decode('ascii')}"
        thumb_map[key] = rgba.copy()
        print(f"  [REAL  ] {key:14s}: {before_sz:>9,} B -> {after_sz:>6,} B ({rgba.width}x{rgba.height} RGBA)")

    # 2. Synthesize 12 clean studio textures (+ composite 2x bridged WAGO 221-415)
    synth_items = synthesize_studio_textures()
    if "wago_221" in thumb_map:
        synth_items["wago_221_x2"] = build_wago_221_x2(thumb_map["wago_221"])
    for key, rgba in sorted(synth_items.items()):
        out_webp = OUT_PARTS_DIR / f"{key}.webp"
        rgba.save(out_webp, format="WEBP", quality=92 if key == "din_gnd_busbar" else 88, method=6)
        raw_bytes = out_webp.read_bytes()
        total_after += len(raw_bytes)
        packed[key] = f"data:image/webp;base64,{base64.b64encode(raw_bytes).decode('ascii')}"
        thumb_map[key] = rgba.copy()
        print(f"  [STUDIO] {key:14s}:   (synth)   -> {len(raw_bytes):>6,} B ({rgba.width}x{rgba.height} RGBA)")

    # 2b. Pack 4 purchased real vertical probe cutouts for Step 4g (pre-extracted RGBA PNGs)
    for pkey in ("probe_ph", "probe_tds", "probe_ds18b20", "probe_orp"):
        ppath = BACKUP_DIR / f"{pkey}.png"
        if ppath.is_file():
            rgba = Image.open(ppath).convert("RGBA")
            if max(rgba.width, rgba.height) > 380:
                rgba.thumbnail((380, 380), Image.Resampling.LANCZOS)
            out_webp = OUT_PARTS_DIR / f"{pkey}.webp"
            rgba.save(out_webp, format="WEBP", quality=86, method=6)
            raw_bytes = out_webp.read_bytes()
            total_after += len(raw_bytes)
            packed[pkey] = f"data:image/webp;base64,{base64.b64encode(raw_bytes).decode('ascii')}"
            thumb_map[pkey] = rgba.copy()
            print(f"  [PROBE ] {pkey:14s}: {ppath.stat().st_size:>9,} B -> {len(raw_bytes):>6,} B ({rgba.width}x{rgba.height} RGBA)")

    # 3. Write offline Base64 JS bundle
    js_lines = [
        "/* AUTO-GENERATED by scripts/pack_part_textures.py — DO NOT EDIT MANUALLY */",
        "/* Offline Base64 RGBA WebP studio hardware textures (zero CORS on file:// & GH Pages) */",
        "window.PEARL_PART_TEXTURES = " + json.dumps(packed, ensure_ascii=False, separators=(",", ":")) + ";",
        "",
    ]
    OUT_JS_PATH.write_text("\n".join(js_lines), encoding="utf-8")

    # 4. Build visual contact sheet (5 x 7 grid = 35 slots for all 34 unique textures)
    cols, rows = 5, 7
    cell_w, cell_h = 260, 220
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), (226, 232, 240))
    draw = ImageDraw.Draw(sheet)
    for idx, (key, im) in enumerate(sorted(thumb_map.items())[: cols * rows]):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, r * cell_h
        draw.rectangle([x0 + 4, y0 + 4, x0 + cell_w - 4, y0 + cell_h - 4], fill=(248, 250, 252), outline=(148, 163, 184))
        im_fit = im.copy()
        im_fit.thumbnail((cell_w - 24, cell_h - 48), Image.Resampling.LANCZOS)
        px = x0 + (cell_w - im_fit.width) // 2
        py = y0 + 10 + (cell_h - 48 - im_fit.height) // 2
        sheet.paste(im_fit, (px, py), im_fit)
        draw.text((x0 + 12, y0 + cell_h - 28), f"{key} ({im.width}x{im.height})", fill=(15, 23, 42))
    sheet.save(CONTACT_SHEET, format="JPEG", quality=88)

    saving = (1 - total_after / total_before) * 100 if total_before else 0
    print(f"\n[DONE] {len(packed)} 張去背實物貼圖已壓縮打包！（節省 {saving:.1f}% vs 原始 12 張實拍）")
    print(f"  JS 套件: {OUT_JS_PATH.relative_to(ROOT).as_posix()} ({OUT_JS_PATH.stat().st_size:,} B)")
    print(f"  檢視表 : {CONTACT_SHEET.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
