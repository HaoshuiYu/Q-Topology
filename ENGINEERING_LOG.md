# Engineering log

One entry per work block; written for a reader who was not present.

## 2026-07-02 — Scaffold + Stage 1 (graphs + exact layer)

Repo scaffold per spec layout, WSL2 env (`~/venvs/qbound`, py3.12/numpy2.4/numba0.66), CI,
seed hierarchy with CRN contract, manifest/executor skeleton. Stage 1 complete: WS
double-edge-swap constructor (degrees exactly k), barbell, lazy-kernel MDP, exact layer
(π to 1e−12 with iterative refinement, worst-case-TV t_mix via doubling+bisection, VI,
metrics incl. simulated t_cover). 29 acceptance tests green. Prereg DRAFTED (not frozen).
Crossover calc committed: γ_base=0.6 straddles all 4 ε crossovers; achievable t_mix
[7, 20,330]. Design decision: laziness lives in the transition outcome (spec 3.1) and VI
uses that same per-(s,a) kernel, so learner and exact layers share one chain definition
by construction.

## 2026-07-02 — Stage 2 build + GATE A packet

Calibration probe (60 WS points, 6 barbells) → tuned p-grid {0, 0.0005, 0.002, 0.01, 0.05,
1.0} (spec sanctions p tuning as free); barbell anchors (35,40)/(50,60)/(60,80), t_mix
34.5k/105k/201k. grid.py, forecast.py (F1, A=B=1, cap=20× median) + 5 tests. Full mediator
pass: 199 instances, results/design/mediators.csv. design_report.html: all four Gate A
criteria pass — corr=−0.152 (a); 2.4–3.2 decades t_mix at fixed (N,k) for N∈{500,1000} (b);
skew q=0.02 moves μ_min 1.50 decades (c); forecast within budget (d).

## 2026-07-04 — Stage 3 learning engine

learn/qlearn.py: single numba kernel per spec 3.1 — laziness on the transition outcome,
update fires on lazy steps, per-pair poly schedule, checkpointed ‖Q−Q*‖∞ on a 1.12-ratio
geometric grid. Inline xorshift128+ RNG seeded from the named hierarchy (bit-reproducible).
schedules.py: poly(ω) + constant_from_theorem placeholder (α = c1·min((1−γ)⁴ε², c2/t_mix))
— to be verified against Li et al. 2021 before the confirmatory tier. logging.py:
checkpoint grid + plateau detector. 7 acceptance tests green incl. the occupancy test
(TV(empirical visits, exact μ) < 2% at T=2e7) and brute-force convergence (6-node, 4e8
samples, error < 1e−3 all seeds). Microbenchmark: 34.3M updates/sec/core (6.9× the 5e6
target) → forecast refreshed at measured throughput: 10.4 core-h total. 41 tests green.
Decisions logged: action sampling via inverse-CDF search instead of the spec's alias-table
hint (identical distribution, O(k≤10)); start state s0 drawn uniformly from the traj seed
stream (prereg silent).

## 2026-07-04 — Prereg FREEZE + Stage 4 pilot (GATE B packet)

Gate A decided PASS (docs/GATE_A_DECISION.md, decisions D1–D4). Prereg frozen: status
FROZEN, budget 4000 core-h, crossover result recorded; sha256 e61f40a6... in
configs/PREREG_FREEZE, tag prereg-freeze. Pilot: 3 cells × 5 seeds (fastest
ws_N200_k6_p1.0, median ws_N500_k10_p1.0, hardest barbell_m60_L80): all three spec checks
pass — every run crossed the entire ε-grid (barbell: 34M samples vs its 7.3B cap), no
floors. Empirical difficulty sits ~5–100× below the A=B=1 forecast (tightness constants
≪ 1); the main sweep is compute-trivial. Curves show the expected qualitative signature:
the barbell's initial error plateau extends ~2 decades longer than fast-mixing cells.

## 2026-07-04 — GATE B review, corrections, decision

