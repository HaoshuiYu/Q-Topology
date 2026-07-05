# qbound — Q-Learning Sample-Complexity Testbed

Empirical measurement of asynchronous Q-learning sample-complexity scaling on graph-generated
MDPs (Watts–Strogatz-style near-regular graphs + barbell anchors). Implements
`PIPELINE_SPEC_PREF.md` (v1.1, including amendments A1–A3).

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

## Stage status

- [x] Session 1: repo scaffold, manifest/executor skeleton, CI
- [ ] Stage 1: graphs + exact layer (tests green)
- [x] Stage 2: GATE A — design gate + compute forecast
- [ ] Stage 3: learning engine
- [x] Stage 4: GATE B — pilot
- [ ] Stages 5–10 per spec
