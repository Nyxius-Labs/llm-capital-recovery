"""Check that every daily series is fresh; write data/HEALTH.txt and print one line.

OK when today's raw snapshot, Artificial Analysis snapshot and
Datasets API top-50 rows exist. Also lists any day in the last 30 with no raw snapshot.
Usage: python3 -I health_check.py DATA_DIR
"""
import csv
import datetime as dt
import os
import sys


def main(data):
    now = dt.datetime.now(dt.timezone.utc)
    want = now.date()  # runs right after the 06:17 collection
    problems = []
    if not os.path.isdir(os.path.join(data, "raw", want.isoformat())):
        problems.append(f"no OpenRouter/Ramp snapshot for {want}")
    if not os.path.exists(os.path.join(data, "artificial_analysis", "raw", f"{want}.json.gz")):
        problems.append(f"no Artificial Analysis snapshot for {want}")
    top50 = os.path.join(data, "rankings_daily_top50.csv")
    if os.path.exists(top50):
        last = max((r["date"] for r in csv.DictReader(open(top50))), default="")
        if last < (want - dt.timedelta(days=2)).isoformat():
            problems.append(f"Datasets API top-50 ends {last}")
    else:
        problems.append("no Datasets API top-50 file")
    start = dt.date(2026, 12, 2)
    missed = [d.isoformat() for d in (want - dt.timedelta(days=i) for i in range(30))
              if d >= start and not os.path.isdir(os.path.join(data, "raw", d.isoformat()))]
    line = (f"{now:%Y-%m-%dT%H:%M} " + ("OK" if not problems else "PROBLEM: " + "; ".join(problems))
            + (f" | days missed (last 30): {', '.join(missed)}" if missed else ""))
    with open(os.path.join(data, "HEALTH.txt"), "w") as f:
        f.write(line + "\n")
    print(line)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