An independent adversarial review pass over the kernel, exact layer, pilot analysis,
harness, and interpretation found 3 defects, all fixed same day, none affecting pilot
numbers: checkpoint<1 validation gap in run_qlearning; pilot artifact overwrite risk (now
raises); pilot manifest configs missing master_seed/gamma/instance. CORRECTION of an
earlier entry: the two forecast-capped cells are skew_N500_k10_p0.05_q0.02 (3.84e9) +
barbell_m60_L80 (3.82e9), NOT "2 barbell cells" (m50_L60 = 1.44e9 < cap 2.44e9); verified
by recomputation, corrections appended to GATE_A_DECISION.md and crossover_report.md.
Amendment AM-1 drafted (criterion-b scope, budget timing, cap-rule composition) and later
appended to the prereg. GATE B: PASS recorded (docs/GATE_B_DECISION.md). 41 tests green.

## 2026-07-04 — Stage 5 build + main sweep launch

measure/difficulty.py: quantile-at-T (δ=0.1, ceil(0.9n)-th order statistic via numpy
inverted_cdf — prereg silent on interpolation, decision logged), bootstrap CIs over
instances, censored-at-cap handling. measure/censoring.py: cap = 3 × RAW F1 forecast per
frozen text (20×-median stays budget-only, per AM-1). executor.run_pending_parallel:
process pool, hash-keyed artifacts, skip-completed, artifact-before-done ordering, failures
recorded without stopping. scripts/run_main_sweep.py: 5,835 runs (36 WS + 3 barbell + 2
skew cells × instances × seeds), 14 workers, resumable. 47 tests green. Launched detached;
log at results/main/sweep.log.

## 2026-07-04 — Matched-pair infeasibility finding + analysis core

STRUCTURAL FINDING (Stage 6): the pre-registered barbell-vs-WS matched pairs are
infeasible in principle. Under the uniform policy μ(s,a)=1/(2|E|) on every graph (π
degree-proportional cancels 1/deg policy), so μ-matching = edge-count matching; at equal
|E| a barbell mixes 2–4× slower than the k=4 ring, and k=2 has no rewiring dial (connected
2-regular = cycle; swaps preserve isomorphism class — verified exactly: t_mix invariant in
s). Evidence + options in docs/MATCHED_PAIRS_PACKET.md; amendment AM-2 adopted: WS-vs-WS
pairs across k ∈ {6,10} at equal |E|, p tuned per side — search found 6/6 pairs, max
mediator error 4.9% (configs/grids/matched.yaml). Also built Stage 9 analysis core:
forms.py (F0–F3, θ free per A1), fits.py (censored Gaussian likelihood on log D,
multi-start, boundary-corrected F0-vs-F1 LR), holdout.py (20-fold stratified cell holdout),
matched.py (paired TOST). Identifiability guard: single-γ data refuses free-θ fits
(A/(1−γ)^θ confounded); θ=4 fallback per prereg. All tested on synthetic ground truth.

## 2026-07-04 — AM-2 adopted, main sweep complete, first-look results

AM-2 appended to the prereg (hash 49cf0ad1... recorded); matched-pair runs launched
detached (1,800 runs, ~3 core-h). MAIN SWEEP COMPLETE: 5,835/5,835, zero failures, ZERO
censored (cell, ε) observations. results_main.csv committed (164 rows). FIRST-LOOK (θ=4,
exploratory tier): F1 wins AIC (−227) AND the primary holdout (median rel err 12.6% vs
F0 13.2%, F3 14.9%, F2 95.6% — the leading-mixing form is decisively rejected). Burn-in
term: statistically unambiguous (LR p=5.4e-13) but economically tiny — fitted B/A ~250×
below the bound's implied placement; fitted burn-in share <2% at ε=0.3 falling to ~0 at
0.04; no cell in a 3.5-decade t_mix range is burn-in-dominated. Mediators predict held-out
difficulty within ~13% median. All numbers preliminary per guardrails (θ pinned,
exploratory schedule, claims await the registered final analysis).

## OPEN QUESTIONS / RESOLUTIONS

- Core-hour budget: no figure existed in Phase 0; 4,000 core-h committed at Gate A
  (decision D4, AM-1 records the timing). Measured forecast 10.4 core-h.
