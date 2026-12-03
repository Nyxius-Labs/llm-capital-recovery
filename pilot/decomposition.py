"""Pilot K2 and the treadmill decomposition on the weekly top-9 panel.

(1) K2: half-life of a product line (all versions of e.g. claude-sonnet summed) vs half-life of
    its individual versions. Ratio >= 2 supports the treadmill framing.
(2) Where lost share goes: for each version, between its peak month and the month its share
    first falls below half, compare its share loss with the share gained by (a) other versions
    of the same product line, (b) other models of the same lab, (c) other labs and "Others".

Exploratory only: top-9 data, so lines are lower bounds and small models hide in "Others".
Usage: python3 -I decomposition.py PILOT_OUT_DIR CALENDAR_DIR
"""
import collections
import csv
import math
import os
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, sys.argv[2] if len(sys.argv) > 2 else "../calendar")
from pilot_halflife import build_panel  # noqa: E402
from build_calendar import line_of  # noqa: E402

TOP_LINES = {"claude-sonnet", "claude-opus", "gpt-flagship", "gemini-pro", "gemini-flash", "grok",
             "deepseek-v", "deepseek-r1", "o-series", "qwen-top", "kimi", "glm"}


def monthly_shares(panel):
    weeks = sorted(panel)
    months = sorted({(w.year, w.month) for w in weeks})
    tot = collections.Counter()
    by = collections.defaultdict(collections.Counter)
    for w in weeks:
        ym = (w.year, w.month)
        for k, v in panel[w].items():
            tot[ym] += v
            by[k][ym] += v
    return months, {k: {ym: c[ym] / tot[ym] for ym in months} for k, c in by.items()}


def halflife(series, months):
    """Months from the peak month (excluding the first two panel months) to the first month below
    half of peak; None if censored."""
    cand = [(ym, s) for ym, s in series.items() if ym > months[1] and s > 0]
    if not cand:
        return None, None
    peak_ym, peak = max(cand, key=lambda x: x[1])
    after = [ym for ym in months if ym > peak_ym]
    for i, ym in enumerate(after):
        if series[ym] < 0.5 * peak:
            return peak_ym, i + 1
    return peak_ym, None


def main(out_dir, cal_dir):
    panel = build_panel(os.path.join(out_dir, "snaps"))
    months, share = monthly_shares(panel)
    lab = lambda m: m.split("/")[0]
    line = lambda m: line_of(lab(m), m) if "/" in m else ""

    # (1) K2
    line_share = collections.defaultdict(lambda: collections.Counter())
    for m, s in share.items():
        if line(m) in TOP_LINES:
            for ym, v in s.items():
                line_share[(lab(m), line(m))][ym] += v
    rows = []
    print("Product line half-life vs median version half-life (months; None = never fell below half):")
    for (lb, ln), s in sorted(line_share.items()):
        _, lhl = halflife(s, months)
        vers = [m for m in share if lab(m) == lb and line(m) == ln]
        vhl = [h for h in (halflife(share[m], months)[1] for m in vers) if h]
        vmed = st.median(vhl) if vhl else None
        span = sum(1 for ym in months if s[ym] > 0)
        rows.append(dict(lab=lb, line=ln, versions_in_top9=len(vers), months_present=span,
                         line_halflife=lhl, version_halflife_median=vmed))
        print(f"  {lb:11} {ln:14} versions={len(vers):2} months={span:2} line_hl={str(lhl):5} version_median={vmed}")
    with open(os.path.join(out_dir, "k2_lines.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # (2) decomposition
    drows = []
    for m in share:
        if line(m) not in TOP_LINES:
            continue
        peak_ym, hl = halflife(share[m], months)
        if not hl:
            continue
        end = [ym for ym in months if ym > peak_ym][hl - 1]
        loss = share[m][peak_ym] - share[m][end]
        d = lambda keep: sum(share[k][end] - share[k][peak_ym] for k in share if k != m and keep(k))
        same_line = d(lambda k: lab(k) == lab(m) and line(k) == line(m))
        same_lab_other = d(lambda k: lab(k) == lab(m) and line(k) != line(m))
        rivals = d(lambda k: k == "Others" or lab(k) != lab(m))
        drows.append(dict(model=m, lab=lab(m), line=line(m), peak=f"{peak_ym[0]}-{peak_ym[1]:02d}",
                          end=f"{end[0]}-{end[1]:02d}", share_lost=round(loss, 4),
                          gain_same_line=round(same_line, 4), gain_same_lab_other=round(same_lab_other, 4),
                          gain_rivals_and_others=round(rivals, 4)))
    with open(os.path.join(out_dir, "decomposition.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(drows[0]))
        w.writeheader()
        w.writerows(drows)
    L = sum(r["share_lost"] for r in drows)
    pos = lambda x: max(x, 0)
    gs = sum(pos(r["gain_same_line"]) for r in drows)
    gl = sum(pos(r["gain_same_lab_other"]) for r in drows)
    gr = sum(pos(r["gain_rivals_and_others"]) for r in drows)
    print(f"\nDecomposition over {len(drows)} top-line versions with an observed half-life:")
    print(f"  total share lost {L:.3f}; positive gains: same line {gs:.3f} ({gs/(gs+gl+gr):.0%}), "
          f"same lab other lines {gl:.3f} ({gl/(gs+gl+gr):.0%}), rivals+Others {gr:.3f} ({gr/(gs+gl+gr):.0%})")
    for r in sorted(drows, key=lambda r: r["peak"]):
        print(f"  {r['model'][:40]:40} {r['peak']}->{r['end']} lost {r['share_lost']:.3f} "
              f"same-line {r['gain_same_line']:+.3f} lab-other {r['gain_same_lab_other']:+.3f} rivals {r['gain_rivals_and_others']:+.3f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out", sys.argv[2] if len(sys.argv) > 2 else "../calendar")
