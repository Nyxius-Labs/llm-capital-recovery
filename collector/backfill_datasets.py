"""Backfill the OpenRouter Datasets API (documented, CC BY 4.0) from 2025-01-01 to yesterday.

Endpoints (docs: openrouter.ai/docs/api/api-reference/datasets/get-rankings-daily):
  GET /api/v1/datasets/rankings-daily   top 50 models per day + one "other" row per day
      - exact data: period=day, optional modality (text, tool_calling, ...)
      - sampled weekly estimates: category=programming|roleplay|... (period=week)
Not yet pulled: the documented "Top apps by token usage" dataset (get_app_rankings in the SDK docs),
useful for the composition check; add it once its REST path is confirmed from the API reference.
About 144 requests cover 2025-01-01 to 2026-12-01, under the 500/day account cap.

Limits: 30 requests/minute and 500 requests/day per account. The script sleeps 2.5 s between
calls and skips windows already saved, so it can be re-run safely after a 429 or a daily cap.
Citation required when republishing: "Source: OpenRouter (openrouter.ai/rankings), as of {as_of}."

Key: set OPENROUTER_API_KEY in the environment, or put the key alone in a file and pass
--key-file PATH (chmod 600). The key is never printed or written to the outputs.

Usage: python3 -I backfill_datasets.py OUT_DIR [--key-file PATH] [--start 2025-01-01]
Writes OUT_DIR/datasets/<series>/<start>_<end>.json and OUT_DIR/rankings_daily_top50.csv,
OUT_DIR/rankings_weekly_by_category.csv.
"""
import argparse
import csv
import datetime as dt
import glob
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://openrouter.ai/api/v1/datasets/"
CATEGORIES = ["programming", "roleplay", "marketing",  # "seo" returns 400 (not offered)
              "technology", "science", "translation",
              "legal", "finance", "health", "trivia", "academia"]
MODALITIES = ["tool_calling"]


def key_from(args):
    if args.key_file:
        return open(args.key_file).read().strip()
    k = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not k:
        raise SystemExit("No key: set OPENROUTER_API_KEY or pass --key-file PATH")
    return k


def call(endpoint, params, key):
    url = BASE + endpoint + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}",
                                               "User-Agent": "research-client",
                                               "X-Title": "LLM capital recovery research"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def windows(start, end, days):
    s = start
    while s <= end:
        e = min(s + dt.timedelta(days=days - 1), end)
        yield s, e
        s = e + dt.timedelta(days=1)


def fetch_series(name, endpoint, base_params, start, end, days, key, out, budget):
    d = os.path.join(out, "datasets", name)
    os.makedirs(d, exist_ok=True)
    for s, e in windows(start, end, days):
        path = os.path.join(d, f"{s}_{e}.json")
        if os.path.exists(path):
            continue
        if budget[0] <= 0:
            print("daily request budget used; re-run tomorrow to continue")
            return False
        params = dict(base_params, start_date=s.isoformat(), end_date=e.isoformat())
        try:
            data = call(endpoint, params, key)
        except urllib.error.HTTPError as err:
            if err.code == 429:
                print("429 rate limit; stopping. Re-run later to resume.")
                return False
            if err.code == 400:
                print(f"{name}: 400 for {params} (value not supported?); skipping series")
                return True
            raise
        finally:
            budget[0] -= 1
            time.sleep(2.5)
        with open(path, "w") as f:
            json.dump(data, f)
        print(f"{name} {s}..{e}: {len(data.get('data', []))} rows")
    return True


def to_csv(out, series_glob, csv_path, extra):
    rows = {}
    for p in sorted(glob.glob(os.path.join(out, "datasets", series_glob, "*.json"))):
        series = os.path.basename(os.path.dirname(p))
        js = json.load(open(p))
        as_of = js.get("meta", {}).get("as_of", "")
        for r in js.get("data", []):
            k = (series, r.get("date"), r.get("model_permaslug"))
            rows[k] = [series, r.get("date"), r.get("model_permaslug"), r.get("total_tokens"), as_of] + \
                      [r.get(x) for x in extra]
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["series", "date", "model_permaslug", "total_tokens", "as_of"] + extra)
        w.writerows(rows[k] for k in sorted(rows))
    print(f"{csv_path}: {len(rows)} rows")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--key-file")
    ap.add_argument("--start", default="2025-01-01")
    ap.add_argument("--budget", type=int, default=480, help="max requests this run (account cap 500/day)")
    args = ap.parse_args()
    key = key_from(args)
    start = dt.date.fromisoformat(args.start)
    end = dt.date.today() - dt.timedelta(days=1)
    budget = [args.budget]
    # 1. exact daily top-50, 30-day windows (~24 calls for 2025-01..2026-12)
    ok = fetch_series("all_daily", "rankings-daily", {"period": "day"}, start, end, 30, key, args.out, budget)
    # 2. modality slices, daily
    for m in MODALITIES:
        ok = ok and fetch_series(f"modality_{m}", "rankings-daily", {"period": "day", "modality": m},
                                 start, end, 30, key, args.out, budget)
    # 3. category slices, weekly estimates, 91-day windows
    for c in CATEGORIES:
        ok = ok and fetch_series(f"category_{c}", "rankings-daily", {"period": "week", "category": c},
                                 start, end, 91, key, args.out, budget)
    to_csv(args.out, "all_daily", os.path.join(args.out, "rankings_daily_top50.csv"), [])
    to_csv(args.out, "modality_*", os.path.join(args.out, "rankings_daily_by_modality.csv"), [])
    to_csv(args.out, "category_*", os.path.join(args.out, "rankings_weekly_by_category.csv"), [])
    print("done" if ok else "partial: re-run to resume")


if __name__ == "__main__":
    main()
