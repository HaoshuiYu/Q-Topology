# Confirmatory B': first crossings under the theorem rate

Smallest ladder T whose 90%-quantile crosses each eps; compared with the
exploratory (poly-schedule) difficulty for the same cell and eps.

TWO DISTINCT MULTIPLIERS -- baselines stated explicitly:
(1) ladder rungs are 4^j x the Option-B base budget T0 = 3 x the F1
forecast at the target eps (so j=4 means 256 x T0);
(2) the 'overhead' column compares the theorem-rate first-crossing
sample count against the POLYNOMIAL schedule's measured difficulty at
the same (cell, eps) -- a different, smaller baseline. E.g. a j=4
crossing can be 256x T0 yet only ~5x the polynomial difficulty.

| cell | eps | D poly (exploratory) | first-crossing D (theorem rate) | overhead |
|---|---|---|---|---|
| ws_N1000_k10_p1.0 | 0.15 | 3.559e+06 | 1.739e+07 | 4.9x |
| ws_N1000_k6_p0.0 | 0.15 | 3.178e+06 | 9.869e+06 | 3.1x |
| ws_N200_k10_p1.0 | 0.15 | 5.805e+05 | 3.178e+06 | 5.5x |
| ws_N200_k6_p0.0 | 0.15 | 4.132e+05 | 1.610e+06 | 3.9x |
| ws_N500_k10_p0.0 | 0.15 | 1.803e+06 | 8.812e+06 | 4.9x |
| ws_N1000_k10_p1.0 | 0.04 | - | never crossed within the ladder | - |
| ws_N1000_k6_p0.0 | 0.04 | - | never crossed within the ladder | - |
| ws_N200_k10_p1.0 | 0.04 | - | never crossed within the ladder | - |
| ws_N200_k6_p0.0 | 0.04 | - | never crossed within the ladder | - |
| ws_N500_k10_p0.0 | 0.04 | - | never crossed within the ladder | - |

Reading: the overhead column is the empirical price of the theorem's
constant-rate schedule relative to the polynomial schedule at equal
reliability; 'never crossed' rows bound it below by the largest ladder T.
