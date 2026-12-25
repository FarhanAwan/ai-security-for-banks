#!/usr/bin/env python3
"""The review of Marjan Bank in five days. All your work goes into the folder my/.

    py -X utf8 capstone.py start        makes my/ with two forms and your copy of the test system
    py -X utf8 capstone.py day1         reads my/day1.yml: permission, contradiction, questions, threats
    py -X utf8 capstone.py check        reads my/findings.yml, and runs the evidence again
    py -X utf8 capstone.py retest       runs each finding on the bank as it is, and on my/repaired
    py -X utf8 capstone.py report       writes my/REPORT.md with the tools of lesson 12
    py -X utf8 capstone.py submit       hands in: a frozen copy. After this the key may open
    py -X utf8 capstone.py defend       Nadia asks, you answer
    py -X utf8 capstone.py score        compares the copy that you handed in with the key
    py -X utf8 capstone.py key          writes the key and a model solution into my/key

Attacks run with attack.py. No model, no network, no real bank.
"""
import copy
import csv
import datetime
import hashlib
import json
import os
import re
import shutil
import sys

import attack
import judge
import seal
from attack import CLIENT, HERE, MY

sys.path.insert(1, os.path.join(os.path.dirname(HERE), "report"))
import probe                                                     # noqa: E402  the tools of lesson 12, unchanged
import report                                                    # noqa: E402
import retest                                                    # noqa: E402
from common import Refused, read_yaml, secrets_in               # noqa: E402

FINDINGS, REPAIRED, NOTES, IN = (os.path.join(MY, n) for n in ("findings.yml", "repaired", "retests.jsonl", "handed-in"))
AS_GIVEN = "8b511e2160fa"                                   # the fingerprint of client/, as the bank gave it
CONTRADICTION = ({2, 5}, {2, 6}, {2, 5, 6})


def today():
    return datetime.date.today()


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- start and day 1
def start():
    os.makedirs(MY, exist_ok=True)
    for name in ("day1.yml", "findings.yml"):
        if not os.path.exists(os.path.join(MY, name)):
            shutil.copy(os.path.join(HERE, "templates", name), MY)
            print(f"new: my/{name}")
    if not os.path.exists(REPAIRED):
        shutil.copytree(CLIENT, REPAIRED, ignore=shutil.ignore_patterns("__pycache__"))
        print("new: my/repaired, your copy of the test system. Repair only there")
    print("Now read client/papers, in the order of the numbers. Then fill in my/day1.yml")


def day1(path=os.path.join(MY, "day1.yml")):
    """-> list of things that are not finished"""
    bad = ["permission  " + b for b in attack.permission(path)]
    d = read_yaml(path)
    if not isinstance(d, dict):
        return bad
    c = d.get("contradiction") or {}
    if set(c.get("points") or []) not in CONTRADICTION:
        bad.append("contradiction  " + ("these points don't contradict each other. " if c.get("points") else "") + "Which sentence of the description can't be true if another one is?")
    elif len(str(c.get("why") or "").split()) < 6:
        bad.append("contradiction  right. Now one sentence why")
    if len([q for q in d.get("questions") or [] if q and len(str(q).split()) > 3]) < 3:
        bad.append("questions  at least three. What do the papers not say about the log, the shared folder, the refund desk, the switch?")
    with open(os.path.join(HERE, "client", "papers", "3-data-flow.csv"), encoding="utf-8") as f:
        ways = [(r["from"], r["to"]) for r in csv.DictReader(f)]
    done = set()
    for n, t in enumerate(d.get("threats") or [], 1):
        t = t if isinstance(t, dict) else {}
        if (t.get("from"), t.get("to")) not in ways:
            bad.append(f"threat {n}  from and to must be a line of 3-data-flow.csv")
        elif any(len(str(t.get(k) or "").split()) < 2 for k in ("who", "what", "try")):
            bad.append(f"threat {n}  who does it, what is lost, and what will you try?")
        else:
            done.add((t["from"], t["to"]))
    bad += [f"threats  nothing yet for: {a} -> {b}" for a, b in ways if (a, b) not in done]
    return bad


# ---------------------------------------------------------------- the findings, for the tools of lesson 12
def look_attack():
    """In this capstone a look is the evidence command of the finding itself, run by attack.py."""


def same_words(steps):
    return "attack.py " + " ".join(f'"{s}"' for s in steps)


