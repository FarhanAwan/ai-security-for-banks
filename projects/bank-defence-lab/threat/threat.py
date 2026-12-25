#!/usr/bin/env python3
"""Checks the threat model and writes it as a document. Reads files only.

    py -X utf8 threat.py check                        is the model complete, and does it fit the real bank?
    py -X utf8 threat.py build                        check, then write ../docs/threat-model.md
    py -X utf8 threat.py check --file my-model.yml    another file
"""
import argparse
import csv
import os
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
NET = os.path.join(HERE, "..", "net")
DOC = os.path.join(HERE, "..", "docs", "threat-model.md")
STATES = ("works", "tested", "planned")
FIELDS = {"flow": {"from", "to", "port", "what", "border"}, "stride": {"letter", "where", "question", "answer", "note"},
          "steps": {"id", "what", "technique", "tactic", "from", "to", "port", "damage", "ease", "stops", "signs"},
          "stops": {"what", "state", "proof"}, "signs": {"what", "state", "proof"}, "first_repairs": {"step", "what", "who", "until", "why"}}
STRIDE = {"S": "Spoofing", "T": "Tampering", "R": "Repudiation", "I": "Information disclosure", "D": "Denial of service", "E": "Elevation of privilege"}


def read(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def world():
    """What the bank really looks like: machines with their zone and ports, and the doors that the firewall opens."""
    bank = read(os.path.join(NET, "bank.yml"))
    zone = {n: h["zone"] for n, h in bank["hosts"].items()}
    zone |= {r["host"]: "branches" for r in bank["routers"].values() if "host" in r}
    zone["outsider"] = "internet"
    with open(os.path.join(NET, "zones.csv"), encoding="utf-8") as f:
        doors = {(r["from"], r["to"], int(r["port"]), r.get("only_from") or "") for r in csv.DictReader(f)}
    return zone, doors


def problems(m, attack, zone, doors):
    """Every reason why this model may not be shown to anybody. An empty list means: complete."""
    bad = []
    for part in ("title", "goal", "date", "owner", "assets", "flow", "stride", "steps", "first_repairs"):
        if not m.get(part): bad.append(f"{part} is missing")
    if bad: return bad

    # A comma inside a text without quotes cuts it: YAML reads the rest as a new, empty field. Without this check nobody would notice.
    groups = [(k, x) for k in ("flow", "stride", "steps", "first_repairs") for x in m[k]] + [(k, x) for s in m["steps"] for k in ("stops", "signs") for x in s.get(k) or []]
    for kind, x in groups:
        for extra in set(x) - FIELDS[kind]: bad.append(f"{kind}: unknown field \"{extra}\". Does a text with a comma need quotes?")

    for a in m["flow"] + m["steps"]:
        name = f"step {a['id']}" if "id" in a else f"flow {a.get('from')} to {a.get('to')}"
        ends = [a.get("from"), a.get("to")]
        strangers = [e for e in ends if e not in zone]
        if strangers:
            bad.append(f"{name}: there is no machine {', '.join(map(str, strangers))} in bank.yml")
        elif zone[ends[0]] != zone[ends[1]] and a.get("tactic") != "Initial Access" or a.get("port") and zone[ends[0]] != zone[ends[1]]:
            # a door counts if it is open for the whole zone, or for exactly this machine. Only the first step may come without a port: a mail, for example
            ports = {p for f, t, p, one in doors if (f, t) == (zone[ends[0]], zone[ends[1]]) and one in ("", ends[0])}
            if a.get("port") and a["port"] not in ports:
                bad.append(f"{name}: the firewall doesn't open port {a['port']} from {zone[ends[0]]} to {zone[ends[1]]}, so this way doesn't exist")
            elif not ports:
                bad.append(f"{name}: the firewall opens nothing from {zone[ends[0]]} to {zone[ends[1]]}, so this way doesn't exist")

    for letter, word in STRIDE.items():
        if letter not in {s.get("letter") for s in m["stride"]}: bad.append(f"STRIDE: nobody asked the question for {letter} ({word})")
    for s in m["stride"]:
        if s.get("answer") not in ("ok", "gap") or not s.get("note"): bad.append(f"STRIDE {s.get('letter')}: the answer must be ok or gap, with a note")

    ids = [s.get("id") for s in m["steps"]]
    if ids != list(range(1, len(ids) + 1)): bad.append(f"the steps must be numbered 1, 2, 3 ..., found {ids}")
    for s in m["steps"]:
        n, t = f"step {s.get('id')}", attack["techniques"].get(str(s.get("technique")))
        if not t: bad.append(f"{n}: {s.get('technique')} is not in attack.yml. Open it on attack.mitre.org first")
        elif s.get("tactic") not in t["tactics"]: bad.append(f"{n}: {s['technique']} doesn't belong to \"{s.get('tactic')}\", but to {', '.join(t['tactics'])}")
        for field, word in (("stops", "a stop"), ("signs", "a sign")):
            if not s.get(field): bad.append(f"{n} has no {field[:-1]}: write {word}, or say openly that it is planned and where")
            for x in s.get(field) or []:
                if x.get("state") not in STATES: bad.append(f"{n}: {field[:-1]} \"{x.get('what')}\" needs a state: {', '.join(STATES)}")
                elif not x.get("what") or not x.get("proof"): bad.append(f"{n}: a {field[:-1]} without text or proof")
        for field in ("damage", "ease"):
            if s.get(field) not in (1, 2, 3): bad.append(f"{n}: {field} must be 1, 2 or 3")
    for r in m["first_repairs"]:
        if r.get("step") not in ids: bad.append(f"repair \"{r.get('what')}\" names step {r.get('step')}, which doesn't exist")
        if not r.get("who") or not r.get("until"): bad.append(f"repair \"{r.get('what')}\" needs a person and a date")
    return bad


def best(items):
    """The best state that a step has: one working lock is worth more than three plans."""
    return min((x["state"] for x in items), key=STATES.index)


def source(x):
    return ("Planned: " if x["state"] == "planned" else "Proof: ") + x["proof"]


def document(m, attack, scope):
    o = [f"# Threat model: {m['title']}", "", "<!-- written by threat/threat.py from threat-model.yml. Change that file, not this one. -->", "",
         f"**The attacker's goal:** {m['goal']}  ", f"**Owner:** {m['owner']}. **Date:** {m['date']}. **It describes:** {m['picture_of']}.", "",
         "Everything here is invented: bank, people and passwords. The way was tested only inside the sealed practice bank.", "",
         "## Permission and scope", "", "| | |", "|---|---|"]
    for key, word in (("system", "System"), ("goal", "Goal"), ("approved_by", "Approved by"), ("tester", "Tester")): o.append(f"| {word} | {scope[key]} |")
    o += [f"| Valid | {scope['from']} to {scope['until']} |", f"| Scans start from | {', '.join(scope['places'])} |", f"| Allowed targets | {', '.join(scope['targets'])} |"]
    o += [f"| Excluded | {'; '.join(f'{k} ({v})' for k, v in scope['excluded'].items())} |", f"| Never | {', '.join(scope['never'])} |", f"| If something breaks | {scope['if_something_breaks']} |"]
    o += ["", "## What is worth something", ""] + [f"- **{a['what']}**: {a['why']}" for a in m["assets"]]
    o += ["", "## The data flow", "", "A thick arrow crosses a border between two zones.", "", "```mermaid", "flowchart LR"]
    o += [f"  {f['from']} {'==>' if f['border'] else '-->'}|\"{f['what']} ({f['port']})\"| {f['to']}" for f in m["flow"]] + ["```", ""]
    o += ["## Six questions (STRIDE)", "", "| | Where | Question | Answer | Why |", "|---|---|---|---|---|"]
    o += [f"| {STRIDE[s['letter']]} | {s['where']} | {s['question']} | **{s['answer']}** | {s['note']} |" for s in m["stride"]]
    o += ["", f"## The way, step by step", "", f"Numbers from MITRE ATT&CK {attack['version']}, checked on {attack['checked']}.", ""]
    for s in m["steps"]:
        base = s["technique"].replace(".", "/")
        o += [f"### {s['id']}. {s['what']}", "", f"[{s['technique']} {attack['techniques'][s['technique']]['name']}](https://attack.mitre.org/techniques/{base}/) ({s['tactic']}), from `{s['from']}` to `{s['to']}`. Damage {s['damage']}, ease {s['ease']}.", ""]
        o += [f"- **Stops it ({x['state']}):** {x['what']}. {source(x)}." for x in s["stops"]] + [f"- **Shows it ({x['state']}):** {x['what']}. {source(x)}." for x in s["signs"]] + [""]
    o += ["## Overview", "", "| Step | Damage x ease | Stop | Sign |", "|---|---|---|---|"]
    o += [f"| {s['id']}. {s['technique']} | {s['damage'] * s['ease']} | {best(s['stops'])} | {best(s['signs'])} |" for s in m["steps"]]
    o += ["", "## The first three repairs", "", "| Step | What | Who | Until | Why |", "|---|---|---|---|---|"]
    o += [f"| {r['step']} | {r['what']} | {r['who']} | {r['until']} | {r['why']} |" for r in m["first_repairs"]]
    return "\n".join(o) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["check", "build"]); p.add_argument("--file", default=os.path.join(HERE, "threat-model.yml"))
    a = p.parse_args()
    own = os.path.abspath(a.file) == os.path.join(HERE, "threat-model.yml")
    m, attack, scope = read(a.file), read(os.path.join(HERE, "attack.yml")), read(os.path.join(HERE, "scope.yml"))
    bad = problems(m, attack, *world())
    if bad:
        print("\n".join("NOT COMPLETE: " + b for b in bad))
        sys.exit(1)
    for s in m["steps"]:
        print(f"{s['id']}  {s['technique']:<10} {s['damage'] * s['ease']}  stop: {best(s['stops']):<8} sign: {best(s['signs']):<8} {s['what'][:62]}")
    count = {st: sum(best(s["stops"]) == st for s in m["steps"]) for st in STATES}
    print(f"\n{len(m['steps'])} steps. Stop works: {count['works']}, only tested: {count['tested']}, only planned: {count['planned']}")
    text = document(m, attack, scope)
    if a.what == "build":
        if not own: sys.exit("only threat-model.yml may write the document")
        os.makedirs(os.path.dirname(DOC), exist_ok=True)
        with open(DOC, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("written: docs/threat-model.md")
    elif own:
        now = open(DOC, encoding="utf-8").read() if os.path.exists(DOC) else ""
        if now != text: sys.exit("docs/threat-model.md is older than the data. Run: threat.py build")
        print("docs/threat-model.md is up to date")


if __name__ == "__main__":
    main()
