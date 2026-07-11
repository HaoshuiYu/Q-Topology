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

All registered stages complete (~16,000 manifest-tracked runs, zero failures):
graphs + exact layer; design gate; learning engine (occupancy invariant
verified); pilot gate; main sweep (results/main/results_main.csv); matched
pairs (amendment AM-2 design); skew slice; confirmatory constant-rate tier
(deliverable per amendment AM-3); gamma subgrid + free-theta profile; final
fits, holdout, and figures. See docs/RESULTS_COMPENDIUM.md for the complete
results summary and docs/theta_robustness.md for sensitivity checks.
Exploratory extensions (skew q-sweep, degree residuals) are labeled as such
in their result documents.
