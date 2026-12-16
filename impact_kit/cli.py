"""CLI: demo | report | check."""
import argparse, json, sys
from pathlib import Path

from .report import full_report, to_text


def main(argv=None):
    ap = argparse.ArgumentParser(prog="fde-impact-measurement-kit")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo")
    p = sub.add_parser("report"); p.add_argument("--out", default="out")
    sub.add_parser("check")
    args = ap.parse_args(argv)
    report = full_report()
    if args.cmd == "demo":
        print(to_text(report), end="")
        return 0
    if args.cmd == "report":
        out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
        (out / "impact_report.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n")
        (out / "impact_report.md").write_text("# Impact report\n\n```\n" + to_text(report) + "```\n")
        print(f"wrote {out}/impact_report.json and impact_report.md")
        return 0
    if args.cmd == "check":
        ok = (report["effect"]["gate"]["verdict"] == "CONTINUE"
              and report["null"]["gate"]["verdict"] == "STOP")
        print(to_text(report), end="")
        print(f"CHECK: {'PASS' if ok else 'FAIL'} (gate CONTINUE on effect, STOP on null)")
        return 0 if ok else 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
