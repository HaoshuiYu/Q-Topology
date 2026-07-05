# qbound — Q-Learning Sample-Complexity Testbed

Empirical measurement of asynchronous Q-learning sample-complexity scaling on graph-generated
MDPs (Watts–Strogatz-style near-regular graphs + barbell anchors). The full experimental
protocol is pre-registered in `configs/preregistration.yaml` (hash-frozen; see
`configs/PREREG_FREEZE`).

## Methodology contract

- **Pre-registration:** all analysis decisions are committed in `configs/preregistration.yaml`
  BEFORE the first sweep launches; the file is hash-frozen (`configs/PREREG_FREEZE`).
  Amendments are logged, dated, and never overwrite the frozen text.
- **Determinism:** every random object derives from a named seed hierarchy
  (`qbound/seeds.py`). Same seeds → bit-identical outputs.
- **Common random numbers:** trajectory seeds depend on (instance_index, seed_index) only —
  never on cell parameters — so cross-cell comparisons are paired.
- **Manifest-driven runs:** every run is a row in `runs.jsonl` keyed by config hash;
  the executor skips completed hashes (resumable, idempotent).
- **Tests are the contract:** each stage's acceptance tests must be green before the next
  stage begins. CI = `pytest`.

## Environment

Linux (WSL2 Ubuntu locally, ubuntu-latest in CI), Python ≥ 3.11.

```bash
python -m venv ~/venvs/qbound
source ~/venvs/qbound/bin/activate
pip install -e ".[dev]"
pytest -q
```

## Layout

```
qbound/
  seeds.py     seed hierarchy (master → graph/reward/traj seeds)
  graphs/      ws.py, barbell.py, matching.py
  mdp/         build.py (lazy kernel), rewards.py, policy.py
  exact/       stationary.py, tmix.py, value_iteration.py, metrics.py
  learn/       qlearn.py (numba core), schedules.py, logging.py
  measure/     difficulty.py, censoring.py
  harness/     grid.py, forecast.py, executor.py, manifest.py
  analysis/    forms.py, fits.py, holdout.py, matched.py, figures.py
tests/
configs/       preregistration.yaml, grids/*.yaml
scripts/       crossover_calc.py (Phase 0 notebook-equivalent)
docs/          design notes, gate decisions, decision log
```

## Pipeline status

- [x] Stage 1: graphs + exact layer
- [x] Stage 2: design gate (GATE A) + compute forecast
- [x] Stage 3: learning engine (occupancy invariant verified; 34M updates/s/core)
- [x] Stage 4: pilot (GATE B)
- [x] Stage 5: main sweep (5,835 runs; results/main/results_main.csv) + first-look fits
- [x] Stage 6 runs: matched pairs (amendment AM-2 design; analysis pending)
- [ ] Stage 7: skew slice + confirmatory constant-rate tier
- [ ] Stage 8: gamma subgrid
- [ ] Stage 9: final fits, holdout, figures (analysis freeze)
- [ ] Stage 10: paper
