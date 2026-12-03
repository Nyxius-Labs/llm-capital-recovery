"""Daily snapshot of the Artificial Analysis free language-model endpoint.

GET https://artificialanalysis.ai/api/v2/language/models/free (header x-api-key), paged 200 a page.
Each model carries release_date, creator, the Intelligence Index and other indices, blended prices
and speed. Prices and index scores change over time, so a daily snapshot builds the price and quality
history the proposal needs (the legacy /api/v2/data/* endpoints were retired on 2026-11-04).

Key: the key alone in a file (default ~/.config/artificialanalysis/key, chmod 600) or
ARTIFICIALANALYSIS_API_KEY. The key is never printed or written to the outputs.
Attribution: Artificial Analysis (artificialanalysis.ai).

Usage: python3 -I pull_artificial_analysis.py OUT_DIR [--key-file PATH]
Writes OUT_DIR/artificial_analysis/raw/YYYY-MM-DD.json.gz (all pages) and appends one row per model
to OUT_DIR/artificial_analysis/aa_models_daily.csv. Skips if today's snapshot exists.
"""
import argparse
import csv
import datetime as dt
import gzip
import json
import os
import time
import urllib.request

URL = "https://artificialanalysis.ai/api/v2/language/models/free?page={}"
FIELDS = ["collected", "aa_id", "aa_slug", "name", "creator", "release_date", "intelligence_index",
          "coding_index", "agentic_index", "intelligence_index_cost", "price_in", "price_out",
          "price_cache_hit", "output_tokens_per_s", "ttft_s"]


def key_from(path):
    path = os.path.expanduser(path)
    if os.path.exists(path):
        return open(path).read().strip()
    k = os.environ.get("ARTIFICIALANALYSIS_API_KEY", "").strip()
    if not k:
        raise SystemExit("No Artificial Analysis key")
    return k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--key-file", default="~/.config/artificialanalysis/key")
    a = ap.parse_args()
    today = dt.date.today().isoformat()
    d = os.path.join(a.out, "artificial_analysis")
    os.makedirs(os.path.join(d, "raw"), exist_ok=True)
    raw = os.path.join(d, "raw", f"{today}.json.gz")
    if os.path.exists(raw):
        print("aa: already collected")
        return
    key = key_from(a.key_file)
    pages, page = [], 1
    while True:
        req = urllib.request.Request(URL.format(page), headers={"x-api-key": key, "User-Agent": "research-client"})
        with urllib.request.urlopen(req, timeout=60) as r:
            js = json.load(r)
        pages.append(js)
        if not js.get("pagination", {}).get("has_more") or page >= 50:
            break
        page += 1
        time.sleep(2)
    with gzip.open(raw, "wt") as f:
        json.dump(pages, f)
    rows = []
    for js in pages:
        for m in js.get("data", []):
            ev, pr, pf = m.get("evaluations") or {}, m.get("pricing") or {}, m.get("performance") or {}
            rows.append([today, m.get("id"), m.get("slug"), m.get("name"), (m.get("model_creator") or {}).get("name"),
                         m.get("release_date"), ev.get("artificial_analysis_intelligence_index"),
                         ev.get("artificial_analysis_coding_index"), ev.get("artificial_analysis_agentic_index"),
                         m.get("artificial_analysis_intelligence_index_cost"), pr.get("price_1m_input_tokens"),
                         pr.get("price_1m_output_tokens"), pr.get("price_1m_cache_hit_tokens"),
                         pf.get("median_output_tokens_per_second"), pf.get("median_time_to_first_token_seconds")])
    path = os.path.join(d, "aa_models_daily.csv")
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(FIELDS)
        w.writerows(rows)
    print(f"aa: {len(rows)} models")


if __name__ == "__main__":
    main()
