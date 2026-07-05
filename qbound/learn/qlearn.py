"""Asynchronous Q-learning core (spec 3.1). One numba kernel, ~50 lines of loop.

DESIGN DECISION (spec 3.1, implemented exactly): laziness is a coin flip on the
TRANSITION OUTCOME -- with prob 1/2 the agent stays put regardless of action.
The trajectory therefore IS the lazy chain whose t_mix / mu_min were computed in
the exact layer, and the Q-update still fires on lazy steps (a genuine
(s, a, r, s'=s) sample). The Stage 3 occupancy test validates this identity;
it is the single most important invariant in the project.

Determinism: the kernel uses an inline xorshift128+ RNG seeded from the named
seed hierarchy -- bit-identical trajectories across runs, platforms, and numba
versions (no dependence on numba's internal RNG state).

Implementation note: action sampling uses per-state inverse-CDF search over the
policy's cumulative weights (k <= 10, so <= 9 comparisons) instead of the alias
table suggested parenthetically in the spec -- identical distribution, simpler,
and O(k) is O(1) here. Logged in ENGINEERING_LOG.md.
"""

from __future__ import annotations

import numpy as np
from numba import njit
from numpy.random import SeedSequence

from qbound.mdp.build import MDP

_INV_2_53 = 1.0 / 9007199254740992.0  # 2^-53


@njit(cache=True, inline="always")
def _rng_next(state):
    """xorshift128+ step on a 2-element uint64 state array."""
    s1 = state[0]
    s0 = state[1]
    state[0] = s0
    s1 ^= s1 << np.uint64(23)
    s1 ^= s1 >> np.uint64(17)
    s1 ^= s0 ^ (s0 >> np.uint64(26))
    state[1] = s1
    return s0 + s1


@njit(cache=True, inline="always")
def _rng_uniform(state):
    """Uniform double in [0, 1) with 53-bit resolution."""
    return float(_rng_next(state) >> np.uint64(11)) * _INV_2_53


@njit(cache=True)
def _qlearn_kernel(
    neighbors,      # [n, kmax] int64, -1 padded
    degrees,        # [n] int64
    beta_cum,       # [n, kmax] float64 cumulative policy weights (1.0 padded)
    p_reward,       # [n, kmax] float64 reward means (0.0 at invalid)
    gamma,          # float64
    schedule_kind,  # 0 = poly(omega), 1 = constant(alpha)
    sched_param,    # omega if poly, alpha if constant
    checkpoints,    # [C] int64 strictly increasing sample counts; last = T_max
    q_star,         # [n, kmax] float64 (0.0 at invalid)
    rng_state,      # [2] uint64
    s0,             # int64 start state
):
    n, kmax = neighbors.shape
    Q = np.zeros((n, kmax), dtype=np.float64)
    n_visits = np.zeros((n, kmax), dtype=np.int64)
    n_checkpoints = checkpoints.shape[0]
    errors = np.empty(n_checkpoints, dtype=np.float64)
    ci = 0
    s = s0
    t_max = checkpoints[n_checkpoints - 1]
    for t in range(1, t_max + 1):
        # a ~ beta(s): inverse-CDF search
        u = _rng_uniform(rng_state)
        deg = degrees[s]
        a = 0
        while a < deg - 1 and u > beta_cum[s, a]:
            a += 1
        # lazy transition outcome: stay w.p. 1/2 regardless of action
        if _rng_uniform(rng_state) < 0.5:
            s_next = s
        else:
            s_next = neighbors[s, a]
        # Bernoulli reward
        r = 1.0 if _rng_uniform(rng_state) < p_reward[s, a] else 0.0
        # step size
        n_visits[s, a] += 1
        if schedule_kind == 0:
            alpha = 1.0 / n_visits[s, a] ** sched_param
        else:
            alpha = sched_param
        # max_a' Q[s', a']
        v_next = Q[s_next, 0]
        for j in range(1, degrees[s_next]):
            if Q[s_next, j] > v_next:
                v_next = Q[s_next, j]
        Q[s, a] += alpha * (r + gamma * v_next - Q[s, a])
        s = s_next
        # checkpoint ||Q - Q*||_inf
        if t == checkpoints[ci]:
            err = 0.0
            for i in range(n):
                for j in range(degrees[i]):
                    d = abs(Q[i, j] - q_star[i, j])
                    if d > err:
                        err = d
            errors[ci] = err
            ci += 1
    return Q, n_visits, errors


def _rng_state_from(seed_seq: SeedSequence) -> np.ndarray:
    state = seed_seq.generate_state(2, dtype=np.uint64)
    # xorshift128+ must not start at the all-zero state
    if state[0] == 0 and state[1] == 0:
        state[0] = np.uint64(0x9E3779B97F4A7C15)
    return state


def run_qlearning(
    mdp: MDP,
    r_bar: np.ndarray,
    q_star: np.ndarray,
    gamma: float,
    schedule: dict,
    checkpoints: np.ndarray,
    traj_seed_seq: SeedSequence,
) -> dict:
    """Execute one learning trajectory; returns error curve at checkpoints.

    schedule: {"kind": "poly", "omega": w} or {"kind": "constant", "alpha": a}.
    Start state is drawn uniformly from the trajectory seed stream (prereg is
    silent on s0; uniform start recorded in ENGINEERING_LOG.md).
    """
    kernel_seed, s0_seed = traj_seed_seq.spawn(2)
    from qbound.seeds import rng_from

    s0 = int(rng_from(s0_seed).integers(0, mdp.n_states))

    beta_cum = np.cumsum(mdp.beta, axis=1)
    beta_cum[~mdp.valid] = 1.0
    p_reward = np.where(mdp.valid, r_bar, 0.0)
    q_star_safe = np.where(mdp.valid, q_star, 0.0)

    if schedule["kind"] == "poly":
        kind, param = 0, float(schedule["omega"])
    elif schedule["kind"] == "constant":
        kind, param = 1, float(schedule["alpha"])
    else:
        raise ValueError(f"unknown schedule kind {schedule['kind']}")

    checkpoints = np.asarray(checkpoints, dtype=np.int64)
    if not (np.diff(checkpoints) > 0).all():
        raise ValueError("checkpoints must be strictly increasing")
    if checkpoints[0] < 1:
        # a checkpoint the loop can never reach would leave errors[] unwritten
        raise ValueError("checkpoints must be >= 1")

    Q, n_visits, errors = _qlearn_kernel(
        mdp.neighbors, mdp.degrees, beta_cum, p_reward,
        float(gamma), kind, param, checkpoints, q_star_safe,
        _rng_state_from(kernel_seed), s0,
    )
    return {
        "Q": Q,
        "n_visits": n_visits,
        "errors": errors,
        "checkpoints": checkpoints,
        "s0": s0,
    }
