"""Three estimators of the program's effect on sustained adoption.

1. naive_pre_post -- treated accounts only, their own post window minus their
   own pre window. No control group, so the secular trend lands entirely in
   the "effect": it overstates a real effect and reports a phantom effect on
   the null scenario.
2. pooled_did -- one calendar split (week 12) for everyone, ever-treated vs
   never-treated. Under staggered rollout this misclassifies exposure: the
   week-17 cohort spends weeks 12-16 counted as "treated, post" while still
   untreated, which dilutes (attenuates) the estimate. A single two-period
   DiD is the wrong tool when cohorts start at different times.
3. event_study_did -- per cohort: treated vs not-yet-treated / never-treated
   over event-aligned windows (pre: start-4..start-1, post: start+3..start+6,
   where the sustained window is fully treated), then averaged across
   cohorts. This is the estimator that recovers the planted truth and reads
   ~0 on the null scenario.

Uncertainty: account-level bootstrap (resample accounts with replacement,
fixed seed, B=300), percentile 95% CI on the event-study estimate.
"""
import random

from .adoption import mean_rate

POOL_CUT_WEEK = 12
BOOTSTRAP_SEED = 999
BOOTSTRAP_REPS = 300


def pre_window(start):
    return list(range(start - 4, start))


def post_window(start):
    return list(range(start + 3, start + 7))


def naive_pre_post(accounts):
    treated = [a for a in accounts if a["cohort_start"] is not None]
    diffs = []
    for a in treated:
        s = a["cohort_start"]
        pre = mean_rate([a], pre_window(s))
        post = mean_rate([a], post_window(s))
        diffs.append(post - pre)
    return sum(diffs) / len(diffs) if diffs else 0.0


def pooled_did(accounts, cut=POOL_CUT_WEEK):
    treated = [a for a in accounts if a["cohort_start"] is not None]
    never = [a for a in accounts if a["cohort_start"] is None]
    pre = list(range(3, cut))
    post = list(range(cut, 26))
    return (mean_rate(treated, post) - mean_rate(treated, pre)) - \
           (mean_rate(never, post) - mean_rate(never, pre))


def cohort_did(accounts, start):
    treated = [a for a in accounts if a["cohort_start"] == start]
    controls = [a for a in accounts
                if a["cohort_start"] is None or a["cohort_start"] > start + 6]
    pre, post = pre_window(start), post_window(start)
    return (mean_rate(treated, post) - mean_rate(treated, pre)) - \
           (mean_rate(controls, post) - mean_rate(controls, pre))


def event_study_did(accounts):
    starts = sorted({a["cohort_start"] for a in accounts
                     if a["cohort_start"] is not None})
    per_cohort = {s: cohort_did(accounts, s) for s in starts}
    estimate = sum(per_cohort.values()) / len(per_cohort) if per_cohort else 0.0
    return estimate, per_cohort


def bootstrap_ci(accounts, reps=BOOTSTRAP_REPS, seed=BOOTSTRAP_SEED):
    rng = random.Random(seed)
    n = len(accounts)
    estimates = []
    for _ in range(reps):
        sample = [accounts[rng.randrange(n)] for _ in range(n)]
        if len({a["cohort_start"] for a in sample}) < 4:
            continue  # degenerate resample: a cohort or the never group vanished
        estimates.append(event_study_did(sample)[0])
    estimates.sort()
    lo = estimates[int(0.025 * len(estimates))]
    hi = estimates[int(0.975 * len(estimates)) - 1]
    return lo, hi
