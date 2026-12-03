#!/bin/sh
# Daily collection run (cron at 06:17 UTC and once after every reboot). Each step skips work
# already done today, so running it twice is safe. Output goes to data/cron.out.
DIR="$(cd "$(dirname "$0")/.." && pwd)"
DATA="$DIR/data"
PY=/usr/bin/python3
cd "$DIR/collector" || exit 1
echo "=== $(date -u +%Y-%m-%dT%H:%M:%S) run_daily"
# 1. OpenRouter catalog + rankings page blocks + Ramp AI Index
$PY -I collect_daily.py "$DATA" || echo "collect_daily FAILED ($?)"
# 2. OpenRouter Datasets API: extends the top-50, tool-calling and category series (about 14 requests)
if [ -f "$HOME/.config/openrouter/key" ]; then
  $PY -I backfill_datasets.py "$DATA" --key-file "$HOME/.config/openrouter/key" --budget 60 \
    | grep -v " rows$" || echo "backfill_datasets FAILED"
fi
# 3. Artificial Analysis prices, indices and release dates
if [ -f "$HOME/.config/artificialanalysis/key" ]; then
  $PY -I pull_artificial_analysis.py "$DATA" || echo "pull_artificial_analysis FAILED ($?)"
fi
# 4. Health line (also written to data/HEALTH.txt)
$PY -I health_check.py "$DATA"
