#!/usr/bin/env python3
"""Fetch all series, write docs/data/series/*.json, docs/data/summary.json and docs/data/digest.md.

Standard library only. A failing source never wipes existing data: the previous file is kept
and the failure is recorded in summary.json -> status.
"""

import csv
import io
import json
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sources import (BIS_HOUSING, CATEGORIES, FRED, FX_SYMBOLS, METALS,  # noqa: E402
                     OECD_COUNTRIES, START, YAHOO_FUTURES)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "docs" / "data"
SERIES_DIR = DATA / "series"
UA = "Mozilla/5.0 (price-pulse; +https://github.com)"

STALE_DAYS = {"D": 10, "W": 21, "M": 130, "Q": 300}


def http_get(url, headers=None, timeout=40, retries=3):
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"{url}: {last}")


def load_existing(key):
    path = SERIES_DIR / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text())
    return None


def merge_points(old, new):
    merged = {d: v for d, v in (old or [])}
    merged.update({d: v for d, v in new})
    return sorted(merged.items())


# ---------- sources ----------

def fetch_fred(series_id):
    text = http_get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={START}")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or len(rows[0]) < 2:
        raise RuntimeError(f"FRED {series_id}: unexpected response")
    pts = []
    for r in rows[1:]:
        if len(r) < 2 or r[1] in ("", "."):
            continue
        try:
            pts.append((r[0], round(float(r[1]), 4)))
        except ValueError:
            continue
    if not pts:
        raise RuntimeError(f"FRED {series_id}: no data")
    return pts


def fetch_yahoo(symbol, range_="2y"):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range={range_}&interval=1d"
    data = json.loads(http_get(url, retries=1))
    res = data["chart"]["result"][0]
    closes = res["indicators"]["quote"][0]["close"]
    pts = []
    for ts, c in zip(res["timestamp"], closes):
        if c is not None:
            pts.append((datetime.fromtimestamp(ts, timezone.utc).date().isoformat(), round(c, 3)))
    if not pts:
        raise RuntimeError(f"Yahoo {symbol}: no data")
    return pts


def fetch_gold_api(symbol):
    data = json.loads(http_get(f"https://api.gold-api.com/price/{symbol}"))
    day = data["updatedAt"][:10]
    return [(day, round(float(data["price"]), 3))]


def fetch_gold_seed():
    text = http_get("https://freegoldapi.com/data/latest.csv")
    pts = []
    for r in csv.DictReader(io.StringIO(text)):
        if r["date"] >= START and "GBP" not in r.get("source", ""):
            pts.append((r["date"], round(float(r["price"]), 3)))
    return pts


def fetch_fx():
    syms = ",".join(FX_SYMBOLS)
    data = json.loads(http_get(f"https://api.frankfurter.dev/v1/2010-01-01..?base=USD&symbols={syms}"))
    out = {s: [] for s in FX_SYMBOLS}
    for day, rates in sorted(data["rates"].items()):
        for s, v in rates.items():
            if s in out:
                out[s].append((day, v))
    return out


def fetch_oecd_cpi():
    countries = "+".join(OECD_COUNTRIES)
    url = ("https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/"
           f"{countries}.M.N.CPI.PA.CP01+_T.N.GY?startPeriod=2010-01&dimensionAtObservation=AllDimensions")
    text = http_get(url, headers={"Accept": "application/vnd.sdmx.data+csv"}, timeout=90)
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        if not r.get("OBS_VALUE"):
            continue
        k = (r["REF_AREA"], r["EXPENDITURE"])
        out.setdefault(k, []).append((r["TIME_PERIOD"] + "-01", round(float(r["OBS_VALUE"]), 2)))
    return {k: sorted(v) for k, v in out.items()}


# ---------- stats ----------

def value_at_or_before(points, target):
    lo, hi, ans = 0, len(points) - 1, None
    while lo <= hi:
        mid = (lo + hi) // 2
        if points[mid][0] <= target:
            ans = points[mid]
            lo = mid + 1
        else:
            hi = mid - 1
    return ans