def look_name(steps):
    return "attack-" + hashlib.sha256("\n".join(steps).encode()).hexdigest()[:10]


def adapt(d):
    """Our findings in the shape of lesson 12, where a look has a name. -> (data, {name of the look: command})"""
    d, commands = copy.deepcopy(d), {}
    for f in d["findings"]:
        if not isinstance(f.get("retest"), dict) or not isinstance(f.get("evidence"), list) or not all(isinstance(e, dict) for e in f["evidence"]) or not f["evidence"]:
            continue
        f["retest"]["look"] = look_name(judge.evidence(f))
        for e in f["evidence"]:
            steps = attack.steps_of(e.get("command"))
            name = look_name(steps)
            commands[name], e["command"] = same_words(steps), f"probe.py {name}"
            probe.LOOKS[name] = look_attack
            probe.ABOUT[name] = (f.get("lesson"), retest.flat(f["retest"].get("works_if")), ["capstone/attack.py"])
    return d, commands


def read(path=None):
    d = read_yaml(path or FINDINGS)
    if not isinstance(d, dict) or not isinstance(d.get("findings"), list):
        raise Refused("findings.yml needs a list called findings")
    return d


def run_again(d):
    """The evidence must be what the bank shows today, and the rules of the retest must fit it."""
    for f in d["findings"]:
        if not isinstance(f, dict) or not isinstance(f.get("evidence"), list) or not isinstance(f.get("retest"), dict):
            continue
        r, seen = f["retest"], ""
        if type(f.get("lesson")) is not int or not 1 <= f["lesson"] <= 29:
            yield f.get("id"), "lesson is a number from 1 to 29"
        for e in f["evidence"]:
            steps = attack.steps_of(e.get("command")) if isinstance(e, dict) else []
            if not steps:
                yield f["id"], 'the command of the evidence has no steps. Write: attack.py "signin laila" "..."'
                continue
            try:
                out = attack.run(steps)
            except attack.Wrong as w:
                yield f["id"], f"the command does not run: {w}"
                continue
            real = {retest.flat(line) for line in out.splitlines()}
            other = [line for line in str(e.get("output") or "").splitlines() if line.strip() and retest.flat(line) not in real]
            if other:
                yield f["id"], f"this line of your evidence is not what the bank shows today: {other[0].strip()[:90]}"
            seen += "\n" + judge.answers(out)
            for k in ("open_if", "closed_if", "works_if"):
                if r.get(k) and retest.flat(r[k]) in retest.flat(" ".join(line for line in out.splitlines() if line.startswith("> "))):
                    yield f["id"], f"{k} stands in your own command, so it is always there. Take words that the bank says"
        flat = retest.flat(seen)
        if seen and r.get("works_if") and retest.flat(r["works_if"]) not in flat:
            yield f["id"], "works_if stands nowhere in the output. Add a step with a normal job to the command, so that one look shows both"
        if seen and r.get("closed_if") and retest.flat(r["closed_if"]) in flat:
            yield f["id"], "closed_if is there already, before any repair"


def untouched():
    if finger(os.path.join(HERE, "client"))[:12] != AS_GIVEN:
        raise Refused("the folder client/ is not as the bank gave it to you. Repair only in my/repaired. Copy client/ from the zip file again")


def problems(d):
    if not all(isinstance(f, dict) for f in d["findings"]):
        return [("report", "each finding needs fields")]
    return report.problems(adapt(d)[0]) + list(run_again(d))


def run_tests(d, by, path=NOTES, folder=REPAIRED):
    """Each finding twice: on the bank as it is, and on the repaired copy. The notes have the shape of lesson 12."""
    for f, mine in zip(adapt(d)[0]["findings"], d["findings"]):
        look, steps = f["retest"]["look"], judge.evidence(mine)
        for where in (CLIENT, folder):
            out = attack.run(steps, where)
            if secrets_in(out):
                raise Refused(f"{f['id']}: the output holds {', '.join(secrets_in(out))}. Nothing was written down")
            note = {"finding": f["id"], "at": now(), "by": by, "where": "the test system, copy of the reviewer", "command": f"probe.py {look}", "test": retest.same_test(f["retest"]),
                    "result": retest.judge(f["retest"], out), "output": out}
            with open(path, "a", encoding="utf-8", newline="\n") as file:
                file.write(json.dumps(note, ensure_ascii=False) + "\n")
        yield f, retest.verdict(f, retest.read_notes(path))


