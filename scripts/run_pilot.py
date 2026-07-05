"""Stage 4 — GATE B pilot (spec: 3 cells x 5 seeds at gamma_base).

Cells: fastest WS (lowest forecast difficulty), median WS, hardest barbell
(highest t_mix). Per-cell sample cap = 3 x forecast (censoring rule), with the
forecast already truncated by the 20x-median single-cell cap.

Verifies, per prereg / spec Stage 4:
  (i)  both WS cells: error curves cross the ENTIRE eps-grid within cap;
  (ii) barbell: crosses at least the two loose eps values;
  (iii) no error floors above the tightest eps under the poly schedule.

Outputs: results/pilot/*.npz (one per run, manifest-tracked),
results/pilot/pilot_curves.png, docs/GATE_B_PACKET.md.
The Gate B verdict is recorded separately in docs/GATE_B_DECISION.md.
"""

from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

MEASURED_UPS = 34_296_878  # docs/microbenchmark.md
CAP_MULT = 3.0             # prereg censoring: cap per cell = forecast x 3


def pilot_cells() -> tuple[list[dict], dict]:
    import pandas as pd

    from qbound.harness.forecast import forecast
    from qbound.harness.grid import enumerate_cells, load_grid

    grid = load_grid(REPO / "configs/grids/main.yaml")
    cells = {c["cell_id"]: c for c in enumerate_cells(grid)}
    df = pd.read_csv(REPO / "results/design/mediators.csv")
    cell_meds = [
        {
            "cell_id": cid,
            "t_mix": float(sub["t_mix"].median()),
            "mu_min": float(sub["mu_min"].median()),
            "gamma": float(sub["gamma"].iloc[0]),
            "instances": int(sub["instances_budget"].iloc[0]),
            "seeds": int(sub["seeds_budget"].iloc[0]),
        }
        for cid, sub in df.groupby("cell_id")
    ]
    fc = forecast(cell_meds, eps_tight=0.04, updates_per_sec=MEASURED_UPS)
    rows = {r["cell_id"]: r for r in fc["cells"]}

    ws = sorted(
        (r for r in fc["cells"] if r["cell_id"].startswith("ws_")),
        key=lambda r: r["pred_samples_per_run"],
    )
    fastest = ws[0]
    median_ws = ws[len(ws) // 2]
    barbell = max(
        (r for r in fc["cells"] if r["cell_id"].startswith("barbell_")),
        key=lambda r: r["t_mix"],
    )
    chosen = []
    for role, row in [("fastest_ws", fastest), ("median_ws", median_ws),
                      ("hardest_barbell", barbell)]:
        t_cap = int(CAP_MULT * row["pred_samples_effective"])
        chosen.append(
            {
                "role": role,
                "cell": cells[row["cell_id"]],
                "t_cap": t_cap,
                "forecast_per_run": row["pred_samples_per_run"],
                "capped_by_20x_rule": bool(row["capped"]),
            }
        )
    return chosen, {"master_seed": grid["master_seed"]}


def _run_one(job):
    cell, role, t_cap, master_seed, seed_idx = job
    import numpy as np

    from qbound.exact import q_star
    from qbound.harness.grid import build_cell_instance
    from qbound.learn import checkpoint_grid, poly, run_qlearning
    from qbound.seeds import traj_seed

    dest = REPO / "results/pilot" / f"{cell['cell_id']}_seed{seed_idx}.npz"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        # results are append-only (global rule 5): never overwrite raw artifacts
        raise FileExistsError(
            f"{dest} already exists; move results/pilot/ aside before re-running"
        )
    g, mdp, r_bar = build_cell_instance(cell, 0, master_seed)
    qs = q_star(mdp, r_bar, cell["gamma"])
    cps = checkpoint_grid(t_cap)
    out = run_qlearning(
        mdp, r_bar, qs, cell["gamma"], poly(0.85), cps,
        traj_seed(master_seed, 0, seed_idx),
    )
    np.savez_compressed(
        dest, checkpoints=out["checkpoints"], errors=out["errors"],
        s0=out["s0"], t_cap=t_cap,
    )
    print(f"done {cell['cell_id']} seed={seed_idx} "
          f"final_err={out['errors'][-1]:.4f}", flush=True)
    return {
        "cell_id": cell["cell_id"], "role": role, "seed": seed_idx,
        "t_cap": t_cap, "final_error": float(out["errors"][-1]),
        "artifact": str(dest.relative_to(REPO)),
    }


def analyze(chosen, results, eps_grid):
    import numpy as np

    from qbound.learn import plateau_flag

    summary = {}
    for spec in chosen:
        cid = spec["cell"]["cell_id"]
        runs = [r for r in results if r["cell_id"] == cid]
        crossings = {eps: [] for eps in eps_grid}
        floors = []
        for r in runs:
            data = np.load(REPO / r["artifact"])
            errs, cps = data["errors"], data["checkpoints"]
            for eps in eps_grid:
                idx = np.argmax(errs <= eps)
                crossed = errs[idx] <= eps
                crossings[eps].append(int(cps[idx]) if crossed else None)
            if errs[-1] > min(eps_grid):
                floors.append(bool(plateau_flag(errs)))
        summary[cid] = {
            "role": spec["role"],
            "t_cap": spec["t_cap"],
            "crossings": crossings,
            "floor_flags_among_noncrossers": floors,
        }
    return summary


def verdicts(summary, eps_grid):
    eps_sorted = sorted(eps_grid, reverse=True)  # loose -> tight
    out = []
    ws_ok = True
    for cid, s in summary.items():
        if s["role"] in ("fastest_ws", "median_ws"):
            all_cross = all(
                all(c is not None for c in s["crossings"][eps]) for eps in eps_grid
            )
            ws_ok &= all_cross
    out.append(("(i) both WS cells cross entire eps-grid within cap", ws_ok))
    bb = next(s for s in summary.values() if s["role"] == "hardest_barbell")
    loose_ok = all(
        all(c is not None for c in bb["crossings"][eps]) for eps in eps_sorted[:2]
    )
    out.append(("(ii) barbell crosses the two loose eps values", loose_ok))
    no_floors = not any(
        any(s["floor_flags_among_noncrossers"]) for s in summary.values()
    )
    out.append(("(iii) no error floors above tightest eps", no_floors))
    return out


def figure(chosen, eps_grid):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=True)
    for ax, spec in zip(axes, chosen):
        cid = spec["cell"]["cell_id"]
        for seed in range(5):
            data = np.load(REPO / "results/pilot" / f"{cid}_seed{seed}.npz")
            ax.plot(data["checkpoints"], data["errors"], lw=0.9, alpha=0.8)
        for eps in eps_grid:
            ax.axhline(eps, color="gray", ls="--", lw=0.6)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(f"{spec['role']}\n{cid}")
        ax.set_xlabel("samples")
        ax.grid(True, which="both", alpha=0.2)
    axes[0].set_ylabel(r"$\|Q - Q^*\|_\infty$")
    fig.tight_layout()
    dest = REPO / "results/pilot/pilot_curves.png"
    fig.savefig(dest, dpi=130)
    print(f"wrote {dest}")


