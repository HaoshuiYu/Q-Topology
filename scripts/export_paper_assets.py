"""Stage 10 support: export publication-ready assets from committed results.

Produces (no prose, numbers and machinery only):
  paper_assets/figures/*.pdf     vector versions of the paper figures
  paper_assets/tables/*.tex      booktabs LaTeX tables from the result CSVs
  paper_assets/refs.bib          core bibliography entries

Rerun any time; assets are regenerated from the current artifacts.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import pandas as pd

from qbound.analysis import figures as F

OUT = REPO / "paper_assets"

BIB = r"""@article{li2024qlearning,
  title={Is {Q}-learning minimax optimal? {A} tight sample complexity analysis},
  author={Li, Gen and Cai, Changxiao and Chen, Yuxin and Wei, Yuting and Chi, Yuejie},
  journal={Operations Research},
  volume={72}, number={1}, pages={222--236}, year={2024},
  note={arXiv:2102.06548}
}
@inproceedings{li2020async,
  title={Sample complexity of asynchronous {Q}-learning: Sharper analysis and variance reduction},
  author={Li, Gen and Wei, Yuting and Chi, Yuejie and Gu, Yuantao and Chen, Yuxin},
  booktitle={Advances in Neural Information Processing Systems},
  volume={33}, pages={7031--7043}, year={2020},
  note={arXiv:2006.03041}
}
@article{evendar2003learning,
  title={Learning rates for {Q}-learning},
  author={Even-Dar, Eyal and Mansour, Yishay},
  journal={Journal of Machine Learning Research},
  volume={5}, pages={1--25}, year={2003}
}
@article{qu2020finite,
  title={Finite-time analysis of asynchronous stochastic approximation and {Q}-learning},
  author={Qu, Guannan and Wierman, Adam},
  journal={Conference on Learning Theory},
  pages={3185--3205}, year={2020}
}
@article{beck2012error,
  title={Error bounds for constant step-size {Q}-learning},
  author={Beck, Carolyn L and Srikant, Rayadurgam},
  journal={Systems \& Control Letters},
  volume={61}, number={12}, pages={1203--1208}, year={2012}
}
@article{watts1998collective,
  title={Collective dynamics of `small-world' networks},
  author={Watts, Duncan J and Strogatz, Steven H},
  journal={Nature}, volume={393}, number={6684}, pages={440--442}, year={1998}
}
"""


def export_tables() -> None:
    tdir = OUT / "tables"
    tdir.mkdir(parents=True, exist_ok=True)

    # holdout comparison (theta = 4 tier)
    hf = REPO / "results/main/holdout_folds.csv"
    if hf.exists():
        df = pd.read_csv(hf)[["form", "median_rel_error"]]
        df.columns = ["Form", "Median rel. error (held-out)"]
        (tdir / "holdout.tex").write_text(
            df.to_latex(index=False, float_format="%.3f"), encoding="utf-8")

    # matched pairs
    pt = REPO / "results/matched/pair_table.csv"
    if pt.exists():
        df = pd.read_csv(pt)[["pair_id", "eps", "ratio_k6_over_k10",
                              "p_tost", "equivalent"]]
        df.columns = ["Pair", r"$\varepsilon$", r"$D_{k=6}/D_{k=10}$",
                      r"$p_{\mathrm{TOST}}$", "Equivalent"]
        (tdir / "matched_pairs.tex").write_text(
            df.to_latex(index=False, float_format="%.3f"), encoding="utf-8")

    # skew slice
    rm = pd.read_csv(REPO / "results/main/results_main.csv")
    sk = rm[rm["tags"] == "skew"][["policy", "eps", "mu_min", "difficulty"]]
    sk.columns = ["Policy", r"$\varepsilon$", r"$\mu_{\min}$", "Difficulty"]
    (tdir / "skew.tex").write_text(
        sk.to_latex(index=False, float_format="%.3g"), encoding="utf-8")

    # confirmatory floors + B' crossings when present
    for name, path, cols in [
        ("confirmatory_floors", REPO / "results/confirmatory/comparison.csv",
         ["cell_id", "eps", "d_exploratory", "ratio_conf_over_expl", "censored"]),
    ]:
        if path.exists():
            df = pd.read_csv(path)[cols]
            (tdir / f"{name}.tex").write_text(
                df.to_latex(index=False, float_format="%.3g"), encoding="utf-8")

    # B' ladder: first crossings with relative overhead; censored rows as bounds
    b2 = REPO / "results/confirmatory/b2_table.csv"
    if b2.exists():
        df = pd.read_csv(b2)
        expl = pd.read_csv(REPO / "results/main/results_main.csv").set_index(
            ["cell_id", "eps"])["difficulty"]
        rows = []
        for (cell, eps), sub in df.groupby(["cell_id", "eps"]):
            d_poly = expl.get((cell, eps), float("nan"))
            crossed = sub[sub["crossed"]]
            if len(crossed):
                d_theo = crossed["d_theorem_rate"].min()
                overhead = f"{d_theo / d_poly:.1f}x"
                d_str = f"{d_theo:.3g}"
            else:
                d_str = r">= {:.3g} (censored)".format(sub["t_cap"].max())
                overhead = r">= {:.0f}x".format(sub["t_cap"].max() / d_poly)
            rows.append({"cell": cell, r"$\varepsilon$": eps,
                         "$D$ (poly)": f"{d_poly:.3g}",
                         "$D$ (theorem rate)": d_str,
                         "overhead vs poly": overhead})
        caption = ("% Caption note: ladder rungs are 4^j x the Option-B base "
                   "budget T0 = 3x the F1 forecast at the target eps (j=4 = 256x "
                   "T0); the overhead column is measured against the POLYNOMIAL "
                   "schedule's difficulty at the same target, a different and "
                   "smaller baseline.\n")
        (tdir / "confirmatory_b2.tex").write_text(
            caption + pd.DataFrame(rows).to_latex(index=False), encoding="utf-8")

    # per-cell main results (appendix-scale)
    main = rm[["cell_id", "t_mix", "mu_min", "eps", "difficulty",
               "ci_lo", "ci_hi", "frac_converged"]]
    (tdir / "main_results_full.tex").write_text(
        main.to_latex(index=False, float_format="%.3g", longtable=True),
        encoding="utf-8")
    print(f"tables -> {tdir}")


def export_figures() -> None:
    fdir = OUT / "figures"
    fdir.mkdir(parents=True, exist_ok=True)
    for name, fn in [
        ("fig1_mediator_cloud", F.fig_cloud),
        ("fig2_burn_in_share", F.fig_burn_in_share),
        ("fig3_holdout", F.fig_holdout),
        ("fig4_matched_pairs", F.fig_matched_pairs),
        ("fig5_skew", F.fig_skew),
        ("fig6_theta_profile", F.fig_theta_profile),
    ]:
        fig = fn(REPO)
        if fig is None:
            print(f"{name}: skipped (data not yet available)")
            continue
        fig.savefig(fdir / f"{name}.pdf")
        print(f"wrote {fdir / (name + '.pdf')}")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "refs.bib").write_text(BIB, encoding="utf-8")
    export_tables()
    export_figures()
    print(f"assets -> {OUT}")


if __name__ == "__main__":
    main()
