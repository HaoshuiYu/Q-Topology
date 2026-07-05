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
