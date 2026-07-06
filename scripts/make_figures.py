"""Render the paper figures to results/figures/ (spec Stage 9 figure list)."""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from qbound.analysis import figures as F

FIGS = [
    ("fig1_mediator_cloud", F.fig_cloud),
    ("fig2_burn_in_share", F.fig_burn_in_share),
    ("fig3_holdout", F.fig_holdout),
    ("fig4_matched_pairs", F.fig_matched_pairs),
    ("fig5_skew", F.fig_skew),
    ("fig6_theta_profile", F.fig_theta_profile),
]


def main() -> None:
    dest = REPO / "results/figures"
    dest.mkdir(parents=True, exist_ok=True)
    for name, fn in FIGS:
        fig = fn(REPO)
        if fig is None:
            print(f"{name}: skipped (data not yet available)")
            continue
        path = dest / f"{name}.png"
        fig.savefig(path, dpi=160)
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
