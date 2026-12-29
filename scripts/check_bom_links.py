#!/usr/bin/env python3
"""
Read-only BOM completeness & Taobao short-link checker for Pearl Tank.

Reads:
  - proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx (NEVER modifies it)
  - hardware/wiring.yaml

Writes:
  - proposal/attachments/BOM_Audit_Report.md

Network safety:
  - Uses standard polite HTTP GET (0.3s delay) to inspect e.tb.cn redirects / var url.
  - NEVER attempts to bypass CAPTCHAs, anti-bot gates, or login walls; marks such
    links transparently for manual human click-verification.
"""

from __future__ import annotations

import datetime as dt
import html as html_lib
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

try:
    import openpyxl
    import yaml
except ImportError as exc:
    print(f"[ERROR] 缺少套件：{exc}（需安裝 openpyxl 與 pyyaml）", file=sys.stderr)
    sys.exit(1)

ROOT = Path(__file__).resolve().parent.parent
BOM_XLSX = ROOT / "proposal" / "attachments" / "Pearl_Tank_BOM_Updated_20261225.xlsx"
WIRING_YAML = ROOT / "hardware" / "wiring.yaml"
REPORT_MD = ROOT / "proposal" / "attachments" / "BOM_Audit_Report.md"

TAOBAO_RE = re.compile(r"https?://e\.tb\.cn/\S+")
ITEM_ID_RE = re.compile(
    r"(https?://(?:item\.taobao\.com|detail\.tmall\.com|detail\.tmall\.hk|chaoshi\.detail\.tmall\.com)/item\.htm\?[^'\"\s<>]*?id=(\d+)[^'\"\s<>]*)"
)
VAR_URL_RE = re.compile(r"""var\s+url\s*=\s*['"]([^'"]+)['"]""")
TITLE_RE = re.compile(r"<title[^>]*>([\s\S]*?)</title>", flags=re.I)