def main() -> None:
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    import yaml

    from qbound.harness.manifest import Manifest

    prereg = yaml.safe_load((REPO / "configs/preregistration.yaml").read_text())
    eps_grid = [float(e) for e in prereg["constants"]["eps_grid"]]

    chosen, info = pilot_cells()
    for spec in chosen:
        print(f"pilot cell [{spec['role']}]: {spec['cell']['cell_id']} "
              f"t_cap={spec['t_cap']:,} (forecast {spec['forecast_per_run']:.2e},"
              f" 20x-capped={spec['capped_by_20x_rule']})", flush=True)

    jobs = [
        (spec["cell"], spec["role"], spec["t_cap"], info["master_seed"], seed)
        for spec in chosen for seed in range(5)
    ]
    with ProcessPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(_run_one, jobs))

    manifest = Manifest(REPO / "results/pilot/runs.jsonl")
    for r in results:
        cfg = {"stage": "pilot", "cell_id": r["cell_id"], "seed": r["seed"],
               "instance": 0, "master_seed": info["master_seed"],
               "gamma": next(s["cell"]["gamma"] for s in chosen
                             if s["cell"]["cell_id"] == r["cell_id"]),
               "schedule": "poly0.85", "t_cap": r["t_cap"]}
        manifest.append(cfg, status="done", output_path=r["artifact"],
                        extra={"final_error": r["final_error"]})

    summary = analyze(chosen, results, eps_grid)
    checks = verdicts(summary, eps_grid)
    figure(chosen, eps_grid)

    lines = [
        "# GATE B packet — Stage 4 pilot results",
        "",
        f"3 cells x 5 seeds, gamma = 0.6, poly(0.85); cap = 3 x forecast, where the"
        f" forecast is first truncated by the 20x-median single-cell rule.",
        f"WS pilot cells are selected by F1-forecast difficulty (dominated by N*k at"
        f" tight eps), so both land at p=1.0; slow mixing is covered by the barbell.",
        f"Curves: results/pilot/pilot_curves.png · raw: results/pilot/*.npz",
        "",
        "## Spec Stage 4 checks",
        "",
    ]
    for label, ok in checks:
        lines.append(f"- {'PASS' if ok else 'FAIL'} — {label}")
    lines += ["", "## Crossing samples (per eps; list = 5 seeds; None = censored)", ""]
    for cid, s in summary.items():
        lines.append(f"### {cid} ({s['role']}, cap {s['t_cap']:,})")
        for eps, xs in s["crossings"].items():
            xs_str = ", ".join(f"{x:,}" if x else "None" for x in xs)
            lines.append(f"- eps={eps}: {xs_str}")
        if s["floor_flags_among_noncrossers"]:
            lines.append(
                f"- plateau flags among non-crossing runs: "
                f"{s['floor_flags_among_noncrossers']}"
            )
        lines.append("")
    dest = REPO / "docs/GATE_B_PACKET.md"
    dest.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {dest}")
    for label, ok in checks:
        print(f"  {'PASS' if ok else 'FAIL'} - {label}")


if __name__ == "__main__":
    main()
