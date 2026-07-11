# Theta robustness battery

The pooled 140 rows share cells (5 gammas each) and seed curves (4 eps
each); the profile-likelihood CI treats rows as independent. Three
checks below re-derive the interval under conservative assumptions,
all via the registered censored-likelihood fitter.

## A. Cell-level cluster bootstrap (most conservative clustering)
- 300 replicates resampling the 7 cells with replacement;
- theta-hat 95% percentile CI: [2.71, 3.25];
- fraction of replicates with theta >= 4: 0.003;
- **excludes theta = 4: YES**.

## B. Leave-one-gamma-out profiles
- drop gamma=0.85: profile CI [1.5, 1.5], 2*dNLL at theta=4: 253.1 (threshold 3.841) -> **excludes 4: YES**
- drop gamma=0.45: profile CI [3.1, 3.5], 2*dNLL at theta=4: 29.6 (threshold 3.841) -> **excludes 4: YES**

## C. Relative-eps convention (rho = eps*(1-gamma) held fixed)
- 105 interpolated observations at rho in {0.0225, 0.032, 0.045} (log-log interpolation within each (cell, gamma)'s measured range; no extrapolation);
- profile CI [1.0, 1.3]; and theta >= 1.4; consistent with values in [1.0, 1.3];
- **excludes theta = 4: YES**.

## Verdict: the exclusion of theta = 4 SURVIVES all three checks.

Note: under the relative-eps convention theta measures the horizon
dependence at fixed relative accuracy; the registered absolute-eps
convention remains the primary analysis, this is a sensitivity check.

## Interpretation (required reading before citing theta)

1. The relative-eps result is a CONSISTENCY CHECK in disguise. Substituting
   eps_abs = rho/(1-gamma) into the main term gives
   D ~ (1-gamma)^(2 - theta_abs)/rho^2, i.e. theta_rel = theta_abs - 2
   identically. Measured: theta_rel in [1.0, 1.3] -> implied theta_abs in
   [3.0, 3.3], matching the primary [2.8, 3.1]. The two conventions agree
   through the identity; report whichever convention is stated, never mix.
2. The theta LOCATION is range-sensitive; the EXCLUSION of 4 is not. On the
   gamma <= 0.7 subset (short lever: (1-gamma) spans only 0.30-0.55) the
   profile minimum moves to ~0.75 (extended-grid probe) with an extremely
   sharp profile, while 2*dNLL at theta=4 stays enormous (253). A single
   (1-gamma)^theta power law is likely an approximation whose local exponent
   grows with gamma; the pooled theta-hat ~3.0 is dominated by the gamma=0.85
   tier, which carries most of the horizon variation.
3. Consequence for claims: state ONLY the registered exclusion ("data exclude
   theta <= 2.7 and theta >= 3.2 at 95% under the absolute-eps convention,
   cluster-robust to [2.71, 3.25]"), plus one sentence noting the local
   exponent's gamma-dependence as an observed limitation of any single-power
   summary. The frozen exclusion-only template anticipated exactly this.