def extract_bom_rows() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    wb_val = openpyxl.load_workbook(BOM_XLSX, data_only=True)
    rows: list[dict[str, Any]] = []

    for sheet_name in ("盒A_物料清單", "盒B_物料清單"):
        ws = wb_val[sheet_name]
        for r in range(5, ws.max_row + 1):
            item_id = ws.cell(r, 1).value
            if not item_id or str(item_id).strip() in ("合計", ""):
                continue
            cell_link = ws.cell(r, 13)
            raw_link = str(cell_link.value or "").strip()
            hl_target = cell_link.hyperlink.target if cell_link.hyperlink else ""
            link_text = hl_target or raw_link
            rows.append({
                "sheet": sheet_name,
                "row": r,
                "id": str(item_id).strip(),
                "category": str(ws.cell(r, 2).value or "").strip(),
                "name": str(ws.cell(r, 3).value or "").strip(),
                "spec": str(ws.cell(r, 4).value or "").strip(),
                "channel": str(ws.cell(r, 5).value or "").strip(),
                "qty": ws.cell(r, 6).value,
                "unit": str(ws.cell(r, 7).value or "").strip(),
                "unit_cny": ws.cell(r, 8).value,
                "sub_cny": ws.cell(r, 9).value,
                "sub_hkd": ws.cell(r, 10).value,
                "status": str(ws.cell(r, 11).value or "").strip(),
                "note": str(ws.cell(r, 12).value or "").strip(),
                "raw_link": raw_link,
                "hl_target": hl_target,
                "link_text": link_text,
            })

    summary = {}
    ws_sum = wb_val["總覽摘要"]
    summary["fx_rate"] = ws_sum["C4"].value
    summary["threshold_hkd"] = ws_sum["E4"].value
    summary["total_cny"] = ws_sum["C25"].value
    summary["total_hkd"] = ws_sum["D25"].value
    summary["pending_cnt"] = ws_sum["E25"].value
    return rows, summary


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def inspect_taobao_link(url: str) -> dict[str, str]:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-HK,zh-TW;q=0.9,zh-CN;q=0.8,en;q=0.5",
    }
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, headers=headers)
    try:
        with opener.open(req, timeout=10) as resp:
            status = str(resp.status)
            body = resp.read(200_000).decode("utf-8", errors="replace")
            location = resp.headers.get("Location", "")
    except urllib.error.HTTPError as e:
        status = str(e.code)
        location = e.headers.get("Location", "") if e.headers else ""
        try:
            body = e.read(200_000).decode("utf-8", errors="replace")
        except Exception:
            body = ""
    except Exception as e:
        return {
            "status_badge": "❌ 無法連線",
            "http": "ERR",
            "canonical": "",
            "detail": f"連線失敗：{type(e).__name__}: {e}",
        }

    haystack = f"{location}\n{body}"
    m_item = ITEM_ID_RE.search(haystack)
    if m_item:
        full_url, item_id = m_item.group(1), m_item.group(2)
        domain = "item.taobao.com" if "taobao.com" in full_url else "detail.tmall.com"
        canon = f"https://{domain}/item.htm?id={item_id}"
        return {
            "status_badge": "✅ 可解析至商品 ID",
            "http": status,
            "canonical": canon,
            "detail": f"商品 ID `{item_id}`（{domain}）",
        }

    m_var = VAR_URL_RE.search(body)
    target = m_var.group(1) if m_var else location
    m_title = TITLE_RE.search(body)
    title = html_lib.unescape(re.sub(r"\s+", " ", m_title.group(1)).strip()) if m_title else ""

    if target and any(k in target for k in ("login.taobao.com", "login.tmall.com", "baxia", "captcha", "verify", "sec.taobao")):
        return {
            "status_badge": "⚠️ 登入牆／防爬蟲攔截",
            "http": status,
            "canonical": "",
            "detail": "需人工點擊確認商品頁",
        }

    if target and ("taobao.com" in target or "tmall.com" in target):
        m_id2 = ITEM_ID_RE.search(target)
        if m_id2:
            full_url, item_id = m_id2.group(1), m_id2.group(2)
            domain = "item.taobao.com" if "taobao.com" in full_url else "detail.tmall.com"
            canon = f"https://{domain}/item.htm?id={item_id}"
            return {
                "status_badge": "✅ 可解析至商品 ID",
                "http": status,
                "canonical": canon,
                "detail": f"商品 ID `{item_id}`（{domain}）",
            }
        # Clean short display
        short_t = target.split("?")[0][:60]
        return {
            "status_badge": "⚠️ 跳轉至非標準商品頁",
            "http": status,
            "canonical": target[:180],
            "detail": f"跳轉網域：`{short_t}`（請手動確認 SKU）",
        }

    if status in ("404", "410") or "不存在" in body or "已失效" in body or "已过期" in body:
        return {
            "status_badge": "❌ 連結失效／已過期",
            "http": status,
            "canonical": "",
            "detail": title[:60] or "短網址返回失效或 404",
        }

    if any(k in body.lower() for k in ("captcha", "punish", "x5sec", "baxia", "login")):
        return {
            "status_badge": "⚠️ 登入牆／防爬蟲攔截",
            "http": status,
            "canonical": "",
            "detail": title[:50] or "淘寶返回驗證或登入頁面，請手動點擊確認",
        }

    return {
        "status_badge": "⚠️ 需手動點擊確認",
        "http": status,
        "canonical": target[:120] if target.startswith("http") else "",
        "detail": (title[:60] if title else "e.tb.cn 回應未包含直接 item ID，請手動確認"),
    }


