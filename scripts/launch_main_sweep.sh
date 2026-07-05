#!/usr/bin/env bash
# Detached launcher for the Stage 5 main sweep. Keep this wsl.exe process alive
# until the sweep completes (invoked hidden via Start-Process from Windows).
set -u
cd /mnt/c/Users/steve/Downloads/Programming/WS_topology_proper
mkdir -p results/main
exec ~/venvs/qbound/bin/python scripts/run_main_sweep.py >> results/main/sweep.log 2>&1
