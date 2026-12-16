"""Golden-eval gate: exit 0 when every eval check passes, 1 otherwise."""
import sys
from run_evals import evaluate


def main():
    report = evaluate()
    for c in report["checks"]:
        print(f"{'PASS' if c['passed'] else 'FAIL'}  {c['name']}  {c['detail']}")
    print(f"evals: {report['passed']}/{report['total']} passed")
    return 0 if report["passed"] == report["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
