# First-look analysis (exploratory tier, gamma_base = 0.6, theta fixed at 4)

41 cells x 4 eps = 164 observations, 0 censored.

## Fits (censored likelihood on log D, shared constants across eps)

| form | params | sigma | NLL | AIC | BIC |
|---|---|---|---|---|---|
| F0 | [-1.557, 4.000] | 0.348 | -91.1 | -178.3 | -172.1 |
| F1 | [-1.601, -7.107, 4.000] | 0.298 | -116.5 | -227.0 | -217.7 |
| F2 | [1.563, 4.000] | 2.781 | 249.7 | 503.5 | 509.7 |
| F3 | [0.179, -1.632, 4.000] | 0.305 | -112.6 | -219.2 | -209.9 |

F0 vs F1 (is the burn-in term real?): LR = 50.67, p = 5.45e-13

## Holdout (PRIMARY): median relative prediction error, 20 folds

| form | median rel. error |
|---|---|
| F1 | 0.126 |
| F0 | 0.132 |
| F3 | 0.149 |
| F2 | 0.956 |

## F1 burn-in share by eps (fitted; the money-figure numbers)

| eps | median share | IQR |
|---|---|---|
| 0.3 | 0.002 | [0.000, 0.019] |
| 0.15 | 0.001 | [0.000, 0.005] |
| 0.08 | 0.000 | [0.000, 0.001] |
| 0.04 | 0.000 | [0.000, 0.000] |

## Tightness: empirical D / fitted-F1 prediction (uncensored)

median 1.016, [10%, 90%] = [0.814, 1.318]

Interpretation guardrails: exploratory tier only; theta pinned at 4;
claims per frozen templates only after the registered final analysis.