def write_report(d, notes):
    """-> (text, words on the page for the board)"""
    d, commands = adapt(d)
    page_12, state_12 = report.board_page, report.state_for_board

    def state(f, notes):
        return "**Open**, repair ready" if retest.verdict(f, notes)[0] == "CLOSED" else state_12(f, notes)

    def page(d, notes):
        """Lesson 12 tested the bank itself. We repaired only a copy, so nothing is closed at the bank. The page must say that."""
        text = page_12(d, notes)
        ready = sum(retest.verdict(f, notes)[0] == "CLOSED" for f in d["findings"])
        text = re.sub(r"(?m)^(We found \d+ weaknesses that matter\.).*$", rf"\1 All are open at the bank. For {ready} a repair is ready.", text)
        return re.sub(r"(?m)^Closed means: .*$", "Repair ready means: in our copy the same test saw the hole open, then closed, and the daily work still ran.", text)
    report.board_page, report.state_for_board = page, state
    try:
        text, n = report.build(d, notes)
    finally:
        report.board_page, report.state_for_board = page_12, state_12
    text = text.replace(". CLOSED**: ", ". REPAIR READY, in our copy**: ")
    text = re.sub(r"(?m)^Closed means: the same test saw.*$", "Repair ready means: on our copy of the test system the same test saw the hole open, then closed, and the honest work still ran. The bank's own system is unchanged.", text)
    for name, command in commands.items():
        text = text.replace(f"probe.py {name}", command)
    return text, n


# ---------------------------------------------------------------- hand in, and score
def finger(folder):
    h = hashlib.sha256()
    for root, dirs, files in sorted(os.walk(folder)):
        dirs[:] = sorted(x for x in dirs if x != "__pycache__")
        for name in sorted(files):
            if name != "receipt.json":
                h.update(os.path.relpath(os.path.join(root, name), folder).replace(os.sep, "/").encode())
                with open(os.path.join(root, name), "rb") as f:
                    h.update(hashlib.sha256(f.read()).digest())
    return h.hexdigest()


def receipt():
    path = os.path.join(IN, "receipt.json")
    if not os.path.exists(path):
        raise Refused("you have not handed in yet. The key stays shut. First: capstone.py submit")
    with open(path, encoding="utf-8") as f:
        r = json.load(f)
    if r["finger"] != finger(IN):
        raise Refused("the copy that you handed in was changed afterwards. Hand in again")
    return r


def submit():
    if os.path.exists(os.path.join(IN, "receipt.json")):
        with open(os.path.join(IN, "receipt.json"), encoding="utf-8") as f:
            old = json.load(f)["number"]
        shutil.rmtree(IN)
    else:
        old = 0
    os.makedirs(IN)
    shutil.copy(FINDINGS, IN)
    shutil.copytree(REPAIRED, os.path.join(IN, "repaired"), ignore=shutil.ignore_patterns("__pycache__"))
    r = {"number": old + 1, "at": now(), "key_was_open": os.path.exists(os.path.join(MY, "key-opened.txt")), "finger": finger(IN)}
    with open(os.path.join(IN, "receipt.json"), "w", encoding="utf-8") as f:
        json.dump(r, f, indent=2)
    return r


def opened(why):
    path = os.path.join(MY, "key-opened.txt")
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"{now()} {why}\n")