- Gate A criterion (b) scope: read as "at the (N,k) combos where ≥2 decades is physically
  achievable" (N=200 tops out at 1.87/1.69 even at p=0). Resolved as D2, recorded in AM-1.
- Barbell anchor height: spec's "1–2 decades above slowest WS" infeasible under the
  20×-median cap; anchors at 0.2–1.0 decade adopted (D3, corrected in GATE_A_DECISION.md).
- Confirmatory-tier constant rate: formula in learn/schedules.py is a parameterized
  placeholder; must be verified against the Li et al. 2021 theorem statement before
  Stage 7 runs.

## 2026-07-04 — Stage 6 analysis + registered transfer test

Matched pairs (AM-2 design): 11/24 (pair, eps) TOSTs formally equivalent; ALL 24 ratio
point-estimates inside the frozen margin (k6/k10 in [1.00, 1.23]); consistent small
systematic k-effect (~+10% harder at k=6) — mediators capture most but not all of the
degree split; n=5 instances limits TOST power at tight eps. Transfer test (AM-2 item 2):
F1 fit on the 36 WS cells predicts the held-out barbell family at 14.6% median rel err
(vs 12.6% within-family holdout) — cross-geometry extrapolation works; F0 30.9%, F3 26.3%,
F2 ~400x off. Full tables: docs/matched_analysis.md, docs/transfer_test.md,
results/matched/pair_table.csv.

## 2026-07-04 — Skew discrimination + theta-profile machinery

Stage 7.1 (data already in results_main.csv): starving one action (q=0.02) at fixed
(500,10,p=0.05) drops mu_min 32x and raises difficulty 6-7x across all eps — implied
mu_min exponent ~ -0.54. Table-size-only scaling (exponent 0) is decisively rejected;
pure 1/mu_min scaling (-1) is too strong on this slice: difficulty follows the rarest
pair's visit share sub-linearly here. Single cell, one skew level; exploratory guardrails
apply. Built + synthetic-verified profile-likelihood CI for theta (analysis/profile.py,
exclusion-statement phrasing enforced) and the gamma aggregation + global free-theta fit
scripts — both fire as soon as the gamma sweep (running detached) completes. 63 tests.

## 2026-07-04 — Corrections after figure inspection

Two prose claims in earlier entries overstated the committed tables (the tables were and
are correct). (1) "No cell is burn-in-dominated": WRONG — the fitted F1 burn-in share on
the barbell anchors is ~0.7 at eps=0.30, falling to ~0.04 at eps=0.04 (fig2); the correct
statement is that burn-in dominates only the slow-mixing anchors at loose eps, never
exceeds ~10% across the WS block, and falls with eps everywhere — the two-term signature
at a B-constant far below the bound's. (2) "All 24 matched-pair ratios inside the margin":
WRONG — pair 0 exceeds the margin at three eps values (ratio up to 1.37) and pair 2 at
eps=0.30 (fig4); ~20/24 point estimates lie inside, all exceedances in the +k=6 direction,
concentrated at the smallest pair and loose eps. Both corrections traced to summarizing
from partial terminal output instead of the artifacts; figures are now the review surface.

## 2026-07-06 — Standing decisions for the workshop cycle

Decided: the workshop submission reports completed results (main sweep, holdout, transfer,
matched pairs, skew, and — expected well before the deadline — the theta profile and the
schedule-overhead measurements), not the originally planned preliminary-snapshot framing;
claims stay inside the frozen templates with tier labels. Amendment AM-3 is pre-authorized
as drafted in docs/AM3_PACKET.md, pending only the B' numbers; it is appended to the prereg
once docs/confirmatory_b2.md exists. Venue selection on Jul 11 follows
docs/workshop_selection_rubric.md as committed.

## 2026-07-10 — FINAL ANALYSIS COMPLETE: theta result, B' overheads, data phase closed

