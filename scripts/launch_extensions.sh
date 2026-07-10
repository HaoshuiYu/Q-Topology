#!/usr/bin/env bash
# Detached launcher for the two exploratory extensions (skew sweep, then
# degree sets — sequential so each gets the full worker pool).
set -u
cd /mnt/c/Users/steve/Downloads/Programming/WS_topology_proper
mkdir -p results/skew results/degree
~/venvs/qbound/bin/python scripts/run_skew_sweep.py >> results/skew/sweep.log 2>&1
exec ~/venvs/qbound/bin/python scripts/run_degree_sets.py >> results/degree/sweep.log 2>&1
