"""Stop/continue readout gate.

Pre-declared floor: the event-study lift in sustained adoption must clear
LIFT_FLOOR (0.10 = 10 percentage points) AND its bootstrap 95% CI must
exclude 0. Both conditions, or the verdict is STOP. The floor is declared
here, before any estimate is seen -- moving it after the readout is exactly
the failure this gate exists to prevent.
"""
LIFT_FLOOR = 0.10


def decide(estimate, ci_low, ci_high, floor=LIFT_FLOOR):
    reasons = []
    ci_excludes_zero = ci_low > 0 or ci_high < 0
    reasons.append(
        f"CI [{ci_low:.4f}, {ci_high:.4f}] "
        + ("excludes 0" if ci_excludes_zero else "includes 0"))
    clears_floor = estimate >= floor
    reasons.append(
        f"lift {estimate:.4f} "
        + (f"clears floor {floor:.2f}" if clears_floor else f"below floor {floor:.2f}"))
    verdict = "CONTINUE" if (ci_excludes_zero and ci_low > 0 and clears_floor) else "STOP"
    return {"verdict": verdict, "floor": floor, "reasons": reasons}
