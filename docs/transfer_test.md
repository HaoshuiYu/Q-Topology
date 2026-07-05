# Cross-family transfer test (registered, amendment AM-2)

Train: 36 WS cells (144 obs). Test: 3 barbell cells (12 obs), fully held out.
theta fixed at 4 (single gamma; prereg fallback).

| form | median rel. error on barbells | worst obs |
|---|---|---|
| F0 | 0.309 | 0.765 |
| F1 | 0.146 | 1.523 |
| F2 | 398.958 | 623.193 |
| F3 | 0.263 | 0.610 |

## Per-observation detail (F1, best form)

| cell | eps | observed D | predicted D | rel. error |
|---|---|---|---|---|
| barbell_m35_L40 | 0.3 | 5.183e+05 | 6.012e+05 | 0.160 |
| barbell_m35_L40 | 0.15 | 1.283e+06 | 1.267e+06 | 0.012 |
| barbell_m35_L40 | 0.08 | 3.178e+06 | 3.502e+06 | 0.102 |
| barbell_m35_L40 | 0.04 | 1.387e+07 | 1.287e+07 | 0.072 |
| barbell_m50_L60 | 0.3 | 1.283e+06 | 2.807e+06 | 1.187 |
| barbell_m50_L60 | 0.15 | 2.837e+06 | 4.166e+06 | 0.468 |
| barbell_m50_L60 | 0.08 | 7.025e+06 | 8.725e+06 | 0.242 |
| barbell_m50_L60 | 0.04 | 3.065e+07 | 2.784e+07 | 0.092 |
| barbell_m60_L80 | 0.3 | 2.837e+06 | 7.158e+06 | 1.523 |
| barbell_m60_L80 | 0.15 | 4.464e+06 | 9.117e+06 | 1.042 |
| barbell_m60_L80 | 0.08 | 1.387e+07 | 1.569e+07 | 0.132 |
| barbell_m60_L80 | 0.04 | 4.823e+07 | 4.325e+07 | 0.103 |

Interpretation (frozen guardrails): low transfer error supports the mediators
capturing difficulty across geometry families; large error quantifies what the
mediators miss about clique-bottleneck structure. Preliminary until the
registered final analysis.