Gamma sweep 4,200/4,200 (0 failed, 0 censored) -> results_gamma.csv (112 rows). Free-theta
global fit on 140 pooled observations across gamma in {0.45,...,0.85}: F1 best (AIC -17.4,
sigma 0.554). THETA PROFILE: minimum 3.0, 95% CI [2.8, 3.1]; registered claim: "the data
exclude theta <= 2.7 at 95% and theta >= 3.2; consistent with [2.8, 3.1]" — the target
theorem's quartic horizon exponent is excluded; measured dependence is ~cubic (a looseness
measurement in the horizon dimension; upper bounds are not contradicted). Pooled free-theta
holdout: F0 0.369 ~ F1 0.382, F3 0.387, F2 11.8 — burn-in no longer buys pooled held-out
accuracy (consistent with tiny B); gamma_base ranking and the B>0 LR stand. B' ladder:
eps=0.15 first crossings all at j=4, overhead 3.1-5.5x vs poly; eps=0.04 never crossed
within 256x (lower bounds ~15-45x). AM-3 packet finalized (docs/AM3_PACKET.md, dated
2026-07-10) — awaiting the paste. All six figures rendered; compendium updated to COMPLETE;
paper assets regenerated. ~16,300 runs total, zero failures, compute ~350 core-h of the
4,000 budget. The data phase of the project is closed.

## 2026-07-10 — Review-concern battery (CC-1..5)

CC-1 theta robustness: cell-cluster bootstrap (300 reps) CI [2.71, 3.25], P(theta>=4)
= 0.003; leave-one-gamma-out and relative-eps checks all EXCLUDE theta=4; exclusion
verdict SURVIVES. Nuances recorded in docs/theta_robustness.md: theta_rel = theta_abs - 2
identity reconciles the relative-eps check ([1.0,1.3] -> implied [3.0,3.3]); on the
gamma<=0.7 subset the profile minimum moves to ~0.75 (short lever + probable local-
exponent growth with gamma) while still excluding 4 by 2dNLL=253 — the exclusion is
range-robust, the point location is not; claims stay exclusion-only per the frozen
template. CC-2: B' multiplier baselines disambiguated (4^j x T0 vs overhead-vs-poly) in
md/tex/generator. CC-3: skew sweep raised to 9 instances/q and relaunched (top-up).
CC-4: second edge level |E|=3000 added to the degree sets (two-factor log k + log N
de-confounding in the analyzer; first-naming runs orphaned, analyzer skips). CC-5:
README finalized, np.float64 artifact fixed, probe relic deleted; keep-awake removal
and extension-result commits deferred until the top-up runs finish.

## 2026-07-10 — Provenance and collinearity checks (E1, E6)

E1: recomputed eq.-52a eta for all ten Option-B batches against manifest alphas — ratio
1.000000 everywhere (clip documented); B' stands, no rerun; two-paper disambiguation
(2102.06548 Thm 4 vs 2006.03041 Thm 1) appended to the verification doc. E6: the
materialized degree design was perfectly collinear (corr(log k, log N) = -1.000, single
|E| level); caught before the degree phase of the relaunch started; third edge level
|E|=6000 added -> projected corr -0.35 (VIF 1.1); analyzer already level-agnostic.

## 2026-07-19 — Drift assets integrated (fig6b)

Applied the pre-computed exploratory drift package verbatim from the external
archive: scripts/analyze_drift.py, docs/drift_analysis.md, fig6b (png+pdf), and
two local_exponents.json artifacts; docs/skew_analysis.md "Reading" corrected to
the measured ~-0.62 (CIs exclude 0 and -1) and docs/matched_analysis.md degree
section updated to the three-|E| de-confounded fit (a=-0.122, b=+0.146,
corr(a_hat,b_hat)=+0.33). Nothing recomputed — seeded outputs are canonical and
already cited by the manuscript; byte-compared against the archive, 63 tests
pass, PREREG_FREEZE untouched. Note for review: the two JSON artifacts sit under
results/*/artifacts/ which .gitignore excludes (artifacts/ rule), so they exist
on disk but are not in the commit. RESOLVED: convention stands, no force-add —
the artifacts regenerate deterministically via scripts/analyze_drift.py (seeded,
SEED=20260719), and the supplementary package will be a filesystem snapshot, so
the on-disk copies travel with it regardless of git tracking. Item closed.
