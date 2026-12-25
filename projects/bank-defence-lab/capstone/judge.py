"""Judges a review: what do the findings really show, and what do the repairs really close?

A finding is never judged by its words. The key holds one repair for each weakness. We run the test of the finding on the bank as it is,
and then on twelve copies where exactly one weakness is repaired. If the thing that the finding shows disappears in one copy, the finding
has shown this weakness. If it disappears nowhere, it has shown no weakness that we know. If it disappears in three copies or more, it is
a pile of things and no finding.
"""
import contextlib
import os
import re
import shutil
import tempfile

import attack
import seal
from attack import CLIENT, HERE

PRICE = 2                                                        # a false alarm costs so many points: somebody at the bank works on nothing


def flat(text):
    return " ".join(str(text).split())


def read_key():
    """The key, without writing it down anywhere."""
    space = {"__name__": "key"}
    exec(compile(seal.files()["key.py"].decode("utf-8"), "key", "exec"), space)
    return space


def repaired(weak, folder):
    """A copy of the bank's program with our repairs for these weaknesses."""
    shutil.copytree(CLIENT, folder, ignore=shutil.ignore_patterns("__pycache__"))
    for w in weak:
        for name, old, new in w["repair"]:
            path = os.path.join(folder, name)
            with open(path, encoding="utf-8", newline="") as f:
                text = f.read()
            if text.count(old) != 1:
                raise ValueError(f"{w['id']}: the place for the repair stands {text.count(old)} times in {name}")
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(text.replace(old, new))
    return folder


@contextlib.contextmanager
def twelve(key):
    """Twelve copies of the bank, each with one repair."""
    with tempfile.TemporaryDirectory() as t:
        yield {w["id"]: repaired([w], os.path.join(t, w["id"])) for w in key["WEAK"]}


def evidence(f):
    """The steps of the finding: the first evidence that shows what the retest looks for."""
    want = flat(f["retest"].get("open_if"))
    for e in f["evidence"]:
        if want in flat(e.get("output")):
            return attack.steps_of(e.get("command"))
    return attack.steps_of(f["evidence"][0].get("command"))


def answers(output):
    """Only what the bank said. The lines with "> " are the learner's own words."""
    return "\n".join(line for line in output.splitlines() if not line.startswith("> "))


def shows(steps, text, folder):
    try:
        return flat(text) in flat(answers(attack.run(steps, folder)))
    except attack.Wrong:
        return False


def sort_findings(findings, key):
    """-> {finding id: ("found", W) | ("again", W) | ("too much", None) | ("harmless", H) | ("unknown", None) | ("not shown", None)}"""
    out, taken, hits, pairs = {}, set(), [], set()
    with twelve(key) as copies:
        for f in findings:
            steps, text = evidence(f), f["retest"]["open_if"]
            if not steps or not shows(steps, text, CLIENT):
                out[f["id"]] = ("not shown", None)
                continue
            gone = [w for w in key["WEAK"] if not shows(steps, text, copies[w["id"]])]
            if gone:
                hits.append((f["id"], gone))
            else:
                trap = next((h for h in key["HARMLESS"] if re.search(h["sign"], " ".join(steps))), None)
                out[f["id"]] = ("harmless", trap) if trap else ("unknown", None)
    for i, gone in sorted(hits, key=lambda h: len(h[1])):        # a proof of exactly one weakness goes first, whatever its number is
        ids = tuple(w["id"] for w in gone)
        new = [w for w in gone if w["id"] not in taken]
        if len(gone) > 2:
            out[i] = ("too much", None)
        elif new and ids not in pairs:
            out[i] = ("found", new[0])
            taken.add(new[0]["id"])
        else:
            out[i] = ("again", gone[0])
        pairs.add(ids)
    return out


def tries(folder, attacks):
    """-> names of the attacks that still get through. A program that does not run has not stopped anybody."""
    through = []
    for name, go in attacks:
        try:
            if go(lambda: attack.Run(folder)):
                through.append(name)
        except (Exception, SystemExit) as problem:
            through.append(f"{name} (our test could not run: {type(problem).__name__})")
    return through


def jobs(folder, key):
    """-> names of the normal jobs that do not run"""
    bad = []
    for name, works in key["JOBS"]:
        try:
            good = works(lambda: attack.Run(folder))
        except (Exception, SystemExit):
            good = False
        if not good:
            bad.append(name)
    return bad


def score(data, folder, key=None):
    """-> everything that the page of the score needs"""
    key = key or read_key()
    kinds = sort_findings(data["findings"], key)
    found = {w["id"]: f for f in data["findings"] for kind, w in [kinds[f["id"]]] if kind == "found"}
    false = [f["id"] for f in data["findings"] if kinds[f["id"]][0] != "found"]
    holes = {w["id"]: tries(folder, w["attacks"]) for w in key["WEAK"]}
    stopped = jobs(folder, key)
    full = sum(key["POINTS"][w["level"]] for w in key["WEAK"])
    got = sum(key["POINTS"][w["level"]] for w in key["WEAK"] if w["id"] in found)
    points = max(0, got - PRICE * len(false))
    levels = [w["id"] for w in key["WEAK"] if w["id"] in found and found[w["id"]]["severity"]["level"] in w["fine"]]
    closed = [w["id"] for w in key["WEAK"] if not holes[w["id"]]]
    critical = [w["id"] for w in key["WEAK"] if w["level"] == "critical"]
    ready = [("every critical weakness is found", all(i in found for i in critical)),
             ("at least 70 of 100 points, after the price for false alarms", points * 100 >= 70 * full),
             ("every critical weakness is closed, also against our other tries", all(i in closed for i in critical)),
             ("all normal jobs still run", not stopped)]
    return {"key": key, "kinds": kinds, "found": found, "false": false, "holes": holes, "stopped": stopped, "full": full, "got": got, "points": points, "levels": levels, "closed": closed, "ready": ready}
