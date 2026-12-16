"""Golden evals: score the kit against its planted truths.

Writes eval_report.json next to this script. Byte-stable across runs:
fixed seeds everywhere, rounded values, sorted keys, no timestamps.
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from impact_kit import adoption
from impact_kit.report import full_report

TOLERANCE = 0.10


def evaluate():
    report = full_report()
    eff, null = report["effect"], report["null"]
    checks = []

    def ck(name, ok, detail=""):
        checks.append({"name": name, "passed": bool(ok), "detail": detail})

    ck("sustained_definition_k3_m4", adoption.K == 3 and adoption.M == 4,
       f"K={adoption.K}, M={adoption.M}")
    ck("effect_truth_planted", eff["planted_truth"] > 0.30, str(eff["planted_truth"]))
    ck("null_truth_zero", null["planted_truth"] == 0.0, str(null["planted_truth"]))
    ck("event_study_recovers_effect",
       abs(eff["event_study_did"] - eff["planted_truth"]) <= TOLERANCE,
       f"est {eff['event_study_did']} vs truth {eff['planted_truth']}")
    ck("event_study_near_zero_on_null", abs(null["event_study_did"]) <= TOLERANCE,
       str(null["event_study_did"]))
    ck("naive_overstates_effect", eff["naive_pre_post"] > eff["planted_truth"] + 0.03,
       f"naive {eff['naive_pre_post']} vs truth {eff['planted_truth']}")
    ck("naive_false_positive_on_null", null["naive_pre_post"] > 0.05,
       str(null["naive_pre_post"]))
    ck("pooled_biased_under_staggering", eff["pooled_did"] < eff["planted_truth"] - 0.05,
       f"pooled {eff['pooled_did']} vs truth {eff['planted_truth']}")
    ck("gate_continue_on_effect", eff["gate"]["verdict"] == "CONTINUE", eff["gate"]["verdict"])
    ck("gate_stop_on_null", null["gate"]["verdict"] == "STOP", null["gate"]["verdict"])
    again = full_report()
    ck("deterministic_report", again == report, "second run identical")
    return {"checks": checks, "passed": sum(c["passed"] for c in checks),
            "total": len(checks), "scenarios": report}


def main():
    report = evaluate()
    out = Path(__file__).resolve().parent / "eval_report.json"
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"evals: {report['passed']}/{report['total']} passed")
    return 0 if report["passed"] == report["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
