#!/usr/bin/env bash
# Detached launcher for the Stage 7.2 escalation B' ladder.
set -u
cd /mnt/c/Users/steve/Downloads/Programming/WS_topology_proper
exec ~/venvs/qbound/bin/python scripts/run_confirmatory_b2.py >> results/confirmatory/sweep.log 2>&1
