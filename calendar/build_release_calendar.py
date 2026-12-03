"""Release calendar keyed on the demand panel (v2).

One row per model version that appears in the OpenRouter Datasets API top-50 panel
(`data/rankings_daily_top50.csv`; ":free" twins are folded into their paid model and flagged), plus
every model in the earlier catalog-based draft (`release_calendar_draft.csv`, from archived
/api/v1/models snapshots) for the frontier labs, so versions that never reached the top 50 still
have a row and can act as successors.

Columns, by source:
  panel     first/last day in the top 50, total tokens in the top 50, has_free_variant
  catalog   catalog listing date (`created`), first posted prices (draft + collector catalog)
  permaslug version_date: the date OpenRouter encodes in the permaslug (e.g. -20250929)
  AA        Artificial Analysis release_date, Intelligence Index, matched slug (nearest date)
  research  lab announcement / GA date with source and confidence (research/flagship_release_dates.csv),
            stealth endpoints that served the model (research/stealth_reveals.csv)
  derived   release_date (best available) and its source, line, tier, same-line successor,
            needs_review

release_date precedence: manual_dates.csv > lab announcement (research, high/medium confidence) > AA release_date >
permaslug version_date > catalog listing date > first day in top 50.

Usage: python3 -I build_release_calendar.py PROJECT_DIR
Writes PROJECT_DIR/calendar/release_calendar.csv and prints a summary.
"""
import collections
import csv
import datetime as dt
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_calendar import LINES as LINES_V1, VARIANT  # noqa: E402

FRONTIER = {"anthropic", "openai", "google", "x-ai", "deepseek", "qwen", "moonshotai", "z-ai", "minimax",
            "tencent", "xiaomi", "nvidia", "stepfun", "meta", "typesafe", "poolside", "upstage",
            "inclusionai", "mistralai", "baidu", "thinkingmachines", "meta-llama", "amazon"}

# Extra rules for labs that entered the panel in 2026 (first match wins; checked before v1 rules
# for these labs). Tier words: top / flash (cheap fast tier) / small / code.
LINES_V2 = [
    ("tencent", r"flash", "hy-flash"), ("tencent", r"hy\d", "hy"),
    ("xiaomi", r"flash", "mimo-flash"), ("xiaomi", r"omni", "mimo-omni"), ("xiaomi", r"pro", "mimo-pro"),
    ("xiaomi", r"mimo", "mimo"),
    ("nvidia", r"ultra", "nemotron-ultra"), ("nvidia", r"super", "nemotron-super"),
    ("nvidia", r"lightning|nano|bolt", "nemotron-small"),
    ("stepfun", r"flash", "step-flash"), ("stepfun", r"step-\d", "step"),
    ("typesafe", r"jev", "jev"),
    ("meta", r"muse-spark", "muse-spark"), ("meta", r"muse-", "muse-other"),
    ("poolside", r"laguna-xs", "laguna-small"), ("poolside", r"laguna", "laguna"),
    ("upstage", r"solar-pro", "solar-pro"), ("upstage", r"solar-mini", "solar-mini"),
    ("inclusionai", r"ring", "ring"), ("inclusionai", r"1t", "ling-top"), ("inclusionai", r"ling", "ling-flash"),
    ("mistralai", r"devstral|codestral", "mistral-code"), ("mistralai", r"magistral", "magistral"),
    ("mistralai", r"large|pixtral-large", "mistral-large"), ("mistralai", r"medium", "mistral-medium"),
    ("mistralai", r"small|ministral|nemo|tiny|7b|mixtral|saba|pixtral", "mistral-small-open"),
    ("baidu", r"ernie", "ernie"), ("thinkingmachines", r"inkling", "inkling"),
    ("meta-llama", r"llama-4", "llama-4"), ("meta-llama", r"llama-3", "llama-3"), ("meta-llama", r"llama-2|codellama", "llama-2"),
    ("amazon", r"premier|nova-pro|nova-2-pro", "nova-top"), ("amazon", r"nova", "nova-small"), ("amazon", r"ergo", "ergo"),
    ("google", r"gemini-\d+(\.\d+)?-(hydrogen|helium|lithium)", "gemini-codename"),
    ("openai", r"gpt-chat", "gpt-chat"),
    ("arcee-ai", r"trinity", "trinity"), ("nex-agi", r"nex-n", "nex"), ("dots-studio", r"dots", "dots"),
    ("cohere", r"north", "cohere-north"), ("cohere", r"command", "cohere-command"),
    ("particle-ai", r"particle", "particle"), ("perplexity", r"decider", "pplx-decider"),
    ("tngtech", r"chimera", "chimera"),
    ("qwen", r"qwen3(\.\d+)?-flash", "qwen-flash"),
    ("qwen", r"(qwen3(\.\d+)?|qwen2\.5|qwen-2(\.5)?|qwq)-?(\d+b|next|-a3b)|qwq|qwen-turbo|qwen-\d+b", "qwen-mid"),
]
EXCLUDE = re.compile(r"(:|embed|bge-|e5-|minilm|guard|moderation|tts|audio|image|lyria|banana|veo|imagen|toolcall)")
VARIANT2 = re.compile(r"(-(luna|terra|sol|astra)-pro|glm-\d+(\.\d+)?v(-|$)|-turbo|-base$|-speciale|-decisions|-customtools|learnlm|-vl$|-vl-|-omni|-ultraspeed|-fin$|-fin-|-sante|-vision|-contributor)")
TIER = re.compile(r"-(luna|terra|sol|astra)(-pro)?(?=$|-)")
DATE8 = re.compile(r"-(20\d{6})$")
DATE_DASHED = re.compile(r"-(20\d{2})-(\d{2})-(\d{2})$")
DATE_MMDD = re.compile(r"-(\d{2})-(\d{2})$|-(\d{4})$")
AA_SUFFIX = re.compile(r"-(non-reasoning-low-effort|non-reasoning|reasoning|thinking|adaptive|minimal|low|medium|high|xhigh|full)$")


