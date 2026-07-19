# Matched-pair equivalence results (Stage 6, AM-2 design)

6 pairs x 4 eps = 24 TOST tests; margin [0.8, 1.25], alpha = 0.05;
paired over 5 instances with shared trajectory seed streams.

**11/24 (pair, eps) combinations declared equivalent.**

| pair | t_mix target | mu_min | eps | ratio k6/k10 | p_TOST | equivalent |
|---|---|---|---|---|---|---|
| 0 | 88 | 8.33e-04 | 0.3 | 1.283 | 0.6440 | no |
| 0 | 88 | 8.33e-04 | 0.15 | 1.373 | 0.9929 | no |
| 0 | 88 | 8.33e-04 | 0.08 | 1.283 | 0.6691 | no |
| 0 | 88 | 8.33e-04 | 0.04 | 1.146 | 0.0545 | no |
| 1 | 25 | 8.33e-04 | 0.3 | 1.172 | 0.0405 | YES |
| 1 | 25 | 8.33e-04 | 0.15 | 1.120 | 0.0481 | YES |
| 1 | 25 | 8.33e-04 | 0.08 | 1.172 | 0.2447 | no |
| 1 | 25 | 8.33e-04 | 0.04 | 1.120 | 0.0188 | YES |
| 2 | 544 | 3.33e-04 | 0.3 | 1.313 | 0.7772 | no |
| 2 | 544 | 3.33e-04 | 0.15 | 1.120 | 0.0188 | YES |
| 2 | 544 | 3.33e-04 | 0.08 | 1.070 | 0.0568 | no |
| 2 | 544 | 3.33e-04 | 0.04 | 1.199 | 0.2042 | no |
| 3 | 155 | 3.33e-04 | 0.3 | 1.199 | 0.2547 | no |
| 3 | 155 | 3.33e-04 | 0.15 | 1.146 | 0.0545 | no |
| 3 | 155 | 3.33e-04 | 0.08 | 1.146 | 0.0092 | YES |
| 3 | 155 | 3.33e-04 | 0.04 | 1.226 | 0.2229 | no |
| 4 | 1,392 | 2.08e-04 | 0.3 | 1.146 | 0.0545 | no |
| 4 | 1,392 | 2.08e-04 | 0.15 | 1.046 | 0.0185 | YES |
| 4 | 1,392 | 2.08e-04 | 0.08 | 1.046 | 0.0086 | YES |
| 4 | 1,392 | 2.08e-04 | 0.04 | 1.095 | 0.0377 | YES |
| 5 | 398 | 2.08e-04 | 0.3 | 1.095 | 0.0021 | YES |
| 5 | 398 | 2.08e-04 | 0.15 | 1.070 | 0.0134 | YES |
| 5 | 398 | 2.08e-04 | 0.08 | 1.120 | 0.0000 | YES |
| 5 | 398 | 2.08e-04 | 0.04 | 1.226 | 0.3375 | no |

Claim template (frozen prereg): equivalence within the margin supports the
mediators as sufficient statistics for difficulty across degree and local
structure at matched (t_mix, mu_min); non-equivalence quantifies the residual
structural dependence.

---

## EXPLORATORY extension: degree residuals across k in {6, 8, 10, 12}

Residuals vs the PRIMARY F1 fit (theta = 4, gamma_base tier; identical
deterministic refit of the 164-row dataset -- not a new specification).

| k | mean log-residual | sem | n |
|---|---|---|---|
| 6 | +0.1929 | 0.0147 | 120 |
| 8 | +0.0858 | 0.0161 | 120 |
| 10 | +0.0386 | 0.0145 | 120 |
| 12 | +0.0058 | 0.0139 | 120 |

Monotone decreasing in k: **YES** (slope of mean residual vs log k: -0.269).
Two-factor de-confounding (three |E| levels: {1500, 3000, 6000}; realized
design corr(log k, log N) = -0.416, VIF ~ 1.1 -- the repaired design after
the pre-compute collinearity catch): residual ~ a*log k + b*log N with
a = -0.122, CI [-0.157, -0.081] and b = +0.146, CI [0.133, 0.161]
(cell-cluster bootstrap, B = 4000, seeded), both excluding 0. The
bootstrap coefficient draws give corr(a_hat, b_hat) = +0.33 -- far from
the -1 that would mark a collinear ghost -- so the degree and size
effects are genuinely separated and a pure degree effect is claimable:
sparser graphs are harder at fixed size, ~12% per e-fold of k,
concentrated at tight eps.
Residual by eps (pooled): 0.04: +0.257, 0.08: +0.113, 0.15: +0.002, 0.3: -0.048.

| set | pair | ratio | p_TOST | equivalent |
|---|---|---|---|---|
| E1500_t0 | k6/k8 | 1.133 | 0.0002 | YES |
| E1500_t0 | k8/k10 | 1.040 | 0.0000 | YES |
| E1500_t0 | k10/k12 | 1.023 | 0.0000 | YES |
| E1500_t1 | k6/k8 | 1.101 | 0.0000 | YES |
| E1500_t1 | k8/k10 | 1.023 | 0.0000 | YES |
| E1500_t1 | k10/k12 | 1.040 | 0.0000 | YES |
| E3000_t0 | k6/k8 | 1.114 | 0.0000 | YES |
| E3000_t0 | k8/k10 | 1.064 | 0.0000 | YES |
| E3000_t0 | k10/k12 | 1.023 | 0.0000 | YES |
| E3000_t1 | k6/k8 | 1.126 | 0.0005 | YES |
| E3000_t1 | k8/k10 | 1.052 | 0.0000 | YES |
| E3000_t1 | k10/k12 | 1.035 | 0.0000 | YES |
| E6000_t0 | k6/k8 | 1.120 | 0.0000 | YES |
| E6000_t0 | k8/k10 | 1.058 | 0.0000 | YES |
| E6000_t0 | k10/k12 | 1.040 | 0.0000 | YES |
| E6000_t1 | k6/k8 | 1.083 | 0.0000 | YES |
| E6000_t1 | k8/k10 | 1.052 | 0.0000 | YES |
| E6000_t1 | k10/k12 | 1.040 | 0.0000 | YES |
