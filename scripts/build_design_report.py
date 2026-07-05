"""Stage 2.2 deliverable: design_report.html -- the GATE A decision packet.

Reads results/design/mediators.csv, evaluates the four pre-registered Gate A
criteria, renders the t_mix--mu_min cloud, the per-(N,k) range table, the
compute forecast (F1, A=B=1, tightest eps), and a skew-q sensitivity probe.

Usage:
    python scripts/build_design_report.py [--budget-core-hours 4000]
"""

from __future__ import annotations

import argparse
import base64
import io
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from qbound.harness.forecast import forecast

EPS_TIGHT = 0.04
UPDATES_PER_SEC_ASSUMED = 5e6   # prereg throughput target
THROUGHPUT_LABEL = "ASSUMED"    # overridden to MEASURED via --updates-per-sec


def cloud_figure(df: pd.DataFrame) -> str:
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    colors = {"main": "tab:blue", "anchor": "tab:red", "skew": "tab:green"}
    for tag, sub in df.groupby("tags"):
        ax.scatter(
            sub["t_mix"], sub["mu_min"], s=22, alpha=0.7,
            c=colors.get(tag, "gray"), label=tag,
        )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("t_mix (exact, worst-case TV)")
    ax.set_ylabel("mu_min (exact)")
    ax.set_title("Mediator cloud: every cell x instance")
    ax.legend()
    ax.grid(True, which="both", alpha=0.25)
    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png", dpi=120)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def gate_criteria(df: pd.DataFrame, fc: dict, budget: float) -> list[dict]:
    full = df[df["tags"].isin(["main", "anchor"])]
    corr = np.corrcoef(np.log10(full["t_mix"]), np.log10(full["mu_min"]))[0, 1]

    ranges = []
    for (n, k), sub in df[df["tags"] == "main"].groupby(["param_n", "param_k"]):
        decades = np.log10(sub["t_mix"].max() / sub["t_mix"].min())
        ranges.append((int(n), int(k), decades))
    max_decades = max(r[2] for r in ranges)

    skew = df[df["tags"] == "skew"]
    if len(skew):
        mu_u = skew[skew["policy"] == "uniform"]["mu_min"].median()
        mu_s = skew[skew["policy"] == "skewed"]["mu_min"].median()
        skew_decades = float(np.log10(mu_u / mu_s))
    else:
        skew_decades = float("nan")

    return [
        {
            "criterion": "(a) |corr(log t_mix, log mu_min)| <= 0.5 (full grid)",
            "value": f"corr = {corr:+.3f}",
            "passed": bool(abs(corr) <= 0.5),
        },
        {
            "criterion": ">= 2.0 decades t_mix at fixed (N,k) (b)",
            "value": "; ".join(f"({n},{k}): {d:.2f}" for n, k, d in sorted(ranges)),
            "passed": bool(max_decades >= 2.0),
        },
        {
            "criterion": "(c) skew moves mu_min >= 1 decade at fixed (N,k)",
            "value": f"{skew_decades:.2f} decades (uniform -> q=0.02)",
            "passed": bool(skew_decades >= 1.0),
        },
        {
            "criterion": f"(d) forecast <= budget ({budget:,.0f} core-h); cap = 20x median",
            "value": (
                f"{fc['core_hours']:,.1f} core-h at {fc['updates_per_sec_assumed']:.2e} up/s "
                f"({THROUGHPUT_LABEL}); {fc['n_capped_cells']} cell(s) hit the cap"
            ),
            "passed": bool(fc["core_hours"] <= budget),
        },
    ]


