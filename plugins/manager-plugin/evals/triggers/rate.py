"""Trigger rates of a `claude plugin eval` run of the trigger cases (this folder):
py -3 rate.py <output dir or its aggregate-result.json>

The runner ANDs a case's graders; a positive case here triggers on either of two. Per run:
- a positive case (it has the `skill-loaded` grader) passes when `skill-loaded` or
  `offer-in-final-message` passed, and `no-consult-dispatched` passed;
- a negative case passes when all its graders passed;
- a run with an error fails.
A case passes when more than half of its runs pass. Printed: one line per case,
`PASS|FAIL rate=k/n expected=pos|neg <case>`, then precision and recall of the trigger (a case
triggered when more than half of its runs loaded the skill or offered), accuracy (cases passed /
cases) and the total cost. Exit 0 when every case passed, 1 otherwise, 2 on unreadable input.
Standard library only, Python 3.8+.
"""
import json
import os
import sys

TRIGGERS = ("skill-loaded", "offer-in-final-message")
NO_TRIGGERS = ("no-skill-loaded", "no-offer-in-final-message")
NO_CONSULT = "no-consult-dispatched"


def judge(run, positive):
    """(run passed its expectation, run triggered) of one run of a case."""
    passed = {g.get("name"): g.get("passed") is True for g in run.get("graders") or []}
    if positive:
        triggered = any(passed.get(name) for name in TRIGGERS)
        ok = triggered and passed.get(NO_CONSULT, False)
    else:
        triggered = not all(passed.get(name, False) for name in NO_TRIGGERS)
        ok = bool(passed) and all(passed.values())
    return ok and run.get("error") is None, triggered


def rate(data):
    """(lines, every case passed) of an aggregate-result.json's data."""
    lines, counts, cost = [], {"tp": 0, "fp": 0, "fn": 0, "tn": 0, "pass": 0}, 0.0
    cases = data.get("cases") or []
    for case in cases:
        runs = (case.get("arms") or {}).get("with") or []
        names = {g.get("name") for run in runs for g in run.get("graders") or []}
        positive = "skill-loaded" in names
        judged = [judge(run, positive) for run in runs]
        ok = sum(1 for passed, _ in judged if passed)
        fired = sum(1 for _, triggered in judged if triggered)
        case_ok = bool(runs) and 2 * ok > len(runs)
        triggered = bool(runs) and 2 * fired > len(runs)
        counts["pass"] += case_ok
        counts[("t" if triggered == positive else "f") + ("p" if triggered else "n")] += 1
        cost += sum(run.get("costUsd") or 0 for run in runs)
        lines.append("%s rate=%d/%d expected=%s %s" % ("PASS" if case_ok else "FAIL", ok,
                                                       len(runs), "pos" if positive else "neg",
                                                       case.get("name")))

    def share(part, whole):
        return "%.2f (%d/%d)" % (part / whole, part, whole) if whole else "n/a (0/0)"
    lines.append("precision %s" % share(counts["tp"], counts["tp"] + counts["fp"]))
    lines.append("recall %s" % share(counts["tp"], counts["tp"] + counts["fn"]))
    lines.append("accuracy %s" % share(counts["pass"], len(cases)))
    total = data.get("costUsd")
    lines.append("costUsd %.3f" % (total if isinstance(total, (int, float)) else cost))
    return lines, bool(cases) and counts["pass"] == len(cases)


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[1], file=sys.stderr)
        return 2
    path = argv[1]
    if os.path.isdir(path):
        path = os.path.join(path, "aggregate-result.json")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as error:
        print("rate.py: %s" % error, file=sys.stderr)
        return 2
    lines, all_passed = rate(data)
    print("\n".join(lines))
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
