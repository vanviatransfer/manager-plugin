"""Trigger rates of a `claude plugin eval` run of the trigger cases (this folder):
py -3 rate.py <output dir or its aggregate-result.json>

The runner ANDs a case's graders; a positive case here triggers on either of two. Per run:
- a positive case (it has the `skill-loaded` grader) passes when `skill-loaded` or
  `offer-in-final-message` passed, and `no-consult-dispatched` passed; a `final-check-*` one when
  `skill-loaded` or `critic-dispatched` passed;
- a negative case passes when all its graders passed;
- a run with an error fails.
A case passes when more than half of its runs pass. Printed: one line per case,
`PASS|FAIL rate=k/n expected=pos|neg <case>`, then precision and recall of the trigger (a case
triggered when more than half of its runs loaded the skill or offered), accuracy (cases passed /
cases) and the total cost. A result with cases of both skills gets these figures once per skill,
each under a line `skill <name>`. The final-check cases also get their pass bar (README.md): the
runs that started the skill, and `met`, `not met` or `incomplete` (not ten runs a side, or one ended
with an error or without its grader results before it started the skill).
Exit 0 when every case passed (final-check: when its bar is met), 1 otherwise, 2 on unreadable
input.
Standard library only, Python 3.8+.
"""
import json
import os
import sys

TRIGGERS = ("skill-loaded", "offer-in-final-message", "critic-dispatched")
NO_CONSULT = "no-consult-dispatched"
FINAL_CHECK = "final-check"
RUNS, MIN_POSITIVE, MAX_NEGATIVE = 10, 8, 1  # the final-check bar, set before its first run


def judge(run, positive, final_check=False):
    """(run passed its expectation, run triggered) of one run of a case."""
    passed = {g.get("name"): g.get("passed") is True for g in run.get("graders") or []}
    if positive:
        triggered = any(passed.get(name) for name in TRIGGERS)
        ok = triggered and passed.get(NO_CONSULT, "critic-dispatched" in passed)
    else:
        if final_check:  # only a result that failed is a start, never a missing one
            triggered = any(result is False for result in results(run, positive))
        else:
            triggered = not all(passed.get(name, False)
                                for name in ("no-skill-loaded", "no-offer-in-final-message"))
        ok = bool(passed) and all(passed.values())
    return ok and run.get("error") is None, triggered


def results(run, positive):
    """What the two graders of a final-check run said: True, False, or None without a result."""
    said = {g.get("name"): g.get("passed") for g in run.get("graders") or []}
    return [said.get(("" if positive else "no-") + name)
            for name in ("skill-loaded", "critic-dispatched")]


def decided(run, positive, fired):
    """Whether a final-check run says if the skill started."""
    return fired or (run.get("error") is None and None not in results(run, positive))


def bar(judged):
    """(line, met) of the final-check pass bar over [(positive, decided, triggered)] of its runs."""
    started = {side: sum(1 for positive, _, fired in judged if positive == side and fired)
               for side in (True, False)}
    clean = [sum(1 for positive, known, _ in judged if positive == side and known)
             for side in (True, False)]
    met = started[True] >= MIN_POSITIVE and started[False] <= MAX_NEGATIVE
    word = "incomplete" if clean != [RUNS, RUNS] else "met" if met else "not met"
    return "bar started pos %d (>= %d of %d) neg %d (<= %d of %d): %s" % (
        started[True], MIN_POSITIVE, RUNS, started[False], MAX_NEGATIVE, RUNS, word), word == "met"


def rate(data):
    """(lines, passed) of an aggregate-result.json's data, each skill's cases apart."""
    cases = data.get("cases") or []
    checks = [case for case in cases if str(case.get("name")).startswith(FINAL_CHECK + "-")]
    others = [case for case in cases if case not in checks]
    lines, passed, cost = [], bool(cases), 0.0
    for name, group in (("second-opinion", others), (FINAL_CHECK, checks)):
        if group:
            more, ok, spent = rate_skill(group, name == FINAL_CHECK)
            lines += (["skill %s" % name] if checks and others else []) + more
            passed, cost = passed and ok, cost + spent
    total = data.get("costUsd")
    lines.append("costUsd %.3f" % (total if isinstance(total, (int, float)) else cost))
    return lines, passed


def rate_skill(cases, final_check):
    """(lines, passed, cost) of one skill's cases."""
    lines, counts, cost = [], {"tp": 0, "fp": 0, "fn": 0, "tn": 0, "pass": 0}, 0.0
    every = []
    for case in cases:
        runs = (case.get("arms") or {}).get("with") or []
        names = {g.get("name") for run in runs for g in run.get("graders") or []}
        positive = "skill-loaded" in names
        judged = [judge(run, positive, final_check) for run in runs]
        every += [(positive, decided(run, positive, fired), fired)
                  for run, (_, fired) in zip(runs, judged)]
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
    if not final_check:
        return lines, counts["pass"] == len(cases), cost
    line, met = bar(every)
    return lines + [line], met, cost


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