def skew_probe() -> list[dict]:
    """Exploratory: how far do q = 0.02 / 0.01 / 0.005 move mu_min on (500,10,p=.05)?"""
    from numpy.random import SeedSequence

    from qbound.exact import occupancy, stationary_distribution
    from qbound.graphs import ws_graph
    from qbound.mdp import build_mdp, skewed_policy, uniform_policy

    g = ws_graph(500, 10, 0.05, SeedSequence([20260702, 500, 10]))
    rows = []
    base = None
    for label, beta in [
        ("uniform", uniform_policy(g)),
        ("q=0.02", skewed_policy(g, 0.02)),
        ("q=0.01", skewed_policy(g, 0.01)),
        ("q=0.005", skewed_policy(g, 0.005)),
    ]:
        mdp = build_mdp(g, beta)
        pi = stationary_distribution(mdp.P_lazy)
        _, mu = occupancy(pi, mdp.beta, mdp.valid)
        if base is None:
            base = mu
        rows.append({"policy": label, "mu_min": mu,
                     "decades_vs_uniform": float(np.log10(base / mu))})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget-core-hours", type=float, default=4000.0,
                    help="committed core-hour budget (Gate A decision D4)")
    ap.add_argument("--updates-per-sec", type=float, default=None,
                    help="measured throughput from scripts/microbenchmark.py; "
                         "defaults to the prereg target (flagged ASSUMED)")
    ap.add_argument("--mediators", default="results/design/mediators.csv")
    ap.add_argument("--out", default="results/design/design_report.html")
    args = ap.parse_args()

    global THROUGHPUT_LABEL
    ups = UPDATES_PER_SEC_ASSUMED
    if args.updates_per_sec:
        ups = args.updates_per_sec
        THROUGHPUT_LABEL = "MEASURED"

    df = pd.read_csv(REPO / args.mediators)

    cell_meds = []
    for cell_id, sub in df.groupby("cell_id"):
        cell_meds.append(
            {
                "cell_id": cell_id,
                "t_mix": float(sub["t_mix"].median()),
                "mu_min": float(sub["mu_min"].median()),
                "gamma": float(sub["gamma"].iloc[0]),
                "instances": int(sub["instances_budget"].iloc[0]),
                "seeds": int(sub["seeds_budget"].iloc[0]),
            }
        )
    fc = forecast(cell_meds, EPS_TIGHT, ups)
    criteria = gate_criteria(df, fc, args.budget_core_hours)
    img = cloud_figure(df)
    sk = skew_probe()

    crit_rows = "\n".join(
        f"<tr class={'ok' if c['passed'] else 'fail'}><td>{c['criterion']}</td>"
        f"<td>{c['value']}</td><td>{'PASS' if c['passed'] else 'FAIL'}</td></tr>"
        for c in criteria
    )
    cells_sorted = sorted(fc["cells"], key=lambda r: -r["cell_total_samples"])
    cell_rows = "\n".join(
        f"<tr{' class=fail' if r['capped'] else ''}><td>{r['cell_id']}</td>"
        f"<td>{r['t_mix']:,.0f}</td><td>{r['mu_min']:.2e}</td>"
        f"<td>{r['pred_samples_per_run']:.2e}</td><td>{r['capped']}</td>"
        f"<td>{r['cell_total_samples']:.2e}</td>"
        f"<td>{r['cell_total_samples']/ups/3600:.2f}</td></tr>"
        for r in cells_sorted
    )
    skew_rows = "\n".join(
        f"<tr><td>{r['policy']}</td><td>{r['mu_min']:.3e}</td>"
        f"<td>{r['decades_vs_uniform']:.2f}</td></tr>"
        for r in sk
    )

    html = f"""<!doctype html><html><head><meta charset="utf-8">
<title>qbound design report — GATE A packet</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:1000px;margin:2rem auto;padding:0 1rem}}
table{{border-collapse:collapse;width:100%;margin:1rem 0;font-size:.9rem}}
td,th{{border:1px solid #ccc;padding:.35rem .6rem;text-align:left}}
tr.ok td{{background:#e8f5e9}} tr.fail td{{background:#ffebee}}
img{{max-width:100%}}
.note{{background:#fff8e1;padding:.8rem 1rem;border-left:4px solid #f9a825}}
</style></head><body>
<h1>Design report — GATE A decision packet</h1>
<p>Grid: configs/grids/main.yaml · mediators: {len(df)} instances / {df['cell_id'].nunique()} cells ·
forecast at eps = {EPS_TIGHT}, F1 with A=B=1.</p>

<h2>Pre-registered gate criteria</h2>
<table><tr><th>Criterion</th><th>Measured</th><th>Verdict</th></tr>{crit_rows}</table>
<p class="note">Throughput {ups:.2e} updates/s/core ({THROUGHPUT_LABEL}; prereg target 5e6,
see docs/microbenchmark.md). Core-hour budget: {args.budget_core_hours:,.0f}
(Gate A decision D4). Machine capacity reference:
16 cores x 24 h x 45 days ~ 17,000 core-h.</p>

<h2>Mediator cloud</h2>
<img src="data:image/png;base64,{img}">

<h2>Skew-q sensitivity (exploratory probe, one instance)</h2>
<table><tr><th>policy</th><th>mu_min</th><th>decades vs uniform</th></tr>{skew_rows}</table>

<h2>Per-cell forecast (sorted by cost)</h2>
<table><tr><th>cell</th><th>t_mix (med)</th><th>mu_min (med)</th>
<th>pred samples/run</th><th>capped</th><th>cell total samples</th><th>core-h</th></tr>
{cell_rows}</table>
</body></html>"""

    dest = REPO / args.out
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    print(f"wrote {dest}")
    for c in criteria:
        print(f"  {'PASS' if c['passed'] else 'FAIL'}: {c['criterion']} -> {c['value']}")
    print(f"  total forecast: {fc['core_hours']:,.0f} core-hours (assumed throughput)")


if __name__ == "__main__":
    main()
