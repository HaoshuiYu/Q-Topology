# GATE B packet — Stage 4 pilot results

3 cells x 5 seeds, gamma = 0.6, poly(0.85); cap = 3 x forecast, where the forecast is
first truncated by the 20x-median single-cell rule. WS pilot cells are selected by
F1-forecast difficulty (dominated by N*k at tight eps), so both land at p=1.0; slow
mixing is covered by the barbell (t_mix ~201k, ~10x beyond the slowest WS cell).
Curves: results/pilot/pilot_curves.png · raw: results/pilot/*.npz

## Spec Stage 4 checks

- PASS — (i) both WS cells cross entire eps-grid within cap
- PASS — (ii) barbell crosses the two loose eps values
- PASS — (iii) no error floors above tightest eps

## Crossing samples (per eps; list = 5 seeds; None = censored)

### ws_N200_k6_p1.0 (fastest_ws, cap 87,989,625)
- eps=0.3: 67,399, 75,487, 75,487, 67,399, 75,487
- eps=0.15: 368,930, 209,339, 262,596, 294,108, 262,596
- eps=0.08: 1,283,353, 1,145,850, 1,023,080, 1,023,080, 1,023,080
- eps=0.04: 5,599,913, 7,024,532, 4,999,922, 3,558,845, 4,999,922

### ws_N500_k10_p1.0 (median_ws, cap 366,548,437)
- eps=0.3: 329,401, 294,108, 262,596, 262,596, 368,930
- eps=0.15: 1,437,356, 1,283,353, 1,145,850, 1,283,353, 1,283,353
- eps=0.08: 4,464,216, 5,599,913, 4,999,922, 4,464,216, 5,599,913
- eps=0.04: 19,479,587, 17,392,488, 24,435,195, 19,479,587, 27,367,419

### barbell_m60_L80 (hardest_barbell, cap 7,331,718,750)
- eps=0.3: 1,803,020, 815,592, 580,521, 1,609,839, 1,145,850
- eps=0.15: 2,533,115, 2,019,383, 2,837,089, 2,019,383, 2,837,089
- eps=0.08: 8,811,574, 7,867,476, 6,271,903, 7,024,532, 9,868,963
- eps=0.04: 34,329,692, 30,651,510, 34,329,692, 30,651,510, 34,329,692
