#!/usr/bin/env bash
# Detached launcher for the Stage 6 matched-pair runs (AM-2).
set -u
cd /mnt/c/Users/steve/Downloads/Programming/WS_topology_proper
mkdir -p results/matched
exec ~/venvs/qbound/bin/python scripts/run_matched_pairs.py >> results/matched/sweep.log 2>&1
