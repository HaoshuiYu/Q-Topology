"""EXPLORATORY extension: degree-residual study across k in {6, 8, 10, 12}.

The registered matched pairs (k=6 vs k=10) revealed a consistent ~+10%
difficulty penalty at lower degree. This extension builds matched SETS across
four degrees at equal |E| = 1500 (so N*k = 3000 and mu_min identical), with
p tuned per member to a common t_mix (max mediator mismatch 5%), at two t_mix
targets. Residuals are then computed against the SAME F1 fitted in the primary
analysis (no refit) to ask: is the penalty monotone in k, and where does it
concentrate? NOT part of the frozen design; labeled exploratory.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

# Two edge-count levels: at fixed |E|, N = 2|E|/k couples degree and size;
# the second level lets the analysis separate a k-effect from an N-effect.
EDGE_LEVELS = [1500, 3000, 6000]   # N = 2|E|/k; three levels -> corr(log k, log N)
                                   # ~ -0.35 (VIF 1.1) instead of -1.0 at one level
K_LEVELS = [6, 8, 10, 12]
TMIX_FRACTIONS = [0.7, 0.2]    # of the binding (k=12) ring ceiling per level
INSTANCES = 5
SEEDS = 30
WORKERS = 14
EPS_TIGHT = 0.04
GAMMA = 0.6
MASTER = 20260702
SEARCH_SEED = 20260710


def find_sets() -> list[dict]:
    import yaml
    from numpy.random import SeedSequence

    from qbound.graphs.matching import _ws_mediators, match_ws

    sets = []
    for n_edges in EDGE_LEVELS:
        mu = 1.0 / (2 * n_edges)
        n12 = round(2 * n_edges / 12)
        ring12, _ = _ws_mediators(n12, 12, 0, SeedSequence([SEARCH_SEED, n_edges, 12]))
        for fi, frac in enumerate(TMIX_FRACTIONS):
            si = f"E{n_edges}_t{fi}"
            target = frac * ring12
            members = {}
            for k in K_LEVELS:
                m = match_ws(target, mu, SeedSequence([SEARCH_SEED, n_edges, fi, k]),
                             k_candidates=(k,), verbose=True)
                if m is None:
                    print(f"set {si}: k={k} UNMATCHED at target {target:,.0f}", flush=True)
                    continue
                members[k] = {"n": m["n"], "k": k, "p": m["p"], "t_mix": m["t_mix"]}
                print(f"set {si} k={k}: n={m['n']} s={m['s']} t_mix={m['t_mix']:,} "
                      f"(err {m['tmix_rel_err']:.1%})", flush=True)
            sets.append({"set_id": si, "n_edges": n_edges,
                         "target_t_mix": float(target), "mu_min": mu,
                         "members": members})
    with open(REPO / "configs/grids/degree.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump({"master_seed": MASTER, "gamma": GAMMA,
                        "budget": {"instances": INSTANCES, "seeds": SEEDS},
                        "sets": sets}, f, sort_keys=False)
    return sets


def main() -> None:
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    from qbound.harness.executor import run_pending_parallel
    from qbound.harness.manifest import Manifest
    from qbound.measure.censoring import cell_cap
    from scripts.run_skew_sweep import run_one  # same policy-aware worker

    sets = find_sets()
    configs = []
    for s in sets:
        for k, mem in s["members"].items():
            t_cap = cell_cap(mem["t_mix"], s["mu_min"], GAMMA, EPS_TIGHT)
            for instance in range(INSTANCES):
                for seed in range(SEEDS):
                    configs.append({
                        "stage": "degree_sets",
                        "cell_id": f"degset{s['set_id']}_k{k}",
                        "params": {"n": mem["n"], "k": k, "p": mem["p"]},
                        "policy": {"kind": "uniform"},
                        "gamma": GAMMA, "instance": instance, "seed": seed,
                        "master_seed": MASTER, "schedule": "poly", "omega": 0.85,
                        "t_cap": int(t_cap), "t_mix": mem["t_mix"],
                        "mu_min_exact": s["mu_min"],
                    })
    total = sum(c["t_cap"] for c in configs)
    print(f"degree sets: {len(configs)} runs, {total:.2e} samples "
          f"(~{total / 3.43e7 / 3600:.0f} core-h)", flush=True)
    manifest = Manifest(REPO / "results/degree/runs.jsonl")
    t0 = time.time()
    counts = run_pending_parallel(
        manifest, configs, run_one, REPO / "results/degree/artifacts", WORKERS
    )
    print(f"finished in {(time.time() - t0) / 3600:.2f} h wall: {counts}", flush=True)


if __name__ == "__main__":
    main()
