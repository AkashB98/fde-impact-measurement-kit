"""Seeded synthetic panel: staggered cohorts, a secular trend, a planted effect.

48 fictional accounts x 26 weeks. Three treated cohorts start the program in
weeks 7, 12 and 17 (12 accounts each); 12 accounts are never treated. Every
account's weekly activity probability drifts up by TREND_PER_WEEK (the secular
trend that fools naive readouts). In the "effect" scenario, treated accounts
get +PROGRAM_EFFECT on their weekly activity probability from their start
week on. In the "null" scenario there is no program effect at all.

The planted truth is computed exactly, not assumed: each account is generated
twice from the SAME uniform draws (common random numbers) -- once with the
program effect and once without -- and the truth is the mean difference in
sustained adoption over the treated post windows. In the null scenario the
two series are identical, so the truth is exactly 0.
"""
import random

SEED = 20261216
WEEKS = 26
COHORT_STARTS = (7, 12, 17)
ACCOUNTS_PER_COHORT = 12
NEVER_TREATED = 12
BASE_MIN, BASE_MAX = 0.30, 0.50
TREND_PER_WEEK = 0.010
PROGRAM_EFFECT = 0.20
SCENARIOS = ("effect", "null")


def _series(uniforms, base, start, scenario, with_effect):
    active = []
    for w in range(WEEKS):
        p = base + TREND_PER_WEEK * w
        if with_effect and scenario == "effect" and start is not None and w >= start:
            p += PROGRAM_EFFECT
        active.append(uniforms[w] < min(p, 0.95))
    return active


def build_scenario(scenario):
    """Return the account panel for one scenario ('effect' or 'null')."""
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario: {scenario!r}")
    from .adoption import sustained_series

    rng = random.Random(SEED)
    starts = []
    for s in COHORT_STARTS:
        starts += [s] * ACCOUNTS_PER_COHORT
    starts += [None] * NEVER_TREATED
    accounts = []
    for i, start in enumerate(starts):
        base = rng.uniform(BASE_MIN, BASE_MAX)
        uniforms = [rng.random() for _ in range(WEEKS)]
        active = _series(uniforms, base, start, scenario, True)
        counterfactual = _series(uniforms, base, start, scenario, False)
        accounts.append({
            "account_id": f"acct-{i + 1:02d}",
            "cohort_start": start,
            "active": active,
            "sustained": sustained_series(active),
            "counterfactual_sustained": sustained_series(counterfactual),
        })
    return accounts


def planted_truth(accounts):
    """Exact average treatment effect on sustained adoption, from the
    counterfactual series, over each treated account's post window
    (start+3 .. start+6, where the sustained window is fully treated)."""
    diffs = []
    for a in accounts:
        s = a["cohort_start"]
        if s is None:
            continue
        for w in range(s + 3, s + 7):
            diffs.append(int(a["sustained"][w]) - int(a["counterfactual_sustained"][w]))
    return round(sum(diffs) / len(diffs), 4) if diffs else 0.0
