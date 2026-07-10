# Results compendium — single source of truth for paper writing

As of 2026-07-10. COMPLETE — all registered analyses finished; no pending
results. Campaign totals: ~16,300 manifest-tracked runs, zero failures.

---

## 1. The question

Instance-dependent sample-complexity bounds for asynchronous Q-learning claim
difficulty is governed by the minimum state-action occupancy mu_min, the
mixing time t_mix, and the effective horizon 1/(1-gamma). No prior work
measures whether these functional forms track actual difficulty on instances
whose mediators are exactly known. This project pre-registered four candidate
forms and measured them on a controlled testbed.

## 2. Apparatus (all exact quantities verified by acceptance tests)

- **MDPs from graphs.** States = vertices; action j = j-th smallest neighbor
  (deterministic); transition = lazy move (stay w.p. 1/2 regardless of action);
  rewards Bernoulli with means ~ U[0,1] drawn per instance. Behavior policy
  uniform over actions (plus one skew slice, one action starved to q = 0.02).
- **Graph families.** Degree-preserving rewired ring lattices ("WS"):
  N in {200, 500, 1000} x k in {6, 10} x disorder p in
  {0, 0.0005, 0.002, 0.01, 0.05, 1.0} via s = round(p |E| 10) accepted
  double-edge swaps (degrees exactly k always). Barbell anchors (m, L) in
  {(35,40), (50,60), (60,80)} — two K_m cliques joined by an L-node path.
  41 cells total (36 WS + 3 barbell + 2 skew).
- **Exact mediators.** pi solved to L1 residual < 1e-12; under the uniform
  policy mu(s,a) = 1/(2|E|) for EVERY pair on every connected graph (structural
  identity; degree cancels). t_mix = worst-case-TV mixing time (threshold 1/4)
  by repeated squaring + integer bisection. Q* by value iteration to
  1e-12 (1-gamma)/(2 gamma). t_cover = median of 200 simulated walks.
  Mediator ranges: t_mix in [7, 201,445] (4.5 decades); mu_min in
  [1.0e-4, 8.3e-4] main grid (skew slice extends to 6.3e-6);
  corr(log t_mix, log mu_min) = -0.152 over the grid.
- **Learner.** Tabular asynchronous Q-learning, single compiled kernel;
  exploratory schedule alpha(s,a) = n(s,a)^-0.85 (per-pair); deterministic
  seed hierarchy, trajectory seeds shared across cells at equal
  (instance, seed) — paired comparisons by construction. Occupancy invariant
  verified: TV(empirical visit frequencies, exact mu) < 2% over 2e7 steps.
  Throughput 34.3M updates/sec/core (measured).
- **Difficulty measure.** D(eps) = smallest t at which the 90%-reliable error
  (ceil(0.9 n)-th order statistic of ||Q_t - Q*||_inf across seeds, pooled per
  instance) is <= eps; eps grid {0.30, 0.15, 0.08, 0.04}; budgets 5 instances
  x 30 seeds (WS), 3 x 15 (barbell); bootstrap CIs over instances; censoring
  cap = 3x the F1 forecast (A=B=1), censored observations enter fits as
  intervals, never dropped.

## 3. Methodology protocol (citable as a contribution)

- Pre-registration hash-frozen 2026-07-04 BEFORE any data run
  (configs/preregistration.yaml; sha256 e61f40a6..., tag prereg-freeze;
  freeze record configs/PREREG_FREEZE).
- Design gate (GATE A) passed on exact mediators before any learning run;
  pilot gate (GATE B) passed after an adversarial review that found and fixed
  3 defects (docs/GATE_A_DECISION.md, docs/GATE_B_DECISION.md).
