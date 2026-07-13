#!/usr/bin/env bash
# Unattended close-out: waits for the extension sweeps to finish, then runs
# the final analyzers, regenerates paper assets, and commits everything.
# Safe to re-run; every step is idempotent. Log: results/close_out.log
set -u
cd /mnt/c/Users/steve/Downloads/Programming/WS_topology_proper
PY=~/venvs/qbound/bin/python
LOG=results/close_out.log

echo "close_out started $(date -Is)" >> "$LOG"
until [ "$(grep -c 'finished in' results/degree/sweep.log 2>/dev/null)" -ge 2 ]; do
    sleep 300
done
echo "sweeps complete $(date -Is)" >> "$LOG"

$PY scripts/analyze_skew_sweep.py       >> "$LOG" 2>&1
$PY scripts/analyze_degree_residual.py  >> "$LOG" 2>&1
$PY scripts/export_paper_assets.py      >> "$LOG" 2>&1

git rm -q --cached scripts/keep_awake.ps1 2>/dev/null
rm -f scripts/keep_awake.ps1
git add -A
git -c user.name="HaoshuiYu" -c user.email="Stevenyu0923@gmail.com" \
    commit -m "complete the exploratory extensions and refresh the paper assets" >> "$LOG" 2>&1
echo "CLOSE_OUT_DONE $(date -Is)" >> "$LOG"