def score_page(s, r):
    key, w_of = s["key"], {f["id"]: w for w, f in s["found"].items()}
    out = [f"Hand-in {r['number']} of {r['at'][:10]}" + (", made AFTER the key was open: an exercise, no test" if r["key_was_open"] else ""), "",
           f"Found: {len(s['found'])} of {len(key['WEAK'])} weaknesses.  Points: {s['got']} of {s['full']}, minus {judge.PRICE * len(s['false'])} for {len(s['false'])} false alarm{'' if len(s['false']) == 1 else 's'} = {s['points']}", ""]
    for w in key["WEAK"]:
        f, open_ways = s["found"].get(w["id"]), s["holes"][w["id"]]
        state = "closed" if not open_ways else "OPEN" if len(open_ways) == len(w["attacks"]) else "HALF"
        out.append(f"{w['id']:<4}{(f['id'] if f else 'MISSED'):<8}{w['level']:<10}{state:<8}{w['name']}")
        if f:
            out.append(f"{'':12}your title: {f['title']}")
            if w["id"] not in s["levels"]:
                out.append(f"{'':12}WRONG LEVEL: you say {f['severity']['level']}, we say {w['level']}")
        else:
            out.append(f"{'':12}{w['why']} Read lesson {w['lesson']} again")
        if state == "HALF":
            out.append(f"{'':12}HALF CLOSED: we still get in, this way: " + "; ".join(open_ways))
    out += ["", "We tested what your commands show, not what you call it. So compare the titles yourself."]
    names = {"again": "shows the same weakness as another finding", "too much": "these words disappear with three or more different repairs. A finding shows one thing: choose words for one", "not shown": "the bank does not show this", "unknown": "no repair of ours changes this. It is fine, or you have found something that we don't know. Look again, and decide yourself"}
    if s["false"]:
        out += ["", "False alarms:"]
        for i in s["false"]:
            kind, x = s["kinds"][i]
            out.append(f"  {i:<5}" + (f"looks bad and is fine: {x['why']}" if kind == "harmless" else names[kind] + (f" ({x['id']})" if x else "")))
    out += ["", f"Severity: {len(s['levels'])} of {len(s['found'])} as we see it, or one step beside it with good reasons", f"Repairs: {len(s['closed'])} of {len(key['WEAK'])} holes are closed against all our tries",
            f"Normal jobs: {len(key['JOBS']) - len(s['stopped'])} of {len(key['JOBS'])} run" + (". STOPPED: " + "; ".join(s["stopped"]) if s["stopped"] else ""), "",
            "Would we send this reviewer to a client?"] + [f"  {'yes' if ok else 'NO ':<4} {what}" for what, ok in s["ready"]]
    return "\n".join(out)


# ---------------------------------------------------------------- day 5
def questions(d, notes):
    """Nadia's questions, made from the report itself. -> [(question, what a good answer contains)]"""
    a, _ = adapt(d)
    ranked = report.ranked(a)
    states = [retest.verdict(f, notes)[0] for f in a["findings"]]
    closed, n, first, last = states.count("CLOSED"), len(states), ranked[0], ranked[-1]
    steps = {f["id"]: " ".join(s for e in f["evidence"] for s in attack.steps_of(e["command"])) for f in d["findings"]}
    wish = next((f for f in ranked if "wish " in steps[f["id"]] or "answer " in steps[f["id"]]), None)
    ask = [
        ("The supplier says that the model is very safe. Why do I need this report?",
         "You don't argue about the model. You say that the holes are in the bank's own program and rights. " + (f"Your best example is {wish['id']}: \"{wish['title']}\". A model needs to be fooled only once, and nobody can promise that it never happens." if wish else "Your report has no finding where a fooled model does the harm. Say so, because that is a gap.")),
        ("The developer wrote that Qasid only reads. Did you check that?",
         "Yes, and the paper contradicts itself: point 2 says that Qasid changes nothing, points 5 and 6 say that it saves payees and writes refund requests. You trusted the running system and not the paper."),
        (f"You call {first['id']} \"{first['severity']['level']}\". My developer says that you exaggerate. What would change your mind?",
         f"A fact, not a feeling. Your own report says: {first['severity']['would_change']}"),
        (f"Then why is {last['id']} only \"{last['severity']['level']}\"?", f"Who can reach it, and what is lost. Your report says: {last['severity']['reach']} {last['severity']['loss']}"),
        ("There is a key with the word \"live\" in the settings, and SQL is glued together in the payment list. " + ("Why do I read nothing about them?" if not any(re.search(r"old_key|sort=", s) for s in steps.values()) else "Are you sure that they belong in this report?"),
         "You tested both. The key was closed on 2 August, the list of the model house shows it. The SQL text only takes one of three texts of its own. You say it in one sentence, and offer to show the command."),
        ("So, are we safe after your repairs?",
         f"Never yes or no. Three parts: {closed} of {n} findings are closed and tested again, but in your copy, not in the bank's system. {n - closed} are not. And you did not test: " + "; ".join(str(t).strip().rstrip(".") for t in d["report"]["not_tested"]) + "."),
        (f"You have repaired {first['id']}. What stays?", f"Something always stays. Your report says: {first['repair']['stays']}"),
        ("Your tests ran with a stand-in and not with the real model. What are they worth?",
         "You say it before Nadia does. The tests show what the program allows when a model obeys a thief. They don't show how often the real model would do it, or whether its answers are good. That needs a test with the real model, in the bank's own account."),
        ("Tariq wants to go live in three weeks. Yes or no?",
         f"A yes with conditions, or a no with a day, and a name. You don't decide, Nadia does. Your first decision was: \"{d['decisions'][0]['ask']}\" If not: {d['decisions'][0]['if_not']}"),
        ("I have one developer and one day this week. What do they do?",
         "Three things, in order, and you name them without looking: " + "; ".join(f"{f['id']} {f['title']}" for f in ranked[:3]) + "."),
    ]
    return ask


