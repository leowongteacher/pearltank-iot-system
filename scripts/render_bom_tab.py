#!/usr/bin/env python3
"""
BOM Purchasing List tab renderer for docs/interactive-wiring-guide.html.

Reads proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx (SSOT) at build
time via openpyxl (data_only=False so un-cached Excel formulas never produce None),
converts every price strictly to HKD using 總覽摘要!$C$4 (1 CNY = 1.09 HKD),
excludes cancelled items and the `Human review` column completely, extracts
order/PO numbers for opt-in privacy toggling, and generates resilient offline
fallback search keywords for every row in case future URLs expire.

IMPORTANT:
  In `盒A_物料清單` column M, openpyxl's `cell.hyperlink.target` contains stale
  shifted hyperlinks from an older row ordering. ALWAYS read `cell.value` ONLY.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

try:
    import openpyxl
except ImportError:  # pragma: no cover
    openpyxl = None


BOM_XLSX_DEFAULT = (
    Path(__file__).resolve().parent.parent
    / "proposal"
    / "attachments"
    / "Pearl_Tank_BOM_Updated_20261225.xlsx"
)
BOM_PUBLIC_SNAPSHOT = (
    Path(__file__).resolve().parent.parent
    / "hardware"
    / "bom_public_snapshot.json"
)


def _clean_text(val: Any) -> str:
    if val is None:
        return ""
    s = str(val).replace("\r\n", "\n").replace("\r", "\n").strip()
    return s


def _to_float(val: Any, default: float = 0.0) -> float:
    if val is None or val == "":
        return default
    if isinstance(val, (int, float)):
        return float(val)
    s = _clean_text(val).replace(",", "").replace("¥", "").replace("HK$", "").replace("$", "")
    try:
        return float(s)
    except ValueError:
        return default


def _normalize_qty(val: Any) -> int | float:
    f = _to_float(val, 1.0)
    if abs(f - round(f)) < 1e-6:
        return int(round(f))
    return round(f, 2)


def _sanitize_spec(spec: str) -> str:
    """Strip inline RMB price snippets from spec strings so the entire tab stays strictly HKD."""
    s = re.sub(r"\s*[¥￥]\s*[\d,.]+", "", spec)
    s = re.sub(r"\s{2,}", " ", s)
    return s.strip()


def _sanitize_notes(notes: str) -> str:
    """Remove order/PO numbers and CNY price tags so HKD view & default privacy stay clean."""
    s = notes
    # Replace Element14 Ref merge phrasing cleanly before stripping Ref numbers
    s = re.sub(r"因未包含於\s*e絡盟首單\s*Ref:\s*\d+", "因未包含於 e絡盟首單", s, flags=re.I)
    s = re.sub(r"報\s*Ref:\s*\d+\s*合併發貨", "報首單編號合併發貨", s, flags=re.I)
    # Remove order/PO numbers so default view hides sensitive identifiers
    s = re.sub(r"Order\s+\d+\s*[｜|]?\s*", "", s, flags=re.I)
    s = re.sub(r"Ref:\s*\d+\s*[·•]\s*PO:\s*\d+\s*[·•]?\s*", "", s, flags=re.I)
    s = re.sub(r"Ref:\s*\d+", "", s, flags=re.I)
    s = re.sub(r"PO:\s*\d+", "", s, flags=re.I)
    # Remove Trade Account order-total duplicates
    s = re.sub(r"Trade Account\s*[·•]\s*訂單合計\s*HK\$[\d,.]+（免運費）", "", s)
    # Replace stray RMB price snippets with neutral phrasing so the tab stays strictly HKD
    s = re.sub(r"（另運\s*[¥￥][\d,.]+\s*=\s*實付\s*[¥￥][\d,.]+）", "（另計內地段運費）", s)
    s = re.sub(r"優惠後\s*[¥￥][\d,.]+（原\s*[¥￥][\d,.]+）", "已享優惠價", s)
    s = re.sub(r"店舖優惠後\s*[¥￥][\d,.]+（原\s*[¥￥][\d,.]+）", "已享店舖優惠", s)
    s = re.sub(r"店铺优惠后\s*[¥￥][\d,.]+（原\s*[¥￥][\d,.]+）", "已享店舖優惠", s)
    s = re.sub(r"平台加補後\s*[¥￥][\d,.]+（原\s*[¥￥][\d,.]+）", "已享平台加補", s)
    s = re.sub(r"平台加補後\s*[¥￥][\d,.]+", "已享平台加補", s)
    s = re.sub(r"滿\d+減\d+實價\s*[¥￥][\d,.]+", "已享滿減優惠", s)
    s = re.sub(r"秒殺價\s*[¥￥][\d,.]+", "已享優惠價", s)
    s = re.sub(r"實付\s*[¥￥][\d,.]+", "已付款", s)
    s = re.sub(r"[¥￥][\d,.]+\s*[×x]\s*\d+\s*=\s*[¥￥][\d,.]+", "", s)
    s = re.sub(r"（省\s*[¥￥][\d,.]+）", "", s)
    s = re.sub(r"省\s*[¥￥][\d,.]+", "", s)
    s = re.sub(r"；\s*已刪\s*50CM\s*重複款", "", s, flags=re.I)
    s = re.sub(r"已刪\s*50CM\s*重複款", "", s, flags=re.I)
    s = re.sub(r"較淘寶[^；。\n]*[¥￥][\d,.]+[^；。\n]*", "", s)
    s = re.sub(r"，\s*單價\s*HK\$[\d,.]+（1\+）", "", s)
    s = re.sub(r"單價\s*HK\$[\d,.]+（[^）]*）", "", s)
    s = re.sub(r"HK\$[\d,.]+（1\+[^）]*）", "", s)
    s = re.sub(r"\s*[¥￥][\d,.]+", "", s)
    s = re.sub(r"=\s*（", "（", s)
    s = re.sub(r"合計\s*，", "，", s)
    s = re.sub(r"【2026-12-\d+\s*(?:實單核實[・·•])?已付款待發貨】", "", s)
    s = re.sub(r"【2026-12-\d+\s*已於\s*e絡盟下單】", "", s)
    s = re.sub(r"【2026-12-\d+\s*購物車實價】", "", s)
    s = re.sub(r"【2026-12-\d+\s*已入購物車】", "", s)
    s = re.sub(r"【2026-12-\d+\s*已入車實價】", "", s)
    s = re.sub(r"【2026-12-\d+\s*已確認實價】", "", s)
    s = re.sub(r"【2026-12-\d+\s*拆分獨立列】", "", s)
    s = re.sub(r"【2026-12-\d+\s*已改數量】", "", s)
    s = re.sub(r"【2026-12-\d+\s*定案：香港購買（紫底標示）】", "", s)
    s = re.sub(r"【2026-12-\d+\s*更新實價＋定案安裝位置】", "", s)
    # Remove any human review mention just in case
    s = re.sub(r"human\s*review", "", s, flags=re.I)
    # Collapse leftover empty punctuation & separators
    s = re.sub(r"（\s*）", "", s)
    s = re.sub(r"，\s*；\s*。", "。", s)
    s = re.sub(r"，\s*；", "；", s)
    s = re.sub(r"；\s*。", "。", s)
    s = re.sub(r"，\s*。", "。", s)
    s = re.sub(r"\s*[｜|]\s*[｜|]+\s*", "｜", s)
    s = re.sub(r"^\s*[｜|·•,，；;。]\s*", "", s)
    s = re.sub(r"\s*[｜|·•,，；;]\s*$", "", s)
    s = re.sub(r"\s+，", "，", s)
    s = re.sub(r"\s+；", "；", s)
    s = re.sub(r"\s{2,}", " ", s)
    return s.strip()


def _infer_shop(channel: str, spec: str, notes: str) -> str:
    if "e絡盟" in notes or "element14" in notes.lower():
        return "e絡盟香港 (element14)"
    if "本地科學儀器商" in channel:
        return "本地科學儀器商"
    if "校內借用" in channel:
        return "學校 IT 室"

    known_shops = [
        "金鑫数码专业店",
        "数码电脑工厂",
        "亚博智能旗舰店",
        "树莓派零售商",
        "深圳鸿顺电子",
        "闪蛇旗舰店",
        "EASY WELL旗舰店",
        "芯世纪",
        "蜘蛛电子企业店",
        "哈吉米电子科技",
        "华北传感器",
        "极客创享",
        "深圳市滕威环保科技",
        "DFRobot官方品牌店",
        "秉晟传感",
        "深圳市极承君瑞科技",
        "明纬科瑞专卖店",
        "深圳led灯带厂家",
        "浙江力讯电子",
        "浙江屹盛电气",
        "家锐低压五金工具店",
        "科田微电子",
        "欣薇电子企业店",
        "risym旗舰店",
        "菱诺家居专营店",
        "亿立高压电气附件",
        "智相连电工旗舰店",
        "邦寨五金",
        "迎欣旗舰店",
        "广东正泰电器销售中心",
        "防水透气工厂",
        "微雪电子waveshare代理店",
        "品牌插座一级分销商",
        "samzhe山泽旗舰店",
        "双鱼水族",
        "光年爪水族企业店",
        "胶水工厂企业店",
        "欣迈仪器科技",
        "京红",
        "旺林塑料有限公司",
        "亿方",
        "恒光",
        "凤凰电力科技",
        "佰瑞特官方旗舰店",
        "温州拓月",
        "圣佰路旗舰店",
        "祈福星文具旗舰店",
        "恒长远电气旗舰店",
        "贝科姆旗舰店",
        "盛鼎汇",
        "3m网威专卖店",
    ]
    haystack = f"{notes} {spec}"
    for shop in known_shops:
        if shop in haystack:
            return shop
    return channel or "淘寶"


def _build_search_keywords(name: str, spec: str, raw_ref: str) -> str:
    """Guarantee a concise, copy-ready fallback search term for every item."""
    m = re.search(r"「([^」]{2,60})」", raw_ref)
    if m:
        return m.group(1).strip()

    # Special crisp keywords for key branded / model parts
    spec_short = re.sub(r"（[^）]*）", " ", spec)
    spec_short = re.sub(r"【[^】]*】", " ", spec_short)
    spec_short = re.sub(r"\s{2,}", " ", spec_short).strip()

    # Strip store prefixes that hurt cross-store searchability
    for prefix in [
        "旺林 ",
        "京红 ",
        "盛鼎汇 ",
        "祈福星文具旗舰店 ",
        "圣佰路旗舰店 ",
        "恒长远电气旗舰店 ",
        "佰瑞特官方旗艦店 ",
        "3m网威专卖店 ",
        "温州拓月 ",
        "双鱼水族 ",
        "光年爪水族企业店 ",
        "胶水工厂企业店 ",
        "欣迈仪器科技 ",
        "科田微电子 ",
        "欣薇电子企业店 ",
        "risym旗舰店 ",
        "华北传感器 ",
        "凤凰电力 ",
        "亿方 ",
        "恒光 ",
        "海翔 ",
        "一佳 ",
        "闪蛇 ",
        "秉晟传感 ",
        "山澤 ",
    ]:
        if spec_short.startswith(prefix):
            spec_short = spec_short[len(prefix):].strip()

    # If the spec mentions a concrete order/model code, prioritize it
    name_clean = re.sub(r"（[^）]*）", "", name).strip()
    if name_clean == "Raspberry Pi 原廠 27W 火牛":
        kw = "Raspberry Pi 27W USB-C PD SC1149"
    elif len(spec_short) >= 4:
        kw = f"{name_clean} {spec_short}" if len(name_clean) <= 14 and name_clean not in spec_short else spec_short
    else:
        kw = name_clean

    kw = re.sub(r"[｜|；;，,。、]+", " ", kw)
    kw = re.sub(r"\s{2,}", " ", kw).strip()
    if len(kw) > 46:
        kw = kw[:46].rsplit(" ", 1)[0].strip() or kw[:46].strip()
    return kw or name_clean or "Pearl Tank 零件"


def _classify_source(channel: str) -> str:
    if "校內借用" in channel:
        return "school"
    if "香港" in channel or "本地" in channel:
        return "hk"
    return "taobao"


def _classify_status(status: str) -> str:
    if "借用" in status:
        return "borrowed"
    if "待補" in status or "待正式" in status or "待報價" in status:
        return "pending"
    return "ordered"


def load_bom_data(xlsx_path: Path | None = None) -> dict[str, Any]:
    path = xlsx_path or BOM_XLSX_DEFAULT
    if not path.is_file():
        if xlsx_path is None and BOM_PUBLIC_SNAPSHOT.is_file():
            return json.loads(BOM_PUBLIC_SNAPSHOT.read_text(encoding="utf-8"))
        raise FileNotFoundError(f"找不到 BOM Excel 檔案：{path}")
    if openpyxl is None:
        raise RuntimeError("缺少 openpyxl，請執行：pip install openpyxl")

    # CRITICAL: data_only=False so formula cells never collapse to None, and NEVER read cell.hyperlink.target!
    wb = openpyxl.load_workbook(path, data_only=False)
    if "總覽摘要" not in wb.sheetnames:
        raise ValueError("BOM Excel 缺少『總覽摘要』工作表")

    ws_sum = wb["總覽摘要"]
    fx_rate = _to_float(ws_sum["C4"].value, 1.09)
    threshold_hkd = _to_float(ws_sum["E4"].value, 5000.0)
    shipping_label = _clean_text(ws_sum["B24"].value) or "跨境集運費及雜項"
    shipping_hkd = round(_to_float(ws_sum["D24"].value, 250.0), 2)

    title_text = _clean_text(ws_sum["A1"].value)
    m_date = re.search(r"(20\d{2}-\d{2}-\d{2})", title_text)
    snapshot_date = m_date.group(1) if m_date else "2026-12-29"

    items: list[dict[str, Any]] = []
    sheet_defs = [
        ("盒A_物料清單", "盒 A", "boxA"),
        ("盒B_物料清單", "盒 B", "boxB"),
    ]

    for sheet_name, box_label, box_key in sheet_defs:
        if sheet_name not in wb.sheetnames:
            raise ValueError(f"BOM Excel 缺少『{sheet_name}』工作表")
        ws = wb[sheet_name]

        for r in range(5, ws.max_row + 1):
            item_id = _clean_text(ws.cell(r, 1).value)
            if not item_id or item_id == "合計":
                break

            category = _clean_text(ws.cell(r, 2).value)
            name = _clean_text(ws.cell(r, 3).value)
            spec = _clean_text(ws.cell(r, 4).value)
            channel = _clean_text(ws.cell(r, 5).value)
            qty = _normalize_qty(ws.cell(r, 6).value)
            unit = _clean_text(ws.cell(r, 7).value)
            unit_cny = _to_float(ws.cell(r, 8).value, 0.0)
            # DO NOT read col 9/10 cached formula values (can be None), DO NOT read col 14 (Human review)!
            status = _clean_text(ws.cell(r, 11).value)
            raw_notes = _clean_text(ws.cell(r, 12).value)
            raw_ref = _clean_text(ws.cell(r, 13).value)  # Strictly .value text only!

            # Exclude cancelled items completely
            if status == "已取消" or channel == "已取消" or name.startswith("（已取消）"):
                continue

            # Exact formula match with Excel: ROUND(qty * unit_cny * fx_rate, 2)
            unit_hkd = round(unit_cny * fx_rate, 2)
            subtotal_hkd = round(float(qty) * unit_cny * fx_rate, 2)

            if raw_ref.startswith(("http://", "https://")):
                url = raw_ref
                link_status = "url"
            else:
                url = ""
                link_status = "search_only"

            spec_clean = _sanitize_spec(spec)
            notes_clean = _sanitize_notes(raw_notes)
            shop = _infer_shop(channel, spec, raw_notes)
            search_keywords = _build_search_keywords(name, spec_clean, raw_ref)
            source_group = _classify_source(channel)
            status_group = _classify_status(status)

            items.append({
                "id": item_id,
                "box": box_label,
                "box_key": box_key,
                "category": category,
                "name": name,
                "spec": spec_clean,
                "channel": channel,
                "source_group": source_group,
                "shop": shop,
                "qty": qty,
                "unit": unit,
                "unit_hkd": unit_hkd,
                "subtotal_hkd": subtotal_hkd,
                "status": status,
                "status_group": status_group,
                "notes": notes_clean,
                "url": url,
                "link_status": link_status,
                "search_keywords": search_keywords,
            })

    box_a_items = [x for x in items if x["box_key"] == "boxA"]
    box_b_items = [x for x in items if x["box_key"] == "boxB"]
    box_a_hkd = round(sum(x["subtotal_hkd"] for x in box_a_items), 2)
    box_b_hkd = round(sum(x["subtotal_hkd"] for x in box_b_items), 2)
    items_hkd = round(box_a_hkd + box_b_hkd, 2)
    grand_total_hkd = round(items_hkd + shipping_hkd, 2)
    remaining_hkd = round(threshold_hkd - grand_total_hkd, 2)

    payload = {
        "snapshot_date": snapshot_date,
        "source_file": "Pearl_Tank_BOM (public sanitized snapshot)",
        "fx_rate": fx_rate,
        "threshold_hkd": threshold_hkd,
        "shipping_label": shipping_label,
        "shipping_hkd": shipping_hkd,
        "summary": {
            "total_count": len(items),
            "box_a_count": len(box_a_items),
            "box_b_count": len(box_b_items),
            "box_a_hkd": box_a_hkd,
            "box_b_hkd": box_b_hkd,
            "items_hkd": items_hkd,
            "shipping_hkd": shipping_hkd,
            "grand_total_hkd": grand_total_hkd,
            "remaining_hkd": remaining_hkd,
            "ordered_count": sum(1 for x in items if x["status_group"] == "ordered"),
            "pending_count": sum(1 for x in items if x["status_group"] == "pending"),
            "borrowed_count": sum(1 for x in items if x["status_group"] == "borrowed"),
            "hk_count": sum(1 for x in items if x["source_group"] == "hk"),
            "taobao_count": sum(1 for x in items if x["source_group"] == "taobao"),
            "url_count": sum(1 for x in items if x["link_status"] == "url"),
        },
        "items": items,
    }
    if xlsx_path is None:
        BOM_PUBLIC_SNAPSHOT.parent.mkdir(parents=True, exist_ok=True)
        BOM_PUBLIC_SNAPSHOT.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return payload


BOM_TAB_CSS = """
  /* ---- Tab 0: Purchasing List (BOM) ---- */
  .workspace.tab-bom {
    grid-template-columns: 1fr !important;
  }
  .workspace.tab-bom .side-panel {
    display: none !important;
  }
  .bom-stage {
    display: none;
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    padding: 16px 20px 28px;
    background: #f8fafc;
    scrollbar-width: thin;
    scrollbar-color: #cbd5e1 transparent;
  }
  .bom-stage.active {
    display: block;
  }
  .bom-kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 12px;
  }
  @media (max-width: 1120px) {
    .bom-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .bom-stage { padding: 12px 14px 22px; }
  }
  @media (max-width: 640px) {
    .bom-stage { padding: 10px 10px 20px; }
    .bom-kpi-grid { grid-template-columns: 1fr; gap: 8px; }
    .bom-kpi-card { padding: 10px 12px; border-radius: 10px; }
    .bom-kpi-val { font-size: 19px; }
    .bom-banner { padding: 8px 10px; font-size: 11px; }
    .bom-toolbar { padding: 9px 10px; gap: 7px; border-radius: 10px; }
    .bom-search { min-width: 0; width: 100%; flex: 1 1 100%; font-size: 14px; }
    .bom-filter-group {
      flex-wrap: nowrap;
      overflow-x: auto;
      max-width: 100%;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
      padding-bottom: 2px;
    }
    .bom-filter-group::-webkit-scrollbar { display: none; }
    .bom-filter-label { flex: 0 0 auto; white-space: nowrap; }
    .bom-pill-btn { flex: 0 0 auto; white-space: nowrap; min-height: 30px; }
    .bom-meta-bar { font-size: 10.8px; }
    .bom-table-wrap { border-radius: 10px; }
  }
  .bom-kpi-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-top: 3px solid #cbd5e1;
    border-radius: 12px;
    padding: 12px 15px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04), 0 6px 18px rgba(15, 23, 42, 0.04);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }
  .bom-kpi-card.highlight {
    border-color: #99f6e4;
    border-top: 3px solid #0f766e;
    background: linear-gradient(145deg, #f0fdfa 0%, #ffffff 65%);
  }
  .bom-kpi-card.accent-blue { border-top-color: #2563eb; }
  .bom-kpi-card.accent-emerald { border-top-color: #059669; }
  .bom-kpi-card.accent-slate { border-top-color: #475569; }
  .bom-kpi-label {
    font-size: 11.2px;
    font-weight: 700;
    color: #475569;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
  }
  .bom-kpi-pill {
    font-family: var(--font-mono);
    font-size: 10px;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 999px;
    background: #f1f5f9;
    color: #334155;
  }
  .bom-kpi-val {
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
    font-size: 22px;
    font-weight: 800;
    color: #0f172a;
    margin-top: 5px;
    letter-spacing: -0.02em;
  }
  .bom-kpi-split {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    margin-top: 6px;
  }
  .bom-kpi-mini {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 5px 8px;
  }
  .bom-kpi-mini span { display: block; font-size: 10px; color: #64748b; font-weight: 600; }
  .bom-kpi-mini strong { font-family: var(--font-mono); font-size: 13.5px; color: #0f172a; }
  .bom-kpi-sub {
    font-size: 11px;
    color: #64748b;
    margin-top: 5px;
  }
  .bom-meter {
    height: 7px;
    background: #e2e8f0;
    border-radius: 999px;
    overflow: hidden;
    margin-top: 7px;
  }
  .bom-meter > div {
    height: 100%;
    background: linear-gradient(90deg, #0f766e, #16a34a);
    border-radius: 999px;
    transition: width 0.25s ease;
  }
  .bom-meter > div.over {
    background: linear-gradient(90deg, #d97706, #dc2626);
  }
  .bom-banner {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 8px 14px;
    margin-bottom: 12px;
    background: #f0f9ff;
    border: 1px solid #bae6fd;
    border-radius: 10px;
    font-size: 11.4px;
    color: #0c4a6e;
  }
  .bom-toolbar {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 11px 14px;
    margin-bottom: 10px;
    display: flex;
    flex-direction: column;
    gap: 9px;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
  }
  .bom-toolbar-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .bom-search {
    flex: 1 1 280px;
    min-width: 220px;
    padding: 7px 12px;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    font-size: 12.2px;
    font-family: var(--font-body);
    outline: none;
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
  }
  .bom-search:focus {
    border-color: var(--accent);
    box-shadow: 0 0 0 3px rgba(15, 118, 110, 0.12);
  }
  .bom-filter-group {
    display: inline-flex;
    flex-wrap: wrap;
    gap: 4px;
    align-items: center;
  }
  .bom-filter-label {
    font-size: 11px;
    font-weight: 700;
    color: #475569;
    margin-right: 3px;
  }
  .bom-pill-btn {
    padding: 4px 10px;
    font-size: 11.2px;
    font-weight: 500;
    border-radius: 999px;
    border: 1px solid #cbd5e1;
    background: #ffffff;
    color: #334155;
    cursor: pointer;
    font-family: var(--font-body);
    transition: all 0.14s ease;
  }
  .bom-pill-btn:hover { border-color: var(--accent); background: #f0fdfa; color: var(--accent); }
  .bom-pill-btn.active {
    background: var(--accent);
    border-color: var(--accent);
    color: #ffffff;
    font-weight: 700;
  }
  .bom-meta-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 11.6px;
    color: #475569;
    padding: 2px 4px 8px;
  }
  .bom-table-wrap {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    overflow-x: visible;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04), 0 8px 20px rgba(15, 23, 42, 0.04);
  }
  @media (max-width: 1360px) and (min-width: 769px) {
    .bom-table-wrap { overflow-x: auto; -webkit-overflow-scrolling: touch; }
    table.bom-table { min-width: 1200px; }
  }
  @media (max-width: 768px) {
    .bom-table-wrap {
      background: transparent;
      border: none;
      box-shadow: none;
      overflow-x: visible;
    }
    table.bom-table,
    table.bom-table tbody,
    table.bom-table tfoot {
      display: block;
      width: 100%;
      min-width: 0;
    }
    table.bom-table thead { display: none; }
    table.bom-table tbody tr {
      display: grid;
      grid-template-columns: auto auto auto 1fr;
      grid-template-areas:
        "cb id box status"
        "name name name name"
        "spec spec spec spec"
        "shop shop qty total"
        "act act act act";
      gap: 6px 8px;
      align-items: center;
      background: #ffffff !important;
      border: 1px solid #cbd5e1;
      border-radius: 10px;
      padding: 10px 12px;
      margin-bottom: 9px;
      box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
    }
    table.bom-table tbody tr.bom-row-hk {
      background: #f0f9ff !important;
      border-left: 4px solid #0284c7;
    }
    table.bom-table tbody tr.bom-row-hk td:first-child { box-shadow: none; }
    table.bom-table tbody tr td {
      display: block;
      border: none;
      padding: 0;
      text-align: left !important;
      white-space: normal;
      min-width: 0;
    }
    table.bom-table tbody td:nth-child(1) { grid-area: cb; }
    table.bom-table tbody td:nth-child(2) { grid-area: id; }
    table.bom-table tbody td:nth-child(3) { grid-area: box; }
    table.bom-table tbody td:nth-child(4) { grid-area: name; padding-top: 2px; }
    table.bom-table tbody td:nth-child(5) { grid-area: spec; }
    table.bom-table tbody td:nth-child(6) { grid-area: shop; }
    table.bom-table tbody td:nth-child(7) { grid-area: qty; text-align: right !important; font-size: 11px; color: #475569; }
    table.bom-table tbody td:nth-child(8) { display: none; }
    table.bom-table tbody td:nth-child(9) { grid-area: total; text-align: right !important; font-size: 13px; color: #0f172a; }
    table.bom-table tbody td:nth-child(10) { grid-area: status; justify-self: end; }
    table.bom-table tbody td:nth-child(11) {
      grid-area: act;
      padding-top: 6px;
      border-top: 1px dashed #e2e8f0;
    }
    .bom-actions-cell {
      flex-direction: row;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }
    .bom-kw-preview { flex: 1 1 100%; }
    table.bom-table tfoot tr {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 4px 10px;
      background: #f1f5f9;
      border: 1px solid #cbd5e1;
      border-radius: 9px;
      padding: 8px 12px;
      margin-bottom: 6px;
    }
    table.bom-table tfoot tr.bom-grand-row {
      background: #0f172a;
      color: #f8fafc;
      border-color: #0f766e;
    }
    table.bom-table tfoot td {
      display: inline-block;
      border: none;
      padding: 0;
      background: transparent !important;
      text-align: left !important;
      border-radius: 0 !important;
    }
    table.bom-table tfoot td.num { margin-left: auto; font-size: 13.5px; }
    table.bom-table tfoot td:last-child { flex: 1 1 100%; font-size: 10.5px; opacity: 0.85; }
    .bom-empty { display: block; width: 100%; text-align: center !important; padding: 20px 10px !important; }
  }
  table.bom-table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    font-size: 11.6px;
    line-height: 1.48;
    table-layout: fixed;
  }
  table.bom-table thead th {
    position: sticky;
    top: -16px;
    z-index: 4;
    background: #0f172a;
    color: #f8fafc;
    font-weight: 700;
    font-size: 11.2px;
    letter-spacing: 0.02em;
    padding: 10px 8px;
    text-align: left;
    border-bottom: 2px solid #0f766e;
    white-space: nowrap;
  }
  table.bom-table thead th:first-child { border-top-left-radius: 11px; }
  table.bom-table thead th:last-child { border-top-right-radius: 11px; }
  table.bom-table th.num,
  table.bom-table td.num {
    text-align: right;
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  table.bom-table th.ctr,
  table.bom-table td.ctr {
    text-align: center;
  }
  table.bom-table tbody tr {
    transition: background 0.12s ease;
  }
  table.bom-table tbody tr td {
    border-bottom: 1px solid #eef2f6;
  }
  table.bom-table tbody tr:nth-child(even) {
    background: #fafbfc;
  }
  table.bom-table tbody tr:hover {
    background: #f0fdfa;
  }
  table.bom-table tbody tr.bom-row-hk {
    background: #f0f9ff;
  }
  table.bom-table tbody tr.bom-row-hk td:first-child {
    box-shadow: inset 3px 0 0 #0284c7;
  }
  table.bom-table tbody tr.bom-row-hk:hover {
    background: #e0f2fe;
  }
  table.bom-table tbody tr.bom-row-received {
    opacity: 0.62;
  }
  table.bom-table tbody tr.bom-row-received .bom-name {
    text-decoration: line-through;
  }
  table.bom-table td {
    padding: 9px 8px;
    vertical-align: top;
    word-break: break-word;
  }
  table.bom-table tfoot td {
    background: #f1f5f9;
    border-top: 2px solid #cbd5e1;
    font-weight: 700;
    padding: 9px 8px;
    color: #0f172a;
  }
  table.bom-table tfoot tr.bom-grand-row td {
    background: #0f172a;
    color: #f8fafc;
    border-top: 2px solid #0f766e;
    font-size: 12.4px;
  }
  table.bom-table tfoot tr.bom-grand-row td:first-child { border-bottom-left-radius: 11px; }
  table.bom-table tfoot tr.bom-grand-row td:last-child { border-bottom-right-radius: 11px; }
  .bom-id-pill {
    display: inline-block;
    font-family: var(--font-mono);
    font-weight: 800;
    font-size: 10.8px;
    padding: 2px 7px;
    border-radius: 6px;
    background: #e2e8f0;
    color: #0f172a;
  }
  .bom-box-tag {
    display: inline-block;
    font-size: 10.2px;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 999px;
  }
  .bom-box-tag.boxA { background: #dbeafe; color: #1e40af; }
  .bom-box-tag.boxB { background: #ccfbf1; color: #115e59; }
  .bom-name {
    font-weight: 700;
    color: #0f172a;
    font-size: 12px;
  }
  .bom-cat {
    font-size: 10.2px;
    color: #64748b;
    margin-top: 2px;
  }
  .bom-spec {
    color: #1e293b;
    font-size: 11.4px;
    font-weight: 500;
  }
  .bom-notes {
    color: #64748b;
    font-size: 10.5px;
    margin-top: 4px;
    line-height: 1.42;
  }
  .bom-note-details {
    margin-top: 4px;
    font-size: 10.5px;
    color: #475569;
  }
  .bom-note-details summary {
    cursor: pointer;
    color: #0f766e;
    font-weight: 600;
    list-style: none;
    display: block;
    padding: 1px 0;
    line-height: 1.42;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .bom-note-details summary::-webkit-details-marker { display: none; }
  .bom-note-details summary::before {
    content: "▸";
    display: inline-block;
    font-size: 10px;
    margin-right: 4px;
    transition: transform 0.15s ease;
  }
  .bom-note-details[open] summary::before {
    transform: rotate(90deg);
  }
  .bom-note-preview {
    color: #64748b;
    font-weight: 400;
    margin-left: 2px;
  }
  .bom-note-details[open] .bom-note-preview {
    display: none;
  }
  .bom-note-full {
    margin-top: 4px;
    padding: 6px 8px;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    color: #334155;
    line-height: 1.45;
  }
  .bom-shop {
    font-weight: 600;
    color: #0f172a;
    font-size: 10.8px;
  }
  .bom-ch-tag {
    display: inline-block;
    margin-top: 2px;
    font-size: 9.8px;
    padding: 1px 5px;
    border-radius: 4px;
    background: #e2e8f0;
    color: #334155;
  }
  .bom-ch-tag.hk { background: #bae6fd; color: #0c4a6e; }
  .bom-ch-tag.school { background: #e9d5ff; color: #581c87; }
  .bom-status-badge {
    display: inline-block;
    font-size: 10px;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 999px;
    white-space: nowrap;
  }
  .bom-status-badge.ordered { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
  .bom-status-badge.pending { background: #fef3c7; color: #92400e; border: 1px solid #fcd34d; }
  .bom-status-badge.borrowed { background: #f3e8ff; color: #6b21a8; border: 1px solid #d8b4fe; }
  .bom-actions-cell {
    display: flex;
    flex-direction: column;
    gap: 4px;
    align-items: flex-start;
  }
  .bom-link {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 3px 7px;
    border-radius: 6px;
    background: #0f6b7a;
    color: #ffffff !important;
    text-decoration: none;
    font-size: 10.4px;
    font-weight: 600;
    white-space: nowrap;
  }
  .bom-link:hover {
    background: #0c5460;
  }
  .bom-search-only-tag {
    display: inline-block;
    font-size: 9.8px;
    color: #64748b;
    background: #f1f5f9;
    border: 1px dashed #cbd5e1;
    border-radius: 5px;
    padding: 2px 6px;
  }
  .bom-copy-btn {
    padding: 3px 7px;
    border-radius: 6px;
    border: 1px solid #cbd5e1;
    background: #ffffff;
    color: #0f172a;
    font-size: 10.2px;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
    font-family: var(--font-body);
  }
  .bom-copy-btn:hover {
    border-color: #0f6b7a;
    background: #f0fdfa;
  }
  .bom-copy-btn.copied {
    background: #dcfce7;
    border-color: #16a34a;
    color: #166534;
  }
  .bom-kw-preview {
    font-size: 9.6px;
    color: #64748b;
    line-height: 1.3;
  }
  .bom-empty {
    text-align: center;
    padding: 28px 16px;
    color: #64748b;
    font-size: 12.5px;
  }
"""


BOM_TAB_HTML = """    <div class="bom-stage" id="stageBom">
      <div class="bom-kpi-grid" id="bomKpiGrid"></div>

      <div class="bom-banner">
        <div>
          <strong>全港幣（HK$）採購快照</strong> · 已完成公開去敏（不含訂單編號與已取消項；淘寶項按 <code>1 CNY = <span id="bomFxRate">1.09</span> HKD</code> 折算）。
        </div>
        <div>
          <strong>防連結失效提示：</strong>參考連結為採購當日快照，若日後商品下架或變更，可按「<strong>📋 複製搜尋詞</strong>」重找同規格替代品。
        </div>
      </div>

      <div class="bom-toolbar">
        <div class="bom-toolbar-row">
          <input type="text" class="bom-search" id="bomSearchInput" placeholder="搜尋項次、名稱、型號、店家、渠道或備用搜尋詞（例：B14、ESP32、e絡盟、明緯）">
          <div class="btn-group">
            <button type="button" id="bomResetFilters">重置篩選</button>
            <button type="button" id="bomBtnExport">⬇ 匯出收貨進度</button>
            <button type="button" id="bomBtnImport">⬆ 匯入收貨進度</button>
            <button type="button" id="bomBtnResetRecv">重設勾選</button>
            <input type="file" id="bomImportFile" accept=".json,application/json" style="display:none">
          </div>
        </div>
        <div class="bom-toolbar-row" style="justify-content:flex-start;gap:14px">
          <div class="bom-filter-group" id="bomBoxFilters">
            <span class="bom-filter-label">盒別：</span>
            <button type="button" class="bom-pill-btn active" data-box="all">全部</button>
            <button type="button" class="bom-pill-btn" data-box="boxA">盒 A</button>
            <button type="button" class="bom-pill-btn" data-box="boxB">盒 B</button>
          </div>
          <div class="bom-filter-group" id="bomSourceFilters">
            <span class="bom-filter-label">渠道：</span>
            <button type="button" class="bom-pill-btn active" data-src="all">全部</button>
            <button type="button" class="bom-pill-btn" data-src="hk">香港代理／本地</button>
            <button type="button" class="bom-pill-btn" data-src="taobao">淘寶</button>
            <button type="button" class="bom-pill-btn" data-src="school">校內借用</button>
          </div>
          <div class="bom-filter-group" id="bomStatusFilters">
            <span class="bom-filter-label">狀態：</span>
            <button type="button" class="bom-pill-btn active" data-st="all">全部</button>
            <button type="button" class="bom-pill-btn" data-st="ordered">已付款／已下單</button>
            <button type="button" class="bom-pill-btn" data-st="pending">待補單／待報價</button>
            <button type="button" class="bom-pill-btn" data-st="unreceived">未收貨</button>
            <button type="button" class="bom-pill-btn" data-st="received">已收貨</button>
          </div>
        </div>
      </div>

      <div class="bom-meta-bar">
        <span id="bomFilterSummary">載入中...</span>
        <span id="bomRecvSummary" style="font-family:var(--font-mono);font-weight:700;color:#0f6b7a">到貨進度：0 / 0</span>
      </div>

      <div class="bom-table-wrap" id="bomTableWrap">
        <table class="bom-table">
          <thead>
            <tr>
              <th class="ctr" style="width:42px">收貨</th>
              <th style="width:58px">項次</th>
              <th class="ctr" style="width:54px">盒別</th>
              <th style="width:168px">名稱／分類</th>
              <th style="width:27%">型號規格與合規備註</th>
              <th style="width:138px">店家／採購渠道</th>
              <th class="ctr" style="width:66px">數量</th>
              <th class="num" style="width:88px">單價 (HK$)</th>
              <th class="num" style="width:94px">小計 (HK$)</th>
              <th style="width:118px">狀態</th>
              <th style="width:148px">購買連結／防失效搜尋</th>
            </tr>
          </thead>
          <tbody id="bomTableBody"></tbody>
          <tfoot id="bomTableFoot"></tfoot>
        </table>
      </div>
    </div>
"""


BOM_TAB_JS = """
const BOM_STORAGE_KEY = "pearl_tank_bom_received_v1";
let bomBoxFilter = "all";
let bomSourceFilter = "all";
let bomStatusFilter = "all";
let bomReceivedMap = {};
let bomEventsBound = false;

try {
  const savedBom = localStorage.getItem(BOM_STORAGE_KEY);
  if (savedBom) bomReceivedMap = JSON.parse(savedBom) || {};
} catch (_) {}

function saveBomReceived() {
  try { localStorage.setItem(BOM_STORAGE_KEY, JSON.stringify(bomReceivedMap)); } catch (_) {}
}

function fmtHkd(v) {
  const n = Number(v);
  if (!Number.isFinite(n)) return "HK$0.00";
  return "HK$" + n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function copyBomKeywords(text, btn) {
  const done = () => {
    if (!btn) return;
    const orig = btn.dataset.origLabel || "📋 複製搜尋詞";
    btn.dataset.origLabel = orig;
    btn.textContent = "✓ 已複製";
    btn.classList.add("copied");
    setTimeout(() => {
      btn.textContent = orig;
      btn.classList.remove("copied");
    }, 1500);
  };
  const fallback = () => {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.left = "-9999px";
    ta.style.top = "0";
    document.body.appendChild(ta);
    ta.focus();
    ta.select();
    try { document.execCommand("copy"); } catch (_) {}
    document.body.removeChild(ta);
    done();
  };
  if (navigator.clipboard && typeof navigator.clipboard.writeText === "function" && window.isSecureContext) {
    navigator.clipboard.writeText(text).then(done).catch(fallback);
  } else {
    fallback();
  }
}

function getFilteredBomItems() {
  const bom = DATA.bom || { items: [] };
  const qEl = document.getElementById("bomSearchInput");
  const q = qEl ? qEl.value.trim().toLowerCase() : "";
  return (bom.items || []).filter(item => {
    if (bomBoxFilter !== "all" && item.box_key !== bomBoxFilter) return false;
    if (bomSourceFilter !== "all" && item.source_group !== bomSourceFilter) return false;
    if (bomStatusFilter === "ordered" && item.status_group !== "ordered") return false;
    if (bomStatusFilter === "pending" && item.status_group !== "pending") return false;
    if (bomStatusFilter === "received" && !bomReceivedMap[item.id]) return false;
    if (bomStatusFilter === "unreceived" && bomReceivedMap[item.id]) return false;
    if (!q) return true;
    const hay = [
      item.id, item.box, item.category, item.name, item.spec,
      item.shop, item.channel, item.status, item.notes, item.search_keywords
    ].join(" ").toLowerCase();
    return hay.includes(q);
  });
}

function renderBomKpis() {
  const grid = document.getElementById("bomKpiGrid");
  const bom = DATA.bom;
  if (!grid || !bom) return;
  const s = bom.summary;
  const fxEl = document.getElementById("bomFxRate");
  if (fxEl) fxEl.textContent = Number(bom.fx_rate).toFixed(2);
  const pct = bom.threshold_hkd > 0 ? Math.min(100, (s.grand_total_hkd / bom.threshold_hkd) * 100) : 0;
  const over = s.grand_total_hkd > bom.threshold_hkd;
  const recvCnt = (bom.items || []).filter(x => bomReceivedMap[x.id]).length;
  const recvPct = s.total_count > 0 ? Math.round((recvCnt / s.total_count) * 100) : 0;
  const remText = over
    ? `已超標 ${fmtHkd(Math.abs(s.remaining_hkd))}（須兩間報價）`
    : `距離 ${fmtHkd(bom.threshold_hkd)} 餘 ${fmtHkd(s.remaining_hkd)}`;

  grid.innerHTML = `
    <div class="bom-kpi-card highlight">
      <div class="bom-kpi-label"><span>全計劃預算（含集運預留）</span><span class="bom-kpi-pill">${esc(bom.snapshot_date)}</span></div>
      <div class="bom-kpi-val">${fmtHkd(s.grand_total_hkd)}</div>
      <div class="bom-kpi-sub">物料 ${fmtHkd(s.items_hkd)} ＋ 集運預留 ${fmtHkd(s.shipping_hkd)}</div>
      <div class="bom-meter"><div class="${over ? "over" : ""}" style="width:${pct.toFixed(1)}%"></div></div>
      <div class="bom-kpi-sub" style="font-weight:700;color:${over ? "#b91c1c" : "#0f766e"}">${remText}（${pct.toFixed(1)}%）</div>
    </div>
    <div class="bom-kpi-card accent-blue">
      <div class="bom-kpi-label"><span>盒 A／盒 B 物料分項</span><span class="bom-kpi-pill">共 ${s.total_count} 項</span></div>
      <div class="bom-kpi-split">
        <div class="bom-kpi-mini"><span>盒 A（${s.box_a_count} 項）</span><strong>${fmtHkd(s.box_a_hkd)}</strong></div>
        <div class="bom-kpi-mini"><span>盒 B（${s.box_b_count} 項）</span><strong>${fmtHkd(s.box_b_hkd)}</strong></div>
      </div>
      <div class="bom-kpi-sub">不含集運預留及已取消項目</div>
    </div>
    <div class="bom-kpi-card accent-emerald">
      <div class="bom-kpi-label"><span>採購進度（已確認有效項）</span><span class="bom-kpi-pill">HK ${s.hk_count} · 淘寶 ${s.taobao_count}</span></div>
      <div class="bom-kpi-val">${s.ordered_count} <span style="font-size:13px;color:#64748b;font-weight:600">/ ${s.total_count} 已下單／付款</span></div>
      <div class="bom-kpi-sub">待補單／待報價：<strong style="color:${s.pending_count ? "#b45309" : "#166534"}">${s.pending_count}</strong> 項 · 校內借用：${s.borrowed_count} 項</div>
    </div>
    <div class="bom-kpi-card accent-slate">
      <div class="bom-kpi-label"><span>本機到貨勾選進度</span><span class="bom-kpi-pill">${recvPct}%</span></div>
      <div class="bom-kpi-val">${recvCnt} <span style="font-size:13px;color:#64748b;font-weight:600">/ ${s.total_count} 已收貨</span></div>
      <div class="bom-meter"><div style="width:${recvPct}%"></div></div>
      <div class="bom-kpi-sub">自動存於瀏覽器 · 支援 JSON 匯出匯入</div>
    </div>
  `;
}

function renderBomTab() {
  const bom = DATA.bom;
  if (!bom) return;
  bindBomEventsOnce();
  renderBomKpis();

  const items = getFilteredBomItems();
  const tbody = document.getElementById("bomTableBody");
  const tfoot = document.getElementById("bomTableFoot");
  const filtSum = document.getElementById("bomFilterSummary");
  const recvSum = document.getElementById("bomRecvSummary");
  if (!tbody || !tfoot) return;

  const filteredHkd = items.reduce((acc, x) => acc + Number(x.subtotal_hkd || 0), 0);
  const allRecv = (bom.items || []).filter(x => bomReceivedMap[x.id]).length;
  if (filtSum) {
    filtSum.textContent = `顯示 ${items.length} / ${bom.items.length} 項有效物料 · 篩選小計：${fmtHkd(filteredHkd)}（不含集運預留）`;
  }
  if (recvSum) {
    recvSum.textContent = `到貨進度：${allRecv} / ${bom.items.length}`;
  }

  if (items.length === 0) {
    tbody.innerHTML = `<tr><td colspan="11" class="bom-empty">沒有符合目前搜尋／篩選條件的物料，請按「重置篩選」。</td></tr>`;
  } else {
    tbody.innerHTML = items.map(item => {
      const checked = Boolean(bomReceivedMap[item.id]);
      const rowCls = [
        item.source_group === "hk" ? "bom-row-hk" : "",
        checked ? "bom-row-received" : ""
      ].filter(Boolean).join(" ");
      const chCls = item.source_group === "hk" ? "hk" : (item.source_group === "school" ? "school" : "");
      let notesHtml = "";
      if (item.notes) {
        if (item.notes.length > 64) {
          const preview = item.notes.slice(0, 48).replace(/[，、；;｜|\\s]+$/, "") + "…";
          notesHtml = `<details class="bom-note-details"><summary>備註詳情<span class="bom-note-preview">：${esc(preview)}</span></summary><div class="bom-note-full">${esc(item.notes)}</div></details>`;
        } else {
          notesHtml = `<div class="bom-notes">${esc(item.notes)}</div>`;
        }
      }
      const linkHtml = item.url
        ? `<a href="${esc(item.url)}" target="_blank" rel="noopener noreferrer" class="bom-link">🔗 參考連結</a>`
        : `<span class="bom-search-only-tag">僅關鍵字搜尋</span>`;
      return `
        <tr class="${rowCls}" data-bom-id="${esc(item.id)}">
          <td class="ctr"><input type="checkbox" class="bom-recv-cb" data-id="${esc(item.id)}" ${checked ? "checked" : ""} aria-label="標記 ${esc(item.id)} 已收貨"></td>
          <td><span class="bom-id-pill">${esc(item.id)}</span></td>
          <td class="ctr"><span class="bom-box-tag ${esc(item.box_key)}">${esc(item.box)}</span></td>
          <td>
            <div class="bom-name">${esc(item.name)}</div>
            <div class="bom-cat">${esc(item.category)}</div>
          </td>
          <td>
            <div class="bom-spec">${esc(item.spec)}</div>
            ${notesHtml}
          </td>
          <td>
            <div class="bom-shop">${esc(item.shop)}</div>
            <span class="bom-ch-tag ${chCls}">${esc(item.channel)}</span>
          </td>
          <td class="ctr" style="white-space:nowrap">${esc(item.qty)} ${esc(item.unit)}</td>
          <td class="num">${fmtHkd(item.unit_hkd)}</td>
          <td class="num" style="font-weight:700">${fmtHkd(item.subtotal_hkd)}</td>
          <td>
            <span class="bom-status-badge ${esc(item.status_group)}">${esc(item.status)}</span>
          </td>
          <td>
            <div class="bom-actions-cell">
              ${linkHtml}
              <button type="button" class="bom-copy-btn" data-kw="${esc(item.search_keywords)}">📋 複製搜尋詞</button>
              <div class="bom-kw-preview" title="${esc(item.search_keywords)}">${esc(item.search_keywords)}</div>
            </div>
          </td>
        </tr>
      `;
    }).join("");
  }

  const s = bom.summary;
  tfoot.innerHTML = `
    <tr>
      <td colspan="8" style="text-align:right">目前篩選物料小計（${items.length} 項，不含集運）</td>
      <td class="num">${fmtHkd(filteredHkd)}</td>
      <td colspan="2" style="font-size:10.5px;color:#475569;font-weight:600">全表物料：${fmtHkd(s.items_hkd)}</td>
    </tr>
    <tr>
      <td colspan="8" style="text-align:right">${esc(bom.shipping_label)}</td>
      <td class="num">${fmtHkd(s.shipping_hkd)}</td>
      <td colspan="2" style="font-size:10.5px;color:#475569;font-weight:600">全港幣計價（1 CNY = ${Number(bom.fx_rate).toFixed(2)} HKD）</td>
    </tr>
    <tr class="bom-grand-row">
      <td colspan="8" style="text-align:right">全計劃總預算（盒 A ＋ 盒 B ＋ 集運預留）</td>
      <td class="num">${fmtHkd(s.grand_total_hkd)}</td>
      <td colspan="2" style="font-size:10.6px">${s.grand_total_hkd <= bom.threshold_hkd ? `未超 HK$${bom.threshold_hkd.toLocaleString("en-US")}（餘 ${fmtHkd(s.remaining_hkd)}）` : `已超門檻 ${fmtHkd(Math.abs(s.remaining_hkd))}`}</td>
    </tr>
  `;

  tbody.querySelectorAll(".bom-recv-cb").forEach(cb => {
    cb.addEventListener("change", () => {
      const id = cb.dataset.id;
      if (cb.checked) bomReceivedMap[id] = true;
      else delete bomReceivedMap[id];
      saveBomReceived();
      renderBomTab();
    });
  });

  tbody.querySelectorAll(".bom-copy-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      copyBomKeywords(btn.dataset.kw || "", btn);
    });
  });

  window.__PEARL_BOM_DEBUG__ = {
    totalItems: (bom.items || []).length,
    renderedRows: items.length,
    publicSanitized: true,
    grandTotalHkd: s.grand_total_hkd,
    receivedCount: allRecv,
  };
}

function bindBomEventsOnce() {
  if (bomEventsBound) return;
  bomEventsBound = true;

  const sInput = document.getElementById("bomSearchInput");
  if (sInput) sInput.addEventListener("input", renderBomTab);

  const wirePillGroup = (containerId, attr, setter) => {
    const box = document.getElementById(containerId);
    if (!box) return;
    box.querySelectorAll(".bom-pill-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        box.querySelectorAll(".bom-pill-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        setter(btn.getAttribute(attr) || "all");
        renderBomTab();
      });
    });
  };
  wirePillGroup("bomBoxFilters", "data-box", v => { bomBoxFilter = v; });
  wirePillGroup("bomSourceFilters", "data-src", v => { bomSourceFilter = v; });
  wirePillGroup("bomStatusFilters", "data-st", v => { bomStatusFilter = v; });

  const rstBtn = document.getElementById("bomResetFilters");
  if (rstBtn) {
    rstBtn.addEventListener("click", () => {
      bomBoxFilter = "all";
      bomSourceFilter = "all";
      bomStatusFilter = "all";
      if (sInput) sInput.value = "";
      ["bomBoxFilters", "bomSourceFilters", "bomStatusFilters"].forEach(cid => {
        const box = document.getElementById(cid);
        if (!box) return;
        box.querySelectorAll(".bom-pill-btn").forEach((b, idx) => b.classList.toggle("active", idx === 0));
      });
      renderBomTab();
    });
  }

  const expBtn = document.getElementById("bomBtnExport");
  if (expBtn) {
    expBtn.addEventListener("click", () => {
      const payload = {
        project: "pearl-tank-bom",
        snapshot_date: DATA.bom?.snapshot_date || "",
        received: bomReceivedMap,
      };
      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "pearl-tank-bom-received.json";
      a.click();
      URL.revokeObjectURL(url);
    });
  }

  const impBtn = document.getElementById("bomBtnImport");
  const impFile = document.getElementById("bomImportFile");
  if (impBtn && impFile) {
    impBtn.addEventListener("click", () => impFile.click());
    impFile.addEventListener("change", async () => {
      const file = impFile.files?.[0];
      if (!file) return;
      try {
        const parsed = JSON.parse(await file.text());
        if (parsed && typeof parsed.received === "object" && parsed.received !== null && !Array.isArray(parsed.received)) {
          bomReceivedMap = {};
          for (const [k, v] of Object.entries(parsed.received)) {
            if (v) bomReceivedMap[String(k)] = true;
          }
          saveBomReceived();
          renderBomTab();
          alert("已匯入採購到貨勾選進度！");
        } else {
          alert("JSON 格式不符，請選擇由本網頁匯出的收貨進度檔。");
        }
      } catch (err) {
        alert("匯入失敗：" + err.message);
      }
      impFile.value = "";
    });
  }

  const rstRecvBtn = document.getElementById("bomBtnResetRecv");
  if (rstRecvBtn) {
    rstRecvBtn.addEventListener("click", () => {
      if (!confirm("確定要清除全部採購到貨勾選進度？")) return;
      bomReceivedMap = {};
      saveBomReceived();
      renderBomTab();
    });
  }
}

window.pearlBomEnsureReady = renderBomTab;
"""
