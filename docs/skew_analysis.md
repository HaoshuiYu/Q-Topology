# Skew analysis — EXPLORATORY mu_min exponent sweep (supersedes the
single-level slice below; registered slice retained for the record)

q in {0.20, 0.10, 0.05, 0.02, 0.01} x 3 instances at (N=500, k=10,
p=0.05), N*k fixed; mu_min exact per point (range ~2 decades).
Exponent = slope of log D vs log mu_min; 95% bootstrap CI over instances.

| eps | exponent | 95% CI | points | censored |
|---|---|---|---|---|
| 0.3 | -0.666 | [-0.683, -0.648] | 45 | 0 |
| 0.15 | -0.650 | [-0.679, -0.626] | 45 | 0 |
| 0.08 | -0.612 | [-0.628, -0.595] | 45 | 0 |
| 0.04 | -0.619 | [-0.642, -0.596] | 45 | 0 |

Reference exponents: 0 = table-size-only scaling; -1 = pure 1/mu_min scaling. EXPLORATORY (post-registration extension).

---

# Skew-slice discrimination (Stage 7.1)

Cell (N=500, k=10, p=0.05); mu_min uniform = 2.000e-04, skewed q=0.02 = 6.373e-06 (1.50 decades); N*k identical by construction.

| eps | D uniform | D skewed | ratio | implied mu_min exponent |
|---|---|---|---|---|
| 0.3 | 3.689e+05 | 2.533e+06 | 6.9x | -0.56 |
| 0.15 | 1.610e+06 | 1.105e+07 | 6.9x | -0.56 |
| 0.08 | 7.025e+06 | 4.306e+07 | 6.1x | -0.53 |
| 0.04 | 3.065e+07 | 1.879e+08 | 6.1x | -0.53 |

Median implied exponent: -0.54 (-1 = pure 1/mu_min scaling; 0 = table-size scaling).

Reading: an exponent near -1 says difficulty follows the rarest pair's
visit share, not the table size -- the predictors coincide everywhere
else in the grid and only this slice separates them.
