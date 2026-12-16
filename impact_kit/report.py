"""Run all three estimators on a scenario and apply the gate."""
from . import estimators
from .gate import decide
from .generate import build_scenario, planted_truth


def run_scenario(scenario):
    accounts = build_scenario(scenario)
    truth = planted_truth(accounts)
    naive = estimators.naive_pre_post(accounts)
    pooled = estimators.pooled_did(accounts)
    event, per_cohort = estimators.event_study_did(accounts)
    ci_low, ci_high = estimators.bootstrap_ci(accounts)
    gate = decide(event, ci_low, ci_high)
    return {
        "scenario": scenario,
        "accounts": len(accounts),
        "planted_truth": truth,
        "naive_pre_post": round(naive, 4),
        "pooled_did": round(pooled, 4),
        "event_study_did": round(event, 4),
        "event_study_per_cohort": {str(k): round(v, 4) for k, v in sorted(per_cohort.items())},
        "event_study_ci95": [round(ci_low, 4), round(ci_high, 4)],
        "gate": gate,
    }


def full_report():
    return {s: run_scenario(s) for s in ("effect", "null")}


def to_text(report):
    lines = []
    for scenario in ("effect", "null"):
        r = report[scenario]
        lines.append(f"Scenario: {scenario}  ({r['accounts']} synthetic accounts, 26 weeks)")
        lines.append(f"  planted truth (counterfactual) : {r['planted_truth']:+.4f}")
        lines.append(f"  naive pre/post (treated only)  : {r['naive_pre_post']:+.4f}  <- trend lands in the 'effect'")
        lines.append(f"  pooled two-period DiD          : {r['pooled_did']:+.4f}  <- biased under staggered rollout")
        per = ", ".join(f"start {k}: {v:+.4f}" for k, v in r["event_study_per_cohort"].items())
        lines.append(f"  event-study DiD (per cohort)   : {r['event_study_did']:+.4f}  ({per})")
        lo, hi = r["event_study_ci95"]
        lines.append(f"  event-study 95% CI (bootstrap) : [{lo:+.4f}, {hi:+.4f}]")
        lines.append(f"  GATE: {r['gate']['verdict']}  ({'; '.join(r['gate']['reasons'])})")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