def main() -> int:
    rows, summary = extract_bom_rows()
    wiring = yaml.safe_load(WIRING_YAML.read_text(encoding="utf-8"))

    # Count physical wires connected to each WAGO bus
    wago_wire_counts: Counter[str] = Counter()
    for w in wiring["wires"]:
        for end in (w["from"], w["to"]):
            cid = end.split(".")[0]
            if cid.startswith("wago_"):
                wago_wire_counts[cid] += 1

    # Duplicate link detection
    url_to_items: dict[str, list[str]] = {}
    for r in rows:
        m = TAOBAO_RE.search(r["link_text"])
        if m:
            url_to_items.setdefault(m.group(0), []).append(r["id"])

    # Verify unique e.tb.cn links politely
    unique_urls = list(url_to_items.keys())
    print(f"找到 {len(unique_urls)} 條唯一 e.tb.cn 淘寶短網址（共對應 {sum(len(v) for v in url_to_items.values())} 個 BOM 列）。開始檢測...")
    url_results: dict[str, dict[str, str]] = {}
    for idx, u in enumerate(unique_urls, 1):
        res = inspect_taobao_link(u)
        url_results[u] = res
        print(f"  [{idx:02d}/{len(unique_urls)}] {u} -> {res['status_badge']} (HTTP {res['http']})")
        time.sleep(0.3)

    # Categorize counts
    stat_counts = Counter(v["status_badge"] for v in url_results.values())
    pending_rows = [r for r in rows if r["status"].startswith("待")]
    cancelled_rows = [r for r in rows if r["status"] == "已取消"]
    missing_link_rows = [
        r for r in rows
        if r["channel"] == "淘寶" and r["status"] != "已取消" and not TAOBAO_RE.search(r["link_text"])
    ]
    merged_rows = [r for r in rows if "合併" in r["note"] or ("+" in r["name"] and r["channel"] == "淘寶" and r["status"] != "已取消")]
    dup_links = {u: ids for u, ids in url_to_items.items() if len(ids) > 1}

    now_str = dt.datetime.now().strftime("%Y-%m-%d %H:%M")

    # Check Excel formulas (raw openpyxl formula mode)
    wb_f = openpyxl.load_workbook(BOM_XLSX, data_only=False)
    formula_warnings: list[str] = []
    ws_a = wb_f["盒A_物料清單"]
    for rr in (9, 10):
        if not ws_a.cell(rr, 10).value:
            formula_warnings.append(f"盒A `J{rr}`（{ws_a.cell(rr, 1).value} {ws_a.cell(rr, 3).value}）港幣欄目前為空白（非公式，填入香港報價時請直接填實付 HKD）")
    ws_b = wb_f["盒B_物料清單"]
    for rr in (15, 16, 17, 39):
        if not ws_b.cell(rr, 10).value:
            formula_warnings.append(f"盒B `J{rr}`（{ws_b.cell(rr, 1).value} {ws_b.cell(rr, 3).value}）港幣欄目前為空白（待填香港報價）")

    lines: list[str] = [
        "# Pearl Tank BOM 完整性與淘寶連結核對報告",
        "",
        f"- **檢測時間**：{now_str}",
        "- **來源檔案（唯讀未修改）**：`proposal/attachments/Pearl_Tank_BOM_Updated_20261225.xlsx`",
        "- **對照單一真相來源**：`hardware/wiring.yaml`（37 元件 / 72 條連線）",
        f"- **匯率假設**：{summary['fx_rate']}（距離教育局 HK${summary['threshold_hkd']:,} 報價門檻尚有餘額，但**尚未計入待填香港代理火牛與運費**）",
        "",
        "---",
        "",
        "## 一、摘要結果",
        "",
        "| 項目 | 數量／狀態 | 說明 |",
        "|---|---|---|",
        f"| BOM 有效項目（不含已取消） | {len(rows) - len(cancelled_rows)} 項 | 盒 A + 盒 B（另有 {len(cancelled_rows)} 項已永久取消並標紅） |",
        f"| 待補報價／單價項 | {len(pending_rows)} 項 | {', '.join(r['id'] for r in pending_rows)} |",
        f"| 缺淘寶連結（淘寶渠道） | {len(missing_link_rows)} 項 | {', '.join(r['id'] for r in missing_link_rows) or '無'} |",
        f"| 重複使用同一連結 | {len(dup_links)} 組 | {', '.join('/'.join(v) for v in dup_links.values()) or '無'} |",
        f"| 唯一 `e.tb.cn` 短網址總數 | {len(unique_urls)} 條 | " + " · ".join(f"{k}: {v}" for k, v in stat_counts.items()) + " |",
        "",
        "> **誠實聲明**：對於返回淘寶登入牆或反爬蟲驗證的短網址，本腳本**不會**嘗試繞過驗證機制，均誠實標記為「⚠️ 登入牆／防爬蟲攔截」，請於瀏覽器手動點擊確認對應商品頁與 SKU。",
        "",
        "---",
        "",
        "## 二、BOM 與 `hardware/wiring.yaml` 工程交叉核對（必修正事項）",
        "",
        "### 1. 🔴 **數量不足：`B30` WAGO 221 接線端子**",
        "根據 `hardware/wiring.yaml` 實際連線統計：",
        "",
        "| WAGO 匯流排節點 | 實際連線數 | 所需孔數（建議規格） |",
        "|---|---|---|",
    ]
    for wid, cnt in sorted(wago_wire_counts.items()):
        rec = "至少 3 顆 5 孔級聯（1 孔跳線）" if cnt > 9 else ("至少 2 顆 5 孔級聯" if cnt > 5 else "1 顆 5 孔")
        lines.append(f"| `{wid}` | **{cnt} 條** | {rec} |")

    lines.extend([
        "",
        f"- 原 BOM `B30` 僅編列 **「1 進 4 出 × 5 個」**，但 `wiring.yaml` 共有 **{len(wago_wire_counts)} 組獨立匯流排**，其中 `wago_gnd_logic` 單組已達 **{wago_wire_counts['wago_gnd_logic']} 條線**、`wago_3v3` 達 **{wago_wire_counts['wago_3v3']} 條線**。",
        "- **建議修訂**：改購 **WAGO 221-415（5 孔）最少 10–12 顆**（或 221-415 × 10 + 221-413 × 5 作備用），確保不與導軌空間衝突且有級聯跳線空間。",
        "",
        "### 2. 🔴 **缺有效連結／規格待重新確認項目**",
        "",
        "| 項次 | 名稱 | 目前問題 | 建議處理 |",
        "|---|---|---|---|",
        "| `B2` | ESP32-S3 44P 端子擴展板 | 無有效連結（備註指原連結標題誤為 Mega 2560） | 必須重新搜尋並核對「ESP32-S3 DevKitC-1 44pin（每邊 22 針）」後補填商品連結 |",
        "| `B4` | DS3231 RTC 時鐘模組（可選） | 缺連結及單價 | 若確定改用校網 Wi-Fi NTP 校時，可標記「不採購／略過」；若要離線備援則補填 3.3V 款連結 |",
        "| `B25` | 盒 B 加大阻燃防水箱 | 連結對應舊箱 `200×150 mm`（¥17.84），空間不足 | 必須換填 **`300×250×130 mm` IP65 阻燃 ABS（連底板）** 對應連結與單價（立體裝箱圖亦以此尺寸為基準） |",
        "| `A10`/`A11` | U 型彎折轉接頭（Type-C / HDMI） | `A11` 與 `A10` 共用同一條短網址，且 `A11` 漏填單價 | 確認是否同一賣場不同 SKU；補填 `A11` 單價或換填獨立 HDMI 彎頭連結 |",
        "",
        "### 3. 🟡 **沿用現有魚缸設備（未列入採購預算，建議補註）**",
        "`hardware/wiring.yaml` 包含以下 4 件外部水泵設備，若為沿用魚缸原有器材，建議在 BOM 備註欄明列「沿用現有設備，不計預算」以免審批人誤以為漏算：",
        "- `psu_pump1`（補水泵獨立 12V 火牛）",
        "- `pump1_topup`（12V 自動補水泵，接 NO1）",
        "- `psu_pump2`（循環泵獨立 24V 火牛）",
        "- `pump2_circ`（24V 主循環泵，接 NC2）",
        "",
        "### 4. 🟡 **合併列項目（1 列多件但只有 1 條連結，製作 3D 模型／下單易漏）**",
        "",
        "| 項次 | 名稱 | 備註／提醒 |",
        "|---|---|---|",
    ])
    for r in merged_rows:
        lines.append(f"| `{r['id']}` | {r['name']} | {r['note']} |")

    if formula_warnings:
        lines.extend(["", "### 5. 🟡 **Excel 金額欄備註**"])
        for fw in formula_warnings:
            lines.append(f"- {fw}")

    lines.extend([
        "",
        "---",
        "",
        "## 三、所有淘寶短網址逐筆檢測結果",
        "",
        "| 項次 | 名稱 | 原短網址（可直接點擊） | HTTP | 狀態 | 解析結果／商品 ID 連結 |",
        "|---|---|---|---:|---|---|",
    ])
    for r in rows:
        m = TAOBAO_RE.search(r["link_text"])
        if not m:
            if r["channel"] == "淘寶" and r["status"] != "已取消":
                lines.append(f"| `{r['id']}` | {r['name']} | — | — | 🔴 缺連結 | {r['raw_link'] or '未填'} |")
            continue
        u = m.group(0)
        res = url_results[u]
        canon_md = f"[{res['detail']}]({res['canonical']})" if res["canonical"] else res["detail"]
        lines.append(f"| `{r['id']}` | {r['name']} | [{u}]({u}) | {res['http']} | {res['status_badge']} | {canon_md} |")

    REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n[DONE] 已輸出 BOM 核對報告：{REPORT_MD.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