def line_of(lab, mid):
    rest = mid.split("/", 1)[1]
    for rules in (LINES_V2, LINES_V1):
        for l, rx, name in rules:
            if l == lab and re.search(rx, rest):
                return name
    return ""


def version_date(slug, hint_year=None):
    m = DATE_DASHED.search(slug)
    if m:
        return "-".join(m.groups()), ""
    m = DATE8.search(slug)
    if m:
        s = m.group(1)
        if s[:4] < "2024":                 # e.g. nemotron-...-20230311 (typo in OpenRouter's slug)
            return "", "permaslug date implausible: " + s
        return f"{s[:4]}-{s[4:6]}-{s[6:]}", ""
    return "", ""


def core(slug):
    x = slug.split("/", 1)[1].replace(":free", "")
    x = DATE_DASHED.sub("", x)
    x = DATE8.sub("", x)
    x = re.sub(r"-(\d{2}-\d{2}|\d{4})$", "", x)          # qwen -04-28, mistral -2512
    return x


def norm(x):
    return x.replace(".", "-").lower()


def aa_keys(lab, cr):
    """Spellings Artificial Analysis may use for an OpenRouter core version."""
    base = {cr, re.sub(r"-preview$", "", cr), re.sub(r"-(it|001)$", "", cr),
            cr.replace("deepseek-chat-", "deepseek-"), cr + "-instruct"}
    m = re.match(r"claude-(\d+(?:\.\d+)?)-(opus|sonnet|haiku|fable)$", cr)   # claude-4.6-sonnet -> claude-sonnet-4-6
    if m:
        base.add(f"claude-{m.group(2)}-{m.group(1)}")
    base |= {f"{lab}-{b}" for b in list(base)}
    return {norm(b) for b in base}


def gen(c):
    """Generation key: core version without preview / experimental tags and their date codes."""
    return norm(re.sub(r"-(preview|exp|experimental)(-\d{2}-\d{2}|-\d{4})?$", "", c))


def load_csv(path):
    return list(csv.DictReader(open(path))) if os.path.exists(path) else []


def days(a, b):
    try:
        return abs((dt.date.fromisoformat(a) - dt.date.fromisoformat(b)).days)
    except ValueError:
        return 9999


