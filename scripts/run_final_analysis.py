"""One-command final analysis, run after the gamma sweep and B' ladder finish.

Sequence (all registered procedures):
  1. aggregate the gamma sweep            -> results/gamma/results_gamma.csv
  2. global fits with free theta + profile -> docs/theta_profile.md
  3. pooled free-theta holdout (main + gamma rows, 20 folds) -> appended to same doc
  4. B' first-crossing table               -> docs/confirmatory_b2.md
  5. all six figures                       -> results/figures/

Refuses to start while either sweep is still running.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

PY = sys.executable


def sweeps_running() -> bool:
    out = subprocess.run(["pgrep", "-cf", "run_gamma_sweep|run_confirmatory"],
                         capture_output=True, text=True)
    return out.returncode == 0 and int(out.stdout.strip() or 0) > 0


def pooled_free_theta_holdout() -> None:
    import numpy as np
    import pandas as pd
    from numpy.random import SeedSequence

    from qbound.analysis.holdout import holdout_comparison

    main_df = pd.read_csv(REPO / "results/main/results_main.csv")
    gamma_df = pd.read_csv(REPO / "results/gamma/results_gamma.csv")
    cells = set(gamma_df["cell_id"].unique())
    shared = ["cell_id", "gamma", "eps", "t_mix", "mu_min", "t_cover",
              "difficulty", "censored"]
    df = pd.concat([main_df[main_df["cell_id"].isin(cells)][shared],
                    gamma_df[shared]], ignore_index=True)
    X = {k: df[k].to_numpy(dtype=float) for k in
         ("t_mix", "mu_min", "t_cover", "gamma", "eps")}
    out = holdout_comparison(
        X, df["difficulty"].to_numpy(dtype=float),
        df["censored"].to_numpy(dtype=bool), df["cell_id"].to_numpy(),
        SeedSequence(20260708), fix_theta=None,
    )
    lines = ["", "## Pooled free-theta holdout (main + gamma rows, 20 folds)", "",
             "| form | median rel. error |", "|---|---|"]
    for name, r in sorted(out.items(), key=lambda kv: kv[1]["median_rel_error"]):
        lines.append(f"| {name} | {r['median_rel_error']:.3f} |")
        print(f"free-theta holdout {name}: {r['median_rel_error']:.3f}", flush=True)
    with open(REPO / "docs/theta_profile.md", "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main() -> None:
    if sweeps_running():
        raise SystemExit("sweeps still running; retry when both have finished")
    for script in ("aggregate_gamma.py", "global_theta_fit.py"):
        print(f"=== {script} ===", flush=True)
        subprocess.run([PY, str(REPO / "scripts" / script)], check=True)
    print("=== pooled free-theta holdout ===", flush=True)
    pooled_free_theta_holdout()
    for script in ("analyze_confirmatory_b2.py", "make_figures.py"):
        print(f"=== {script} ===", flush=True)
        subprocess.run([PY, str(REPO / "scripts" / script)], check=True)
    print("final analysis complete", flush=True)


if __name__ == "__main__":
    main()
