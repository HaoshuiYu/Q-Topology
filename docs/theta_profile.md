# Global fit with free theta (amendment A1)

140 observations across [np.float64(0.45), np.float64(0.5), np.float64(0.6), np.float64(0.7), np.float64(0.85)].

| form | params (last = theta unless fixed) | sigma | AIC |
|---|---|---|---|
| F0 | [-0.159, 2.889] | 0.596 | 1.2 |
| F1 | [-0.333, -6.101, 2.974] | 0.554 | -17.4 |
| F2 | [2.324, 2.889] | 3.403 | 488.9 |
| F3 | [0.469, -0.395, 3.011] | 0.556 | -16.2 |

## Theta profile (F1)

profile minimum at theta = 3.0; 95% profile CI [2.8, 3.1]

**Registered claim (mandatory phrasing):** the data exclude theta <= 2.7 at 95% and theta >= 3.2; consistent with values in [2.8, 3.1]

Reference exponents: 3, 4, 5 (bounds literature).

| theta | 2*(NLL - min) |
|---|---|
| 0.0 | 260.15 |
| 0.5 | 220.53 |
| 1.0 | 174.78 |
| 1.5 | 122.74 |
| 2.0 | 67.21 |
| 2.5 | 19.06 |
| 3.0 | 0.00 |
| 3.5 | 22.96 |
| 4.0 | 72.33 |
| 4.5 | 127.63 |
| 5.0 | 179.57 |
| 5.5 | 225.85 |
| 6.0 | 266.58 |
| 6.5 | 302.48 |
| 7.0 | 334.31 |
| 7.5 | 362.74 |
| 8.0 | 388.31 |

## Pooled free-theta holdout (main + gamma rows, 20 folds)

| form | median rel. error |
|---|---|
| F0 | 0.369 |
| F1 | 0.382 |
| F3 | 0.387 |
| F2 | 11.797 |