def compute_stats(meta, points):
    last_d, last_v = points[-1]
    last_date = date.fromisoformat(last_d)
    changes = {}
    min_days = {"M": 28, "Q": 90}.get(meta["freq"], 0)
    for label, days in (("1w", 7), ("1m", 30), ("3m", 91), ("1y", 365), ("5y", 1826)):
        prev = value_at_or_before(points, (last_date - timedelta(days=days)).isoformat())
        if days < min_days or prev is None or prev[0] == last_d:
            changes[label] = None
        elif meta["kind"] == "rate":
            changes[label] = round(last_v - prev[1], 2)
        elif prev[1]:
            changes[label] = round((last_v / prev[1] - 1) * 100, 2)
        else:
            changes[label] = None
    window = [v for d, v in points if d >= (last_date - timedelta(days=3652)).isoformat()]
    pct10y = round(sum(1 for v in window if v <= last_v) / len(window) * 100) if window else None
    age = (datetime.now(timezone.utc).date() - last_date).days
    return {
        "last_date": last_d, "last": last_v, "changes": changes, "pct10y": pct10y,
        "high10y": max(window) if window else None, "low10y": min(window) if window else None,
        "stale": age > STALE_DAYS.get(meta["freq"], 100),
    }


# ---------- main ----------

def main():
    SERIES_DIR.mkdir(parents=True, exist_ok=True)
    catalog, status = [], []

    def save(meta, points, append_only=False):
        old = load_existing(meta["key"])
        if append_only or meta.get("accumulate"):
            points = merge_points(old["points"] if old else [], points)
        points = [p for p in points if p[0] >= START]
        (SERIES_DIR / f"{meta['key']}.json").write_text(
            json.dumps({**meta, "points": points}, ensure_ascii=False, separators=(",", ":")))
        catalog.append({**meta, **compute_stats(meta, points)})

    def keep_old(meta, err):
        status.append({"key": meta["key"], "name": meta["name"], "error": str(err)[:300]})
        old = load_existing(meta["key"])
        if old and old.get("points"):
            catalog.append({**meta, **compute_stats(meta, old["points"])})

    def run(meta, fn):
        try:
            save(meta, fn())
        except Exception as e:  # noqa: BLE001
            keep_old(meta, e)

    for key, name, cat, sid, unit, freq in FRED:
        meta = {"key": key, "name": name, "category": cat, "unit": unit, "freq": freq,
                "kind": "price", "source": f"FRED {sid}", "source_url": f"https://fred.stlouisfed.org/series/{sid}"}
        run(meta, lambda sid=sid: fetch_fred(sid))

    for code, cname in BIS_HOUSING.items():
        sid = f"Q{code}R628BIS"
        meta = {"key": f"house_{code.lower()}", "name": f"{cname} 实际房价", "category": "housing",
                "unit": "2010=100", "freq": "Q", "kind": "price", "source": f"BIS via FRED {sid}",
                "source_url": f"https://fred.stlouisfed.org/series/{sid}"}
        run(meta, lambda sid=sid: fetch_fred(sid))

    for key, name, ysym, gsym, unit in METALS:
        meta = {"key": key, "name": name, "category": "metals", "unit": unit, "freq": "D",
                "kind": "price", "accumulate": True, "source": f"Yahoo {ysym} / gold-api {gsym}",
                "source_url": "https://gold-api.com"}
        try:
            pts = []
            if key == "gold" and load_existing(key) is None:
                try:
                    pts = fetch_gold_seed()
                except Exception:  # noqa: BLE001
                    pass
            try:
                pts = merge_points(pts, fetch_yahoo(ysym, "10y"))
            except Exception:  # noqa: BLE001
                pass
            pts = merge_points(pts, fetch_gold_api(gsym))
            save(meta, pts)
        except Exception as e:  # noqa: BLE001
            keep_old(meta, e)

    for key, name, cat, ysym, unit in YAHOO_FUTURES:
        meta = {"key": key, "name": name, "category": cat, "unit": unit, "freq": "D", "kind": "price",
                "accumulate": True, "source": f"Yahoo {ysym}",
                "source_url": f"https://finance.yahoo.com/quote/{ysym}"}
        run(meta, lambda ysym=ysym: fetch_yahoo(ysym, "10y"))

    fx_meta = {s: {"key": f"usd_{s.lower()}", "name": f"美元兑{n}", "category": "fx", "unit": f"{s}/USD",
                   "freq": "D", "kind": "price", "source": "ECB via Frankfurter",
                   "source_url": "https://frankfurter.dev"} for s, n in FX_SYMBOLS.items()}
    try:
        fx = fetch_fx()
        for s, meta in fx_meta.items():
            if fx[s]:
                save(meta, fx[s])
            else:
                keep_old(meta, "empty")
    except Exception as e:  # noqa: BLE001
        for meta in fx_meta.values():
            keep_old(meta, e)

    cpi_meta = {}
    for cc, cname in OECD_COUNTRIES.items():
        for exp, label, prefix in (("_T", "CPI 同比", "cpi"), ("CP01", "食品 CPI 同比", "food_cpi")):
            cpi_meta[(cc, exp)] = {"key": f"{prefix}_{cc.lower()}", "name": f"{cname} {label}",
                                   "category": "cpi", "unit": "%", "freq": "M", "kind": "rate",
                                   "source": "OECD Prices", "source_url": "https://data-explorer.oecd.org"}
    try:
        cpi = fetch_oecd_cpi()
        cutoff = (datetime.now(timezone.utc).date() - timedelta(days=540)).isoformat()
        for k, meta in cpi_meta.items():
            if cpi.get(k) and cpi[k][-1][0] < cutoff:
                (SERIES_DIR / f"{meta['key']}.json").unlink(missing_ok=True)
            elif cpi.get(k):
                save(meta, cpi[k])
            elif load_existing(meta["key"]):
                keep_old(meta, "missing in OECD response")
    except Exception as e:  # noqa: BLE001
        for meta in cpi_meta.values():
            if load_existing(meta["key"]):
                keep_old(meta, e)

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    summary = {"updated_at": now, "categories": CATEGORIES, "series": catalog, "status": status}
    (DATA / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    (DATA / "digest.md").write_text(build_digest(summary))
    print(f"ok: {len(catalog)} series, {len(status)} failures")
    for s in status:
        print(f"  FAIL {s['key']}: {s['error']}")


def fmt(v, kind):
    if v is None:
        return "—"
    return f"{v:+.2f}{'pp' if kind == 'rate' else '%'}"


def build_digest(summary):
    lines = [f"# 数据摘要（{summary['updated_at']}）", "",
             "供每日分析使用。变化列：价格类为涨跌幅，通胀类为百分点差。pct10y = 当前值在近十年中的分位。", ""]
    for cat in summary["categories"]:
        rows = [s for s in summary["series"] if s["category"] == cat["key"]]
        if not rows:
            continue
        lines += [f"## {cat['name']}", "", "| 序列 | 最新日期 | 最新值 | 1周 | 1月 | 1年 | 5年 | pct10y | 过期 |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for s in rows:
            c = s["changes"]
            lines.append(f"| {s['name']} ({s['unit']}) | {s['last_date']} | {s['last']} | {fmt(c['1w'], s['kind'])} | "
                         f"{fmt(c['1m'], s['kind'])} | {fmt(c['1y'], s['kind'])} | {fmt(c['5y'], s['kind'])} | "
                         f"{s['pct10y']} | {'是' if s['stale'] else ''} |")
        lines.append("")
    if summary["status"]:
        lines += ["## 抓取失败", ""] + [f"- {s['name']}: {s['error']}" for s in summary["status"]] + [""]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
