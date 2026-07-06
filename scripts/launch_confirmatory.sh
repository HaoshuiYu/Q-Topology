#!/usr/bin/env bash
# Detached launcher for the Stage 7.2 confirmatory tier (signed-off rate).
set -u
cd /mnt/c/Users/steve/Downloads/Programming/WS_topology_proper
mkdir -p results/confirmatory
exec ~/venvs/qbound/bin/python scripts/run_confirmatory.py --signed-off >> results/confirmatory/sweep.log 2>&1
