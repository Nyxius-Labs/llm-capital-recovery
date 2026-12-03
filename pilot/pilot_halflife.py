"""Pilot kill test for H2: demand half-lives from archived OpenRouter rankings pages.

The public /rankings page embeds a trailing 52-week chart of weekly tokens for the
top 9 models plus "Others". Snapshots from May 2023 through April 2026 carry it; later
snapshots load the chart client-side and do not. Chaining snapshots gives a weekly
top-9 panel from 2023-05 to 2026-03.

A model missing from a week's top 9 had volume below that week's 9th-place volume, so
the 9th-place volume is an upper bound for it. A half-life is "observed" when the
monthly upper bound falls below half of the peak month. This is a crude interval-
censoring rule for a pilot, not the estimator in the proposal.

Usage: python3 -I pilot_halflife.py OUT_DIR
Writes OUT_DIR/snaps/*.txt, OUT_DIR/weekly_top9_panel.csv, OUT_DIR/halflives.csv
"""
import collections
import csv
import datetime as dt
import gzip
import json
import math
import os
import re
import statistics as st
import sys
import time
import urllib.request

SNAPSHOTS = ["20240305", "20250105", "20250501", "20250615", "20251001",
             "20251202", "20260301", "20260401"]
UA = "Mozilla/5.0 (research-client)"

FLAGSHIP = re.compile(
    r"^(anthropic/claude-(3-opus|3\.5-sonnet|3-7-sonnet|4-sonnet|4-opus|4\.\d-(sonnet|opus))"
    r"|openai/(gpt-4$|gpt-4o$|gpt-4-1106|gpt-4\.1-2025|gpt-5(\.\d)?-\d{8}$|o3)"
    r"|google/gemini-(pro-1\.5|2\.5-pro|3(\.1)?-pro)"
    r"|x-ai/grok-(3-beta|4-07)"
    r"|deepseek/deepseek-(r1$|chat-v3|v3\.2))")


def fetch(ts, path):
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return
    url = f"https://web.archive.org/web/{ts}id_/https://openrouter.ai/rankings"
    raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90).read()
    try:
        raw = gzip.decompress(raw)
    except OSError:
        pass
    with open(path, "wb") as f:
        f.write(raw)
    time.sleep(2)


def chart_blocks(path):
    """Every embedded {"x":..., "ys":{...}} chart array in a page, parsed as JSON."""
    t = open(path, errors="ignore").read().replace('\\"', '"')
    out = []
    for m in re.finditer(r'"data":\[\{"x":"', t):
        s, depth, e = m.start() + 7, 0, None
        for i in range(s, min(len(t), s + 3_000_000)):
            if t[i] == "[":
                depth += 1
            elif t[i] == "]":
                depth -= 1
                if depth == 0:
                    e = i + 1
                    break
        try:
            out.append(json.loads(t[s:e]))
        except (TypeError, ValueError):
            continue
    return out


def main_chart(path):
    """The overall model chart: >= 40 weekly rows keyed by model slugs (not lab names)."""
    for data in chart_blocks(path):
        keys = [k for k in data[0]["ys"] if k != "Others"]
        if len(data) >= 40 and keys and all("/" in k for k in keys):
            return data
    return None


def build_panel(snapdir):
    panel = {}
    for ts in SNAPSHOTS:
        data = main_chart(os.path.join(snapdir, ts + ".txt"))
        if not data:
            print("no chart in", ts)
            continue
        for row in data:
            d = dt.date.fromisoformat(row["x"][:10])
            wk = d - dt.timedelta(days=d.weekday())
            agg = collections.Counter()
            for k, v in row["ys"].items():
                agg[k.split(":")[0]] += v  # merge :free / :beta variants
            panel[wk] = dict(agg)  # later snapshot wins
    return panel


def halflives(panel):
    weeks = sorted(panel)
    tot = {w: sum(panel[w].values()) for w in weeks}
    min9 = {w: min(v for k, v in panel[w].items() if k != "Others") for w in weeks}
    months = sorted({(w.year, w.month) for w in weeks})
    models = sorted({k for w in weeks for k in panel[w] if k != "Others"})
    rows = []
    for m in models:
        for metric in ("volume", "share"):
            series = {}
            for ym in months:
                ws = [w for w in weeks if (w.year, w.month) == ym]
                vol = sum(panel[w].get(m, min9[w]) for w in ws)
                upper = any(m not in panel[w] for w in ws)
                series[ym] = (vol / sum(tot[w] for w in ws) if metric == "share" else vol, upper)
            full = [(ym, v) for ym, (v, upper) in series.items() if not upper]
            if len(full) < 2:
                continue
            peak_ym, peak = max(full, key=lambda x: x[1])
            if peak_ym <= months[1]:
                continue  # peak may predate the panel
            status, hl = "censored", None
            for i, ym in enumerate(y for y in months if y > peak_ym):
                if series[ym][0] < 0.5 * peak:
                    status, hl = "observed", i + 1
                    break
            rows.append(dict(model=m, metric=metric, peak_month=f"{peak_ym[0]}-{peak_ym[1]:02d}",
                             status=status, halflife_months=hl, flagship=bool(FLAGSHIP.search(m))))
    return rows


def main(out):
    snapdir = os.path.join(out, "snaps")
    os.makedirs(snapdir, exist_ok=True)
    for ts in SNAPSHOTS:
        fetch(ts, os.path.join(snapdir, ts + ".txt"))
    panel = build_panel(snapdir)
    weeks = sorted(panel)
    print(f"panel: {len(weeks)} weeks, {weeks[0]} to {weeks[-1]}")
    with open(os.path.join(out, "weekly_top9_panel.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["week", "model", "tokens"])
        for wk in weeks:
            for k, v in sorted(panel[wk].items()):
                w.writerow([wk, k, v])
    rows = halflives(panel)
    with open(os.path.join(out, "halflives.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for metric in ("volume", "share"):
        for label, keep in (("all models", lambda r: True), ("flagships", lambda r: r["flagship"])):
            sel = [r for r in rows if r["metric"] == metric and keep(r)]
            obs = [r["halflife_months"] for r in sel if r["status"] == "observed"]
            q = st.quantiles(obs, n=4) if len(obs) > 3 else "-"
            print(f"{metric:6} {label:10} n={len(sel):3} observed={len(obs):3} "
                  f"median={st.median(obs) if obs else '-'} months quartiles={q}")
    logs = [math.log(r["halflife_months"]) for r in rows if r["metric"] == "share" and r["status"] == "observed"]
    print(f"SD of log half-life (share): {st.stdev(logs):.2f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
