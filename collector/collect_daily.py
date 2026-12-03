"""Daily forward collector for the confirmatory OpenRouter panel.

Saves, once a day, gzipped copies of (plus every embedded data block as JSON):
  - https://openrouter.ai/api/v1/models   (documented public API: prices, listing dates)
  - https://openrouter.ai/rankings         (public page: embedded daily/weekly top-model tokens,
                                             apps, categories, tool and image charts)
  - https://ramp.com/data/ai-index         (public page: adoption, token spend and volume shares by vendor)
and appends parsed rows to data/models_prices.csv, data/models_week_top20.csv and data/ramp_index.csv.

Only documented or public pages are fetched, one request each per day (robots.txt allows /rankings).
Usage: python3 -I collect_daily.py DATA_DIR
"""
import csv
import datetime as dt
import gzip
import json
import os
import re
import sys
import urllib.request

UA = "Mozilla/5.0 (research-client)"
SOURCES = {"models": "https://openrouter.ai/api/v1/models", "rankings": "https://openrouter.ai/rankings",
           "ramp": "https://ramp.com/data/ai-index"}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    raw = urllib.request.urlopen(req, timeout=120).read()
    try:
        return gzip.decompress(raw)
    except OSError:
        return raw


def append(path, header, rows):
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(header)
        w.writerows(rows)


def query_blocks(html):
    """Every dehydrated data block on the page, keyed by its queryKey, e.g.
    'rankings|models|{"view":"week"}' (top-20 models by tokens this week),
    'rankings|taskSpend' (spend and tokens by task category), 'rankings|apps',
    'rankings|benchmarks' (includes Artificial Analysis scores and weighted prices)."""
    t = html.replace('\\"', '"')
    out = {}
    for m in re.finditer(r'\{"dehydratedAt":\d+,"state":\{"data":', t):
        i, depth, e = m.end(), 0, None
        if t[i] not in "[{":
            continue
        for j in range(i, len(t)):
            if t[j] in "[{":
                depth += 1
            elif t[j] in "]}":
                depth -= 1
                if depth == 0:
                    e = j + 1
                    break
        try:
            data = json.loads(t[i:e])
        except (TypeError, ValueError):
            continue
        qk = re.search(r'"queryKey":(\[.*?\])\s*,\s*"queryHash"', t[e:e + 3000])
        key = "|".join(x if isinstance(x, str) else json.dumps(x, sort_keys=True)
                       for x in json.loads(qk.group(1))) if qk else f"unknown{len(out)}"
        out[key] = data
    return out


def parse_ramp(html_text):
    """Rows of (period_label, metric, current, previous, change) from the Ramp AI Index tables."""
    import html as h
    t = h.unescape(html_text)
    rows, header = [], None
    for tr in re.findall(r"<tr>(.*?)</tr>", t, re.S):
        cells = [re.sub("<[^>]+>", "", c).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
        if not cells:
            continue
        if cells[0] == "Metric":
            header = cells
            continue
        if header and len(cells) == len(header):
            rows.append([header[1], cells[0], cells[1], cells[2], cells[3] if len(cells) > 3 else ""])
    return rows


def parse_rankings(html, blocks_path):
    """Save all blocks as JSON; return rows of the weekly top-20 model-token block."""
    blocks = query_blocks(html)
    with gzip.open(blocks_path, "wt") as f:
        json.dump(blocks, f)
    week = next((v for k, v in blocks.items() if k.startswith("rankings|models") and "week" in k), [])
    return [[r.get("date", "")[:10], r.get("model_permaslug"), r.get("variant"), r.get("total_prompt_tokens"),
             r.get("total_completion_tokens"), r.get("total_native_tokens_reasoning"),
             r.get("total_native_tokens_cached"), r.get("total_byok_prompt_tokens"), r.get("count")]
            for r in week if isinstance(r, dict)], sorted(blocks)


def main(data_dir):
    today = dt.date.today().isoformat()
    raw_dir = os.path.join(data_dir, "raw", today)
    os.makedirs(raw_dir, exist_ok=True)
    log = []
    for name, url in SOURCES.items():
        path = os.path.join(raw_dir, f"{name}.{'json' if name == 'models' else 'html'}.gz")
        if os.path.exists(path):
            log.append(f"{name}: already collected")
            continue
        try:
            body = get(url)
        except Exception as e:  # keep going; the log records the failure
            log.append(f"{name}: FAILED {e!r}")
            continue
        with gzip.open(path, "wb") as f:
            f.write(body)
        if name == "models":
            ms = json.loads(body)["data"]
            append(os.path.join(data_dir, "models_prices.csv"),
                   ["collected", "id", "canonical_slug", "created", "prompt_price", "completion_price",
                    "cache_read_price", "context_length"],
                   [[today, m.get("id"), m.get("canonical_slug"), m.get("created"),
                     (m.get("pricing") or {}).get("prompt"), (m.get("pricing") or {}).get("completion"),
                     (m.get("pricing") or {}).get("input_cache_read"), m.get("context_length")] for m in ms])
            log.append(f"models: {len(ms)} rows")
        elif name == "ramp":
            rows = parse_ramp(body.decode("utf-8", "ignore"))
            append(os.path.join(data_dir, "ramp_index.csv"),
                   ["collected", "current_period", "metric", "current", "previous", "change"],
                   [[today] + r for r in rows])
            log.append(f"ramp: {len(rows)} metric rows")
        else:
            rows, keys = parse_rankings(body.decode("utf-8", "ignore"), os.path.join(raw_dir, "rankings_blocks.json.gz"))
            append(os.path.join(data_dir, "models_week_top20.csv"),
                   ["collected", "chart_date", "model_permaslug", "variant", "prompt_tokens", "completion_tokens",
                    "reasoning_tokens", "cached_tokens", "byok_prompt_tokens", "requests"],
                   [[today] + r for r in rows])
            log.append(f"rankings: {len(rows)} weekly top-20 rows; blocks {keys}")
    with open(os.path.join(data_dir, "collector.log"), "a") as f:
        f.write(f"{dt.datetime.now().isoformat(timespec='seconds')} " + "; ".join(log) + "\n")
    print("; ".join(log))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data")
