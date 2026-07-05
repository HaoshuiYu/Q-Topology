#!/usr/bin/env bash
# Detached launcher for the Stage 8 gamma subgrid.
set -u
cd /mnt/c/Users/steve/Downloads/Programming/WS_topology_proper
mkdir -p results/gamma
exec ~/venvs/qbound/bin/python scripts/run_gamma_sweep.py >> results/gamma/sweep.log 2>&1
