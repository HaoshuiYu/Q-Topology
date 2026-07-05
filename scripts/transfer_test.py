"""Registered cross-family transfer test (amendment AM-2, item 2).

Fit each candidate form on the WS block cells only (uniform policy), then
predict the barbell anchor cells as a fully held-out family. Reported as
median relative prediction error per form, alongside per-cell details.
theta fixed at 4 (single-gamma data; prereg fallback).

Writes docs/transfer_test.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import numpy as np
import pandas as pd

from qbound.analysis.fits import fit_form
from qbound.analysis.forms import FORMS

THETA_FALLBACK = 4.0


def main() -> None:
    df = pd.read_csv(REPO / "results/main/results_main.csv")
    train_df = df[df["tags"] == "main"]          # WS block, uniform policy
    test_df = df[df["family"] == "barbell"]      # held-out family

    def cols(d):
        return {k: d[k].to_numpy(dtype=float) for k in
                ("t_mix", "mu_min", "t_cover", "gamma", "eps")}

    X_tr, X_te = cols(train_df), cols(test_df)
    d_tr = train_df["difficulty"].to_numpy(dtype=float)
    c_tr = train_df["censored"].to_numpy(dtype=bool)
    d_te = test_df["difficulty"].to_numpy(dtype=float)

    lines = [
        "# Cross-family transfer test (registered, amendment AM-2)",
        "",
        f"Train: {train_df['cell_id'].nunique()} WS cells ({len(train_df)} obs). "
        f"Test: {test_df['cell_id'].nunique()} barbell cells ({len(test_df)} obs), fully held out.",
        "theta fixed at 4 (single gamma; prereg fallback).",
        "",
        "| form | median rel. error on barbells | worst obs |",
        "|---|---|---|",
    ]
    details = {}
    for name in FORMS:
        fit = fit_form(name, X_tr, d_tr, c_tr, fix_theta=THETA_FALLBACK)
        pred = FORMS[name]["predict"](fit["params"], X_te)
        rel = np.abs(pred - d_te) / d_te
        details[name] = (pred, rel)
        lines.append(f"| {name} | {np.median(rel):.3f} | {rel.max():.3f} |")
        print(f"{name}: median rel err {np.median(rel):.3f} (max {rel.max():.3f})", flush=True)

    best = min(details, key=lambda n: np.median(details[n][1]))
    lines += ["", f"## Per-observation detail ({best}, best form)", "",
              "| cell | eps | observed D | predicted D | rel. error |", "|---|---|---|---|---|"]
    pred, rel = details[best]
    for i, (_, r) in enumerate(test_df.iterrows()):
        lines.append(f"| {r['cell_id']} | {r['eps']} | {r['difficulty']:.3e} "
                     f"| {pred[i]:.3e} | {rel[i]:.3f} |")
    lines += [
        "",
        "Interpretation (frozen guardrails): low transfer error supports the mediators",
        "capturing difficulty across geometry families; large error quantifies what the",
        "mediators miss about clique-bottleneck structure. Preliminary until the",
        "registered final analysis.",
    ]
    (REPO / "docs/transfer_test.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote docs/transfer_test.md (best: {best})")


if __name__ == "__main__":
    main()