- Dated amendments, never edits: AM-1 (interpretive clarifications; hash
  aef1ccd3...), AM-2 (matched-pair redesign + registered transfer test,
  adopted pre-data; hash 49cf0ad1...), AM-3 (confirmatory deliverable;
  pre-authorized, pending B' numbers; draft docs/AM3_PACKET.md).
- Registered claim guardrails: theta = exclusion statements only; form claims
  = predictive adequacy only ("best predicts held-out cells"), never "the true
  form"; tier labels (exploratory/confirmatory) mandatory.
- Campaign totals: ~16,000 manifest-tracked runs, zero failures, zero
  censored observations in the main tier; total compute well under the
  registered 4,000 core-hour budget.

## 4. Results (gamma_base = 0.6, theta fixed at 4 pending gamma sweep)

### 4.1 Candidate forms (frozen)
- F0 (null): D = A / (mu_min (1-gamma)^theta eps^2)
- F1 (target, Li et al. 2021 async refinement): F0's term
  + B t_mix / (mu_min (1-gamma))
- F2 (mixing-dominated): D = A t_mix / ((1-gamma)^theta eps^2)
- F3 (cover-time): D = A t_cover/(1-gamma) + C/(mu_min (1-gamma)^theta eps^2)

### 4.2 Primary inference — 20-fold stratified holdout (median rel. error)
| Form | Held-out error |
|---|---|
| F1 | **0.126** |
| F0 | 0.132 |
| F3 | 0.149 |
| F2 | 0.956 (rejected) |

AIC: F1 -227.0, F3 -219.2, F0 -178.3, F2 +503.5. Residual scatter (F1):
sigma = 0.298 on log D. Fitted F1: log A = -1.601, log B = -7.107.

### 4.3 The burn-in term — real but far lighter than the bound implies
- LR test F0 vs F1 (boundary-corrected): LR = 50.67, p = 5.4e-13.
- Fitted B/A sits ~250x below the bound's implied A=B=1 placement: the
  empirical two-term crossover is pushed ~2.4 decades beyond the theory's.
- Burn-in share of predicted difficulty falls with eps EVERYWHERE (the
  two-term signature). Magnitudes: barbell anchors ~0.7 at eps=0.30 down to
  ~0.04 at eps=0.04 (dominated at loose eps); WS block <= ~10% always;
  grid median <2% at 0.30, ~0 at 0.04.
- Tightness vs fitted F1: empirical D / prediction, median 1.016,
  [10%, 90%] = [0.814, 1.318].

### 4.4 Registered cross-family transfer (AM-2)
Fit on the 36 WS cells only, predict the 3 held-out barbell cells:
F1 median rel. error **0.146** (worst single observation 1.523) —
statistically comparable to within-family error (0.126). F0 0.309, F3 0.263,
F2 ~399x off. The mediators carry across geometry families for F1.

### 4.5 Matched pairs across degree (AM-2 design)
6 pairs, WS k=6 vs k=10 at equal |E| (equal mu_min AND table size), p tuned
per member to a common t_mix (max mediator mismatch 4.9%). TOST margin
[0.8, 1.25], alpha 0.05, n=5 paired instances:
- 11/24 (pair, eps) formally equivalent; ~20/24 ratio point-estimates inside
  the margin; ratios span [1.00, 1.37].
- Systematic pattern: k=6 members ~+10% harder throughout; exceedances
  concentrate at the smallest pair and loose eps. The mediators capture most
  but not all of the degree split.

### 4.6 Skew slice — what mu_min measures
Same graph, same N*k = 5000, one action starved to q=0.02: mu_min falls 32x,
difficulty rises 6.1-6.9x at every eps. Implied mu_min exponent ~ -0.54
(median across eps). Excludes table-size-only scaling (exponent 0); pure
1/mu_min (exponent -1) is too strong on this slice. Single cell, single skew
level; exploratory.

### 4.7 Structural impossibility (documented pre-data; drove AM-2)
Barbell-vs-WS mediator matching is impossible in principle: (i) uniform-policy
mu(s,a) = 1/(2|E|) makes mu-matching equal edge counts; (ii) at equal |E| a
barbell mixes 2-4x slower than any tunable WS graph (the k=4 ring is the
slowest with a working rewiring dial); (iii) k=2 is rigid — a connected
2-regular graph is a cycle, double-edge swaps preserve its isomorphism class
(verified exactly: t_mix invariant in swap count). Evidence tables:
docs/MATCHED_PAIRS_PACKET.md.

### 4.8 Confirmatory tier — the theorem's own schedule (Theorem 4, arXiv:2102.06548)
Rate eta = c1 log^3(T) / ((1-gamma) T mu_min) (verified verbatim against the
paper; instantiation Option B signed off: T = 3x forecast, c1 = 1, clip 0.5;
docs/confirmatory_rate_verification.md).
- Option B outcome: ALL 10 (cell, eps) batches censored — at realizable T the
  prescribed eta (0.22-0.5) floors the error above both targets. The theorem's
  schedule is calibrated to its own conservative sample sizes (~1e15 here) and
  is far less sample-efficient than the polynomial schedule at feasible scale.
  Floor ratios (lower bounds): 10.8x to 297x (results/confirmatory/comparison.csv).
- B' ladder result (registered escalation: T x 4^j until crossing, j <= 4):
  all five eps=0.15 batches first crossed at the TOP rung (j=4), overheads
  3.1x-5.5x vs the polynomial schedule at equal reliability; all five
  eps=0.04 batches NEVER crossed within the 256x ladder (overhead lower
  bounds ~15x-45x). Tables: docs/confirmatory_b2.md,
  results/confirmatory/b2_table.csv. Amendment AM-3 records the deliverable
  redefinition (docs/AM3_PACKET.md).

### 4.9 Horizon exponent theta (gamma sweep complete: 4,200 runs, 0 failures, 0 censored)
Pooled dataset: 7 cells x gamma in {0.45, 0.5, 0.6, 0.7, 0.85} x 4 eps =
140 observations. Free-theta global fits (theta = last param):
F1 [logA=-0.333, logB=-6.101, theta=2.974], sigma=0.554, AIC=-17.4 (best);
F3 AIC=-16.2; F0 AIC=+1.2; F2 AIC=+488.9.

**Registered claim (mandatory phrasing): "the data exclude theta <= 2.7 at
95% and theta >= 3.2; consistent with values in [2.8, 3.1]."**
Profile minimum theta = 3.0. Reference exponents from the bounds literature:
3, 4, 5 — the target theorem's 4 IS EXCLUDED: the measured horizon dependence
of actual difficulty is ~cubic, one full power below the bound's quartic.
(Interpretation guardrail: the theorem is an upper bound, so this is a
looseness measurement in the horizon dimension, not a contradiction. Notable
context: the same paper's SYNCHRONOUS |A|=1 result scales as (1-gamma)^-3.)

Pooled free-theta holdout (main + gamma rows, 20 folds, median rel. error):
F0 0.369, F1 0.382, F3 0.387, F2 11.8. Honest nuance for the paper: pooled
across gammas the forms strain equally (~37-39%) and the burn-in term no
longer buys held-out accuracy (F0 ~ F1), consistent with its tiny fitted
weight; the gamma_base-tier ranking (F1 best at 12.6%) and the LR evidence
that B > 0 stand unchanged. Figure: fig6_theta_profile.

## 5. Asset inventory (paths relative to repo root)

- Figures (PNG results/figures/, PDF paper_assets/figures/):
  fig1_mediator_cloud, fig2_burn_in_share, fig3_holdout, fig4_matched_pairs,
  fig5_skew, fig6_theta_profile (pending).
- LaTeX tables (paper_assets/tables/): holdout.tex, matched_pairs.tex,
  skew.tex, confirmatory_floors.tex, confirmatory_b2.tex (pending),
  main_results_full.tex (longtable appendix).
- Bibliography: paper_assets/refs.bib (Li et al. 2024/OR + 2020/NeurIPS,
  Even-Dar & Mansour 2003, Qu & Wierman 2020, Beck & Srikant 2012,
  Watts & Strogatz 1998).
- Data: results/main/results_main.csv (41 cells x 4 eps),
  results/main/holdout_folds.csv, results/matched/pair_table.csv,
  results/confirmatory/comparison.csv, results/design/mediators.csv
  (199 instances), results/gamma/results_gamma.csv (pending).
- Narrative records: ENGINEERING_LOG.md (dated, includes two corrections),
  gate decisions, amendment packets, docs/first_look.md,
  docs/matched_analysis.md, docs/transfer_test.md, docs/skew_analysis.md,
  docs/confirmatory_analysis.md, docs/crossover_report.md,
  docs/design_calibration.md, docs/workshop_selection_rubric.md.

## 6. Registered claim templates (write inside these)

- Horizon exponent: "the data exclude theta <= {a} at 95%; consistent with
  {b}" — exclusion only, no point claims.
- Forms: "Form {F} achieves median held-out relative error {x} vs {y} for
  {G}; the ranking is {stable/unstable} across folds." Predictive adequacy on
  this testbed; never "the true functional form".
- Burn-in: "At eps = {e}, the fitted burn-in term accounts for {s}% of
  predicted difficulty; the share {rises/falls} with eps as
  {consistent/inconsistent} with the two-term structure."
- Matched pairs: "Across {n} matched pairs, log-difficulty differences lie
  within [0.8, 1.25] for {m} pairs (TOST p < .05): the mediators are
  {sufficient/insufficient} statistics for difficulty on this family."