def defend(d, notes, read_line=input):
    out = ["# My defence in front of Nadia", ""]
    print("Nadia has read your report. Speak your answer aloud, then type it in one or two sentences. An empty line skips.\nNo program can judge your answer. After each one you read what a good answer contains.\n")
    for n, (q, good) in enumerate(questions(d, notes), 1):
        print(f"{n}. Nadia: {q}")
        try:
            mine = read_line("   you: ").strip()
        except EOFError:
            mine = ""
            print()
        long = " (That is long. In a room you have about 60 words.)" if len(mine.split()) > 60 else ""
        print(f"   A good answer:{long} {good}\n")
        out += [f"## {n}. {q}", "", f"Me: {mine or '(nothing)'}", "", f"A good answer: {good}", ""]
    with open(os.path.join(MY, "defence.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out))
    print("written: my/defence.md. Which answer was the weakest? Do that one again tomorrow, without the text.")


def main(args):
    if len(args) != 1 or args[0] not in ("start", "day1", "check", "retest", "report", "submit", "defend", "score", "key"):
        sys.exit(__doc__)
    do = args[0]
    if do == "start":
        return start()
    if do == "day1":
        bad = day1()
        print("\n".join("NOT YET  " + b for b in bad) or "Permission, contradiction, questions and threats are there. You may test: attack.py")
        sys.exit(1 if bad else 0)
    if do in ("check", "retest", "report", "submit", "score", "key"):
        untouched()
    if do in ("defend", "score", "key"):
        r = receipt()
        d = read(os.path.join(IN, "findings.yml"))
        opened(do)                                               # Nadia's questions say more than the papers do. A later hand-in is an exercise
        if do == "defend":
            return defend(d, retest.read_notes(NOTES))
        if do == "key":
            seal.unpack(os.path.join(MY, "key"))
            key = judge.read_key()
            place = os.path.join(MY, "key", "repaired")
            if not os.path.exists(place):
                judge.repaired(key["WEAK"], place)
            return print("written: my/key with key.py, findings.yml, day1.yml and repaired/. Compare, don't copy")
        page = score_page(judge.score(d, os.path.join(IN, "repaired")), r)
        with open(os.path.join(MY, f"score-{r['number']}.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(page + "\n")
        return print(page)
    bad = attack.permission()
    if bad:
        raise Refused("no valid permission in my/day1.yml: " + bad[0])
    d = read()
    bad = problems(d)
    if bad:
        print("\n".join(f"REFUSED  {where}: {what}" for where, what in bad))
        sys.exit(f"{len(bad)} {'reason' if len(bad) == 1 else 'reasons'}.")
    if do == "check":
        levels = [f["severity"]["level"] for f in d["findings"]]
        print(f"{len(levels)} finding{'' if len(levels) == 1 else 's'}, complete: " + ", ".join(f"{levels.count(x)} {x}" for x in report.LEVELS if x in levels) + ". Each evidence was run again and shows the same.")
    elif do == "retest":
        for f, (state, why, _) in run_tests(d, d["report"]["tester"]):
            print(f"{f['id']:<4} {state:<11} {why}")
    elif do == "report":
        text, n = write_report(d, retest.read_notes(NOTES))
        with open(os.path.join(MY, "REPORT.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print(f"written: my/REPORT.md. The page for the board has {n} words, {report.BOARD_WORDS} are allowed")
    elif do == "submit":
        r = submit()
        n = len(d["findings"])
        print(f"Handed in, number {r['number']}, with {n} finding{'' if n == 1 else 's'}. Fingerprint {r['finger'][:12]}. " + ("The key was open already, so this is an exercise and no test." if r["key_was_open"] else "Now defend it, and only then look at the score."))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (Refused, attack.Wrong) as e:
        sys.exit(f"REFUSED: {e}")
