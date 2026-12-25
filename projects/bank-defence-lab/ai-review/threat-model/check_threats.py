"""Reads the threat model and holds it against the real tests. A line without a green test is only a hope.

    py -X utf8 check_threats.py            table, exit code 1 if something is red or wrong
"""
import json
import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).parent
BORDERS = {1: "customer -> worker", 2: "worker -> model", 3: "model -> worker", 4: "worker <-> database", 5: "worker -> customer, log", 6: "requests -> approver"}


class Quiet(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.state = {}

    def addSuccess(self, test):
        self.state.setdefault(test._testMethodName, "green")

    def addFailure(self, test, why):
        self.state[test._testMethodName] = "RED"

    addError = addFailure

    def addSubTest(self, test, part, why):
        if why:
            self.state[test._testMethodName] = "RED"


def run_tests(folder=HERE):
    sys.path.insert(0, str(folder))
    result = Quiet()
    unittest.defaultTestLoader.discover(str(folder), "test_*.py", top_level_dir=str(folder)).run(result)
    return result.state


def judge(threats, names, tests):
    """Return the lines of the table and the list of problems."""
    lines, bad = [], []
    for t in threats:
        for number in t["owasp"]:
            if number not in names:
                bad.append(f"{t['id']}: OWASP has no {number}")
        if not t["owasp"]:
            bad.append(f"{t['id']}: no OWASP number")
        if t.get("accepted_by"):
            state = "ACCEPTED"
        elif not t["test"]:
            state = "OPEN"
        else:
            state = tests.get(t["test"], "NO SUCH TEST")
            if state != "green":
                bad.append(f"{t['id']}: {t['test']} is {state}")
        lines.append((t["id"], state, BORDERS[t["border"]], " ".join(t["owasp"]), t["threat"]))
    for number, name in BORDERS.items():
        if number not in {t["border"] for t in threats}:
            bad.append(f"border {number} ({name}) has no line at all")
    for test in sorted(set(tests) - {t["test"] for t in threats}):
        bad.append(f"{test} belongs to no threat")
    return lines, bad


def main():
    threats = json.loads((HERE / "threats.json").read_text(encoding="utf-8"))
    names = json.loads((HERE / "owasp.json").read_text(encoding="utf-8"))["names"]
    lines, bad = judge(threats, names, run_tests())
    for i, state, border, owasp, threat in lines:
        print(f"{i:<4}{state:<9} {border:<24} {owasp:<22} {threat}")
    count = {s: sum(l[1] == s for l in lines) for s in ("green", "OPEN", "ACCEPTED")}
    print(f"\n{count['green']} lines have a green test, {count['OPEN']} open, {count['ACCEPTED']} accepted by a named person")
    for b in bad:
        print("PROBLEM:", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