def main(proj):
    cal_dir = os.path.join(proj, "calendar")
    data = os.path.join(proj, "data")
    panel = load_csv(os.path.join(data, "rankings_daily_top50.csv"))
    draft = load_csv(os.path.join(cal_dir, "release_calendar_draft.csv"))
    catalog = load_csv(os.path.join(data, "models_prices.csv"))
    aa = load_csv(os.path.join(data, "artificial_analysis", "aa_models_daily.csv"))
    research = {r["openrouter_permaslug"]: r for r in load_csv(os.path.join(cal_dir, "research", "flagship_release_dates.csv"))}
    reveals = load_csv(os.path.join(cal_dir, "research", "stealth_reveals.csv"))
    manual = {r["model_version"]: r for r in load_csv(os.path.join(cal_dir, "manual_dates.csv"))}

    # --- panel aggregates (fold :free into the paid model)
    P = collections.defaultdict(lambda: {"first": "9999", "last": "", "tok": 0.0, "free": False})
    for r in panel:
        s = r["model_permaslug"]
        if s == "other" or "/" not in s:
            continue
        k = s.split(":")[0]                       # :free, :thinking, :batch, :nitro ... are channels of one model
        p = P[k]
        p["first"], p["last"] = min(p["first"], r["date"]), max(p["last"], r["date"])
        p["tok"] += float(r["total_tokens"] or 0)
        p["free"] |= s.endswith(":free")
        if ":" in s and not s.endswith(":free"):
            p.setdefault("channels", set()).add(s.split(":", 1)[1])

    # --- catalog: listing date and prices by canonical slug (collector catalog first, then draft)
    C = {}
    for r in catalog:
        if r.get("canonical_slug") and r["canonical_slug"] not in C and not r["id"].endswith(":free"):
            created = dt.datetime.fromtimestamp(int(r["created"]), dt.timezone.utc).date().isoformat() if r.get("created") else ""
            pr = lambda v: round(float(v) * 1e6, 4) if v not in ("", None, "-1") else ""
            C[r["canonical_slug"]] = {"model_id": r["id"], "listed": created, "listed_source": "created",
                                      "prompt": pr(r.get("prompt_price")), "completion": pr(r.get("completion_price"))}
    for r in draft:
        k = r["canonical_slug"] or r["model_id"]
        if k not in C:
            C[k] = {"model_id": r["model_id"], "listed": r["listed"], "listed_source": r["listed_source"],
                    "prompt": r["prompt_usd_per_mtok"], "completion": r["completion_usd_per_mtok"]}

    # --- rows: panel models + draft rows for frontier labs not in the panel
    keys = set(P)
    for r in draft:
        k = r["canonical_slug"] or r["model_id"]
        if r["lab"] in FRONTIER and k not in keys and not EXCLUDE.search(k):
            keys.add(k)

    # --- AA index: base slug -> [(release_date, slug, index)]
    A = collections.defaultdict(list)
    seen_aa = set()
    for r in aa:
        if r["aa_slug"] in seen_aa:
            continue
        seen_aa.add(r["aa_slug"])
        b = r["aa_slug"]
        for _ in range(2):
            b = AA_SUFFIX.sub("", b)
        bases = {b, re.sub(r"-\d{4}$", "", b)}
        for x in bases:
            A[x].append((r["release_date"], r["aa_slug"], r["intelligence_index"]))

    # stealth reveals name an undated id (e.g. minimax/minimax-m3.1-flash); attach each to the earliest
    # model version with that id or that id plus a date suffix
    stealth_by_target = collections.defaultdict(list)
    for r in reveals:
        t = r.get("revealed_as_openrouter_id", "").strip()
        if r.get("confidence") not in ("confirmed", "likely") or not t:
            continue
        hits = sorted(k for k in keys if k == t or re.fullmatch(re.escape(t) + r"-(20\d{6}|20\d{2}-\d{2}-\d{2}|\d{2}-\d{2}|\d{4})", k))
        if hits:
            stealth_by_target[hits[0]].append(r)
        else:
            print("stealth target not in calendar:", r["stealth_id"], "->", t)

    rows = []
    for k in sorted(keys):
        lab = k.split("/")[0]
        if EXCLUDE.search(k):
            continue
        p = P.get(k)
        c = C.get(k, {})
        vd, vd_note = version_date(k)
        cr = core(k)
        # AA match: same base slug (with or without lab prefix / preview tag), nearest release date
        cands = []
        for q in aa_keys(lab, cr):
            cands += A.get(q, [])
        ref = vd or c.get("listed", "").replace("<= ", "") or (p["first"] if p else "")
        aa_m = min(cands, key=lambda z: days(z[0], ref)) if cands else None
        if aa_m and ref and days(aa_m[0], ref) > 120:
            aa_m = None                                   # same name, different generation
        had_code = k.split("/", 1)[1].replace(":free", "") != cr     # id carries its own date / version code
        is_prev = bool(re.search(r"preview|-exp", k))
        if aa_m and ref and (had_code or is_prev) and days(aa_m[0], ref) > 21 \
                and not (is_prev and "preview" in aa_m[1] or "exp" in aa_m[1]):
            aa_m = None                                   # generic AA entry for a specific dated version
        res = research.get(k, {})
        line = line_of(lab, k) if "/" in k else ""
        tier = (TIER.search(k).group(1) + (TIER.search(k).group(2) or "")) if TIER.search(k) else ""
        # best release date
        cand_dates = [
            (manual[k]["release_date"], "manual (manual_dates.csv)") if k in manual else (None, None),
            (res.get("official_release_date"), "lab announcement" + (f" ({res.get('confidence')})" if res else ""))
            if res.get("official_release_date") and res.get("confidence") in ("high", "medium") else (None, None),
            (aa_m[0] if aa_m else None, "Artificial Analysis"),
            (vd or None, "permaslug date"),
            (c.get("listed") if c.get("listed") and not c["listed"].startswith("<=") else None, "catalog listing"),
            (p["first"] if p and p["first"] > "2025-01-01" else None, "first day in top 50"),
        ]
        rd, rd_src = next(((d, s) for d, s in cand_dates if d), ("", ""))
        known = [d for d, _ in cand_dates[1:4] if d]
        spread = max((days(a, b) for a in known for b in known), default=0)
        st = stealth_by_target.get(k, [])
        review = []
        if not line and p and p["tok"] >= 1e12 and lab not in ("stealth", "openrouter"):
            review.append("no line")
        if spread > 7 and not rd_src.startswith(("lab announcement", "manual")):
            review.append(f"date sources differ by {spread}d (AA = announcement; permaslug/catalog = API listing)")
        if vd_note:
            review.append(vd_note)
        if lab in ("stealth", "openrouter"):
            line = "stealth"
            rv = next((r for r in reveals if r["stealth_id"] == k), None)
            if not rv or rv.get("confidence") not in ("confirmed", "likely"):
                review.append("stealth unmapped")
        rows.append({
            "model_version": k, "lab": lab, "line": line, "tier": tier, "core_version": cr,
            "variant_flag": bool(VARIANT.search(k) or VARIANT2.search(k)), "preview_flag": bool(re.search(r"preview|-exp|alpha|beta", k)),
            "release_date": rd, "release_date_source": rd_src,
            "lab_announcement_date": res.get("official_release_date", ""), "lab_preview_date": res.get("preview_date", ""),
            "lab_source_url": res.get("source_url", "") or manual.get(k, {}).get("source_url", ""), "lab_date_confidence": res.get("confidence", ""),
            "aa_release_date": aa_m[0] if aa_m else "", "aa_slug": aa_m[1] if aa_m else "",
            "aa_intelligence_index": aa_m[2] if aa_m else "",
            "permaslug_date": vd, "catalog_model_id": c.get("model_id", ""), "catalog_listed": c.get("listed", ""),
            "prompt_usd_per_mtok": c.get("prompt", ""), "completion_usd_per_mtok": c.get("completion", ""),
            "top50_first_day": p["first"] if p else "", "top50_last_day": p["last"] if p else "",
            "top50_tokens_T": round(p["tok"] / 1e12, 3) if p else "", "has_free_variant": p["free"] if p else "",
            "channels": "; ".join(sorted(p.get("channels", ()))) if p else "",
            "stealth_aliases": "; ".join(r["stealth_id"] for r in st),
            "stealth_first_day": min((P[r["stealth_id"]]["first"] for r in st if r["stealth_id"] in P), default=""),
            "lead_days_stealth_to_release": "", "same_line_successor": "", "successor_release_date": "",
            "needs_review": "; ".join(review),
        })
    # stealth lead and successors (within lab, line, tier; skip variants and same core version)
    for r in rows:
        if r["stealth_first_day"] and r["release_date"]:
            r["lead_days_stealth_to_release"] = (dt.date.fromisoformat(r["release_date"]) - dt.date.fromisoformat(r["stealth_first_day"])).days
    groups = collections.defaultdict(list)
    for r in rows:
        if r["line"] and r["line"] != "stealth" and r["release_date"]:
            groups[(r["lab"], r["line"], r["tier"])].append(r)
    for g in groups.values():
        g.sort(key=lambda r: r["release_date"])
        for i, r in enumerate(g):
            nxt = next((s for s in g[i + 1:] if not s["variant_flag"] and s["release_date"] > r["release_date"]
                        and (gen(s["core_version"]) != gen(r["core_version"])
                             or (s["permaslug_date"] and r["permaslug_date"] and days(s["permaslug_date"], r["permaslug_date"]) > 30
                                 and not r["preview_flag"] and not s["preview_flag"]))), None)
            if nxt:
                r["same_line_successor"], r["successor_release_date"] = nxt["model_version"], nxt["release_date"]
    rows.sort(key=lambda r: (r["release_date"] or "9999", r["model_version"]))
    out = os.path.join(cal_dir, "release_calendar.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    inpanel = [r for r in rows if r["top50_first_day"]]
    tokT = sum(float(r["top50_tokens_T"]) for r in inpanel)
    lined = sum(float(r["top50_tokens_T"]) for r in inpanel if r["line"] and r["line"] != "stealth")
    print(f"{len(rows)} rows ({len(inpanel)} in the top-50 panel); {sum(1 for r in rows if r['line'])} with a line; "
          f"panel tokens with a line: {lined / tokT:.1%}")
    print("release_date source:", dict(collections.Counter(r["release_date_source"].split(" (")[0] for r in rows)))
    print("AA matched (panel):", sum(1 for r in inpanel if r["aa_slug"]), "of", len(inpanel))
    print("needs_review:", sum(1 for r in rows if r["needs_review"]))


if __name__ == "__main__":
    main(sys.argv[1])
