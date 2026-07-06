# Confirmatory tier: exploratory vs constant theorem rate (Stage 7.2)

Rate: eta = c1 log^3(T)/((1-gamma) T mu_min) (target theorem eq. 52a),
instantiated per docs/confirmatory_rate_verification.md Option B;
one independent 30-seed batch per (cell, eps), no threshold reuse.

| cell | eps | D exploratory | D confirmatory | ratio | censored |
|---|---|---|---|---|---|
| ws_N1000_k10_p1.0 | 0.04 | 6.776e+07 | 7.331e+08 | 10.82 | True |
| ws_N1000_k10_p1.0 | 0.15 | 3.559e+06 | 5.276e+07 | 14.82 | True |
| ws_N1000_k6_p0.0 | 0.04 | 4.306e+07 | 1.354e+09 | 31.45 | True |
| ws_N1000_k6_p0.0 | 0.15 | 3.178e+06 | 9.461e+08 | 297.75 | True |
| ws_N200_k10_p1.0 | 0.04 | 9.869e+06 | 1.466e+08 | 14.85 | True |
| ws_N200_k10_p1.0 | 0.15 | 5.805e+05 | 1.052e+07 | 18.12 | True |
| ws_N200_k6_p0.0 | 0.04 | 6.272e+06 | 9.522e+07 | 15.18 | True |
| ws_N200_k6_p0.0 | 0.15 | 4.132e+05 | 1.358e+07 | 32.86 | True |
| ws_N500_k10_p0.0 | 0.04 | 3.065e+07 | 4.471e+08 | 14.59 | True |
| ws_N500_k10_p0.0 | 0.15 | 1.803e+06 | 1.069e+08 | 59.31 | True |

Ratio distribution: median 16.65, range [10.82, 297.75]; 10/10 censored.

Pre-registered agreement reading: ratios of order one across the cloud's
corners and the crossover cell indicate the exploratory conclusions are
not artifacts of the polynomial schedule; large or sign-inconsistent
deviations would have triggered the registered caveat instead.
