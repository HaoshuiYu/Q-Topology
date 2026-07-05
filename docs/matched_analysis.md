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
