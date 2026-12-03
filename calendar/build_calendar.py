"""Draft release calendar from archived OpenRouter /api/v1/models snapshots.

Every model ever listed gets: lab, product line (lab + tier), listing date (`created`, available
from Sept 2024; earlier models get the first snapshot they appear in), preview/stealth flags,
first posted prices, and the next model in the same product line (the same-lab successor).
Lines are assigned by keyword rules and MUST be hand-checked: see the needs_review column.

Usage: python3 -I build_calendar.py SNAPDIR OUT_CSV
"""
import csv
import datetime as dt
import glob
import json
import os
import re
import sys

LABS = {"anthropic", "openai", "google", "x-ai", "deepseek", "qwen", "moonshotai", "z-ai",
        "meta-llama", "mistralai", "minimax", "amazon", "xiaomi", "stepfun"}

# (lab, regex on model id, line). First match wins. Tier names: top / mid / small / code / reasoning.
LINES = [
    ("anthropic", r"instant", "claude-instant"), ("anthropic", r"fable", "claude-fable"),
    ("anthropic", r"claude-(v1|v2|1|2)", "claude-legacy"),
    ("anthropic", r"opus", "claude-opus"), ("anthropic", r"sonnet", "claude-sonnet"),
    ("anthropic", r"haiku", "claude-haiku"),
    ("openai", r"gpt-3\.5|davinci", "gpt-3.5"), ("openai", r"codex", "gpt-codex"), ("openai", r"(^|/)o\d(-pro)?($|-\d|-preview)", "o-series"),
    ("openai", r"o\d-mini", "o-mini"), ("openai", r"(nano)", "gpt-nano"), ("openai", r"mini", "gpt-mini"),
    ("openai", r"gpt-oss", "gpt-oss"), ("openai", r"gpt-(4|5|6)", "gpt-flagship"),
    ("google", r"palm", "palm"), ("google", r"gemma", "gemma"), ("google", r"lyria|banana|veo|imagen", ""),
    ("google", r"gemini-\d+(\.\d+)?-argon", "gemini-argon"), ("google", r"gemini-\d+(\.\d+)?-neon", "gemini-neon"),
    ("google", r"gemini-\d+(\.\d+)?-carbon", "gemini-carbon"), ("google", r"flash-lite", "gemini-flash-lite"),
    ("google", r"flash", "gemini-flash"), ("google", r"pro", "gemini-pro"),
    ("x-ai", r"code", "grok-code"), ("x-ai", r"mini|fast", "grok-fast"), ("x-ai", r"grok", "grok"),
    ("deepseek", r"r1", "deepseek-r1"), ("deepseek", r"flash", "deepseek-flash"),
    ("deepseek", r"(chat|v3|v4)", "deepseek-v"),
    ("qwen", r"coder", "qwen-coder"), ("qwen", r"(max|plus|235b|397b|\d+(\.\d+)?t-a\d+b|110b|72b)", "qwen-top"),
    ("moonshotai", r"kimi", "kimi"), ("z-ai", r"air|flash", "glm-small"), ("z-ai", r"glm", "glm"),
    ("minimax", r"minimax", "minimax"),
]
EXCLUDE = re.compile(r"(image|audio|tts|embed|search|vl-|-vl|moderation|realtime|guard|:free|:beta|:extended|:thinking|:online|:nitro|:floor|:batch)")
PREVIEW = re.compile(r"(preview|-exp|experimental|beta)")
VARIANT = re.compile(r"(-fast|-base|-32k|-vision|-customtools|-multi-agent|speciale|lyria|chatgpt-|-latest|-search|:exacto|-high|-low|-deep-research|-instruct$)")


def core_version(mid):
    """Model id without dates, preview tags and channel suffixes: the 'same model' key."""
    x = mid.split("/", 1)[1]
    x = re.sub(r"-(\d{4}-\d{2}-\d{2}|\d{8}|\d{4}|\d{2}-\d{2})(?=$|-)", "", x)
    x = re.sub(r"-(preview|exp|experimental|beta|chat|pro|latest|turbo-preview)(?=$|-)", "", x)
    x = re.sub(r"-(preview|exp)(-\d+)*$", "", x)
    return x


def line_of(lab, mid):
    for l, rx, name in LINES:
        if l == lab and re.search(rx, mid.split("/", 1)[1]):
            return name
    return ""


def main(snapdir, out):
    seen = {}
    for p in sorted(glob.glob(os.path.join(snapdir, "*.json"))):
        snap = os.path.basename(p)[:8]
        try:
            data = json.load(open(p))["data"]
        except (ValueError, KeyError):
            continue
        for m in data:
            mid = m["id"]
            r = seen.setdefault(mid, {"id": mid, "first_snapshot": snap, "created": None, "canonical_slug": "",
                                       "prompt_price": "", "completion_price": "", "last_snapshot": snap,
                                       "name": m.get("name", "")})
            r["last_snapshot"] = snap
            if m.get("created") and not r["created"]:
                r["created"] = m["created"]
            if m.get("canonical_slug") and not r["canonical_slug"]:
                r["canonical_slug"] = m["canonical_slug"]
            if not r["prompt_price"]:
                pr = m.get("pricing") or {}
                r["prompt_price"], r["completion_price"] = pr.get("prompt", ""), pr.get("completion", "")
    rows = []
    for r in seen.values():
        lab = r["id"].split("/")[0]
        if lab not in LABS or EXCLUDE.search(r["id"]):
            continue
        listed = (dt.datetime.fromtimestamp(int(r["created"]), dt.timezone.utc).date().isoformat()
                  if r["created"] else f"<= {r['first_snapshot'][:4]}-{r['first_snapshot'][4:6]}-{r['first_snapshot'][6:]}")
        rows.append({"lab": lab, "line": line_of(lab, r["id"]), "model_id": r["id"], "name": r["name"],
                     "canonical_slug": r["canonical_slug"], "listed": listed,
                     "listed_source": "created" if r["created"] else "first archived snapshot",
                     "preview_flag": bool(PREVIEW.search(r["id"])),
                     "prompt_usd_per_mtok": round(float(r["prompt_price"]) * 1e6, 4) if r["prompt_price"] not in ("", None, "-1") else "",
                     "completion_usd_per_mtok": round(float(r["completion_price"]) * 1e6, 4) if r["completion_price"] not in ("", None, "-1") else "",
                     "last_seen_snapshot": r["last_snapshot"]})
    key = lambda x: x["listed"].replace("<= ", "")
    rows.sort(key=lambda x: (x["lab"], x["line"], key(x)))
    for i, r in enumerate(rows):
        nxt = next((s for s in rows[i + 1:] if s["lab"] == r["lab"] and s["line"] == r["line"] and r["line"]
                    and not VARIANT.search(s["model_id"]) and key(s) > key(r)
                    and core_version(s["model_id"]) != core_version(r["model_id"])), None)
        r["same_line_successor"] = nxt["model_id"] if nxt else ""
        r["successor_listed"] = nxt["listed"] if nxt else ""
        r["stealth_or_preview_alias"] = ""   # fill by hand: code-named endpoints that served this model
        r["ga_date_from_lab"] = ""           # fill by hand: lab announcement / general availability
        r["variant_flag"] = bool(VARIANT.search(r["model_id"]))
        r["core_version"] = core_version(r["model_id"])
        r["needs_review"] = "line" if not r["line"] else ("date" if r["listed_source"] != "created" else "")
    rows.sort(key=lambda x: key(x))
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} model endpoints from {len(seen)} listed ids; "
          f"{sum(1 for r in rows if r['line'])} assigned to a product line")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
