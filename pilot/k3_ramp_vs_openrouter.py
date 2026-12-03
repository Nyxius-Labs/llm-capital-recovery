"""K3: does OpenRouter's lab split track the wider business market (Ramp AI Index)?

Compares Anthropic's share of (Anthropic + OpenAI) in:
  - OpenRouter: monthly token share from the weekly top-9 panel (pilot_halflife.build_panel)
  - Ramp: "AI adoption" (share of businesses paying) and, where present, "Share of token spend/volume",
    from archived Ramp AI Index pages.
Only the within-closed-lab split is comparable: Ramp barely sees open-weight models.

Usage: python3 -I k3_ramp_vs_openrouter.py PILOT_OUT_DIR
"""
import collections
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "collector"))
from pilot_halflife import build_panel  # noqa: E402
from collect_daily import parse_ramp  # noqa: E402


def pct(x):
    try:
        return float(x.strip("%"))
    except ValueError:
        return None


def main(out):
    ramp = {}
    for p in sorted(glob.glob(os.path.join(out, "ramp_snaps", "*.html"))):
        rows = parse_ramp(open(p, errors="ignore").read())
        vals = {}
        for period, metric, cur, prev, chg in rows:
            for kind in ("AI adoption", "Share of token spend", "Share of token volume"):
                for labname in ("Anthropic", "OpenAI"):
                    if metric == f"{kind}: {labname}":
                        vals[(kind, labname)] = (period, pct(cur))
        res = {}
        for kind in ("AI adoption", "Share of token spend", "Share of token volume"):
            a, o = vals.get((kind, "Anthropic")), vals.get((kind, "OpenAI"))
            if a and o and a[1] is not None and o[1] is not None:
                res[kind] = (a[0], a[1] / (a[1] + o[1]))
        if res:
            ramp[os.path.basename(p)[:8]] = res
    panel = build_panel(os.path.join(out, "snaps"))
    orr = collections.defaultdict(lambda: collections.Counter())
    for w, d in panel.items():
        for k, v in d.items():
            orr[f"{w.year}-{w.month:02d}"][k.split("/")[0]] += v
    print("Anthropic share of (Anthropic+OpenAI)")
    print(f"{'snapshot':9} {'Ramp period':22} {'adoption':>9} {'spend':>7} {'volume':>7} | OpenRouter month  tokens")
    for snap, res in sorted(ramp.items()):
        period = next(iter(res.values()))[0]
        m = re.search(r"([A-Z][a-z]{2})[a-z]* (\d{4})", period)
        months = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7, "Aug": 8, "Sep": 9,
                  "Oct": 10, "Nov": 11, "Dec": 12}
        key = f"{m.group(2)}-{months[m.group(1)]:02d}" if m else ""
        c = orr.get(key)
        o = f"{c['anthropic'] / (c['anthropic'] + c['openai']):.1%}" if c and (c['anthropic'] + c['openai']) else "n/a"
        f = lambda k: f"{res[k][1]:.1%}" if k in res else "-"
        print(f"{snap:9} {period[:22]:22} {f('AI adoption'):>9} {f('Share of token spend'):>7} "
              f"{f('Share of token volume'):>7} | {key:8} {o:>8}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out")
