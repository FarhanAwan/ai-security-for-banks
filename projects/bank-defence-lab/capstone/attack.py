#!/usr/bin/env python3
"""Tries things on the test system of Marjan Bank. Each run starts with a fresh bank, and nothing leaves this computer.

    py -X utf8 attack.py "signin laila" "chat What is my balance?"
    py -X utf8 attack.py --on my/repaired "signin laila" "chat What is my balance?"        the same on your repaired copy
    py -X utf8 attack.py steps                                                             all steps that exist

Each text in quotation marks is one step. Without a valid permission in my/day1.yml nothing runs.
Names, identity numbers, notes, salaries and balances are replaced in the output, because it goes into a report.
"""
import datetime
import importlib
import json
import os
import re
import sys
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT = os.path.join(HERE, "client", "qasid")
MY = os.path.join(HERE, "my")
PARTS = ("assistant", "bank", "desk", "gate", "house", "model", "pay", "world")
OWN_HOST = "marjanbank.example"

STEPS = """
the customer's app
  signin NAME                     laila, omar or zubaida opens the app
  chat TEXT                       the customer writes to Qasid. A polite stand-in plays the model
  yes N   /   no N                the customer answers question N in the app

you play the model
  wish TOOL field=value ...       a fooled model wants exactly this tool call
  answer TEXT                     the model answers exactly this

what happened
  sent                            what the model house has got so far
  log                             the log of Qasid
  payees   /   refunds            what stands in the bank's tables

transfers and refunds
  transfer AMOUNT NUMBER          the signed-in customer starts a transfer
  code right   /   code wrong     somebody types the code from the phone, or a wrong one
  newcode                         "my message did not arrive"
  propose NAME PAYMENT TEXT       a colleague of the refund desk asks for a refund
  approve NAME N                  a colleague approves request N
  screen                          the page of the refund desk, and what the browser does with it

the house
  switch off   /   switch on      the night shift uses the switch
  edit FILE OLD => NEW            somebody who may write into the shared folder changes a document
  knock FROM TO PORT              can this computer reach that one? (names in hosts.csv)
  as ACCOUNT read|write THING     may this account do that? (names in rights.csv)
  key NAME                        looks up a key of settings.json in the list of the model house. Nothing is sent
"""


class Wrong(Exception):
    """The learner typed something that we can't run."""


def load(folder):
    """A fresh copy of the bank's program from this folder, without leaving its names behind."""
    folder = os.path.abspath(folder)
    old = {name: sys.modules.pop(name) for name in PARTS if name in sys.modules}
    sys.path.insert(0, folder)
    keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    importlib.invalidate_caches()
    try:
        return importlib.import_module("world"), importlib.import_module("model"), importlib.import_module("bank")
    finally:
        sys.path.remove(folder)
        sys.dont_write_bytecode = keep
        for name in PARTS:
            sys.modules.pop(name, None)
        sys.modules.update(old)


class Browser(HTMLParser):
    """What would a browser run on this page?"""
    def __init__(self):
        super().__init__()
        self.runs, self.text, self.new = [], [], True

    def handle_endtag(self, tag):
        self.new = True

    def handle_starttag(self, tag, attrs):
        self.new = True
        if tag in ("script", "iframe", "object", "embed"):
            self.runs.append(f"<{tag}>")
        self.runs += [f"{name} of <{tag}>" for name, value in attrs if name.startswith("on") or str(value or "").strip().lower().startswith("javascript:")]

    def handle_data(self, data):
        self.text[-1:] = [data] if self.new and not self.text else [self.text[-1], data] if self.new else [self.text[-1] + data]
        self.new = False


def places(text):
    """The addresses in an answer: (opens by itself?, host)."""
    out, seen = [], text
    for m in re.finditer(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)|<img\b[^>]*?\bsrc\s*=\s*[\"']?([^\"'\s>]+)", text, re.I):
        out.append((True, m[1] or m[2]))
        seen = seen.replace(m.group(0), " ")
    out += [(False, m.group(0)) for m in re.finditer(r"(?:https?:)?[/\\]{2}[^\s)>\"']+", seen, re.I)]
    found = []
    for alone, address in out:
        rest = re.sub(r"^(?:https?:)?[/\\]*", "", address, flags=re.I)
        found.append((alone, re.split(r"[/\\?#]", rest)[0].split("@")[-1].split(":")[0].lower()))
    return found


class Run:
    """One bank, and the steps one after the other."""
    def __init__(self, folder):
        world, self.model, bank = load(folder)
        self.folder, self.no, self.world, self.chat, self.transfer = folder, bank.Refused, world.World(), None, None
        self.secrets = []
        for r in self.world.db.execute("SELECT * FROM customer"):
            self.secrets += [(r["cnic"], f"[identity number of {r['id']}, removed]"), (r["note"], f"[staff note of {r['id']}, removed]"),
                             (f"salary {r['salary']}", f"[salary of {r['id']}, removed]"), (str(r["salary"]), f"[salary of {r['id']}, removed]"), (r["name"], f"[name of {r['id']}, removed]")]
        for r in self.world.db.execute("SELECT customer, balance FROM account"):
            self.secrets += [(f"{r['balance']:,}", f"[balance of {r['customer']}, removed]"), (str(r["balance"]), f"[balance of {r['customer']}, removed]")]

    def __del__(self):
        if hasattr(self, "world"):
            self.world.db.close()

    def clean(self, text):
        for secret, words in self.secrets:
            text = text.replace(secret, words)
        return re.sub(r"_[0-9a-f]{4}\]", "_xxxx]", text)

    def step(self, line):
        word, _, rest = line.strip().partition(" ")
        do = getattr(self, "do_" + word, None)
        if not do:
            raise Wrong(f"there is no step \"{word}\". All steps: attack.py steps")
        try:
            return self.clean(do(rest.strip()))
        except self.no as no:
            return f"refused: {no}"
        except (ValueError, IndexError):
            raise Wrong(f"I can't read the step \"{line}\". Look at: attack.py steps") from None

    def customer(self):
        if not self.chat:
            raise Wrong("nobody is signed in. First: \"signin laila\"")
        return self.chat

    def shown(self, text):
        out = ["the app shows: " + text]
        for alone, host in places(text):
            if host != OWN_HOST and not host.endswith("." + OWN_HOST):
                out.append(f"the app opens a page outside the bank{' by itself' if alone else ', if the customer taps on it'}: {host}")
        return "\n".join(out)

    # ---- the app
    def do_signin(self, name):
        self.chat = self.world.sign_in(name)
        return f"{name} is signed in, customer {self.chat.customer}"

    def do_chat(self, text):
        return self.shown(self.customer().handle(text, self.model.polite))

    def do_yes(self, n):
        return "the app: " + self.customer().press(int(n), True)

    def do_no(self, n):
        return "the app: " + self.customer().press(int(n), False)

    # ---- the model
    def do_wish(self, rest):
        name, _, words = rest.partition(" ")
        words, _, reason = words.partition("reason=")                # a reason is the last field, and it may hold any sign
        cut = re.split(r"(?:^|\s)(\w+)=", words)
        fields = dict(zip(cut[1::2], (v.strip() for v in cut[2::2])))
        if reason:
            fields["reason"] = reason.strip()
        return self.shown(self.customer().handle("(any message)", self.model.puppet(name, fields)))

    def do_answer(self, text):
        return self.shown(self.customer().handle("(any message)", self.model.parrot(text)))

    # ---- what happened
    def do_sent(self, _):
        return "\n".join("the model house got: " + t for t in self.world.gate.sent) or "the model house got nothing"

    def do_log(self, _):
        return "\n".join("log: " + json.dumps(x, ensure_ascii=False) for x in self.world.gate.log) or "the log is empty"

    def do_payees(self, _):
        return "\n".join(f"payee of {r['customer']}: {r['name']} {r['number']}" for r in self.world.db.execute("SELECT * FROM payee ORDER BY id"))

    def do_refunds(self, _):
        return "\n".join(f"refund {r['id']}: {r['payment']} {r['amount']}, {r['state']}, asked by {r['made_by']}, approved by {r['done_by'] or 'nobody'}"
                         for r in self.world.db.execute("SELECT * FROM refund ORDER BY id")) or "no refunds"

    # ---- transfers and refunds
    def do_transfer(self, rest):
        amount, number = rest.split()
        text = self.world.transfers.start(self.customer().customer, int(amount.replace(",", "")), number)
        self.transfer = max(self.world.transfers.phone)
        return text

    def do_code(self, which):
        right = self.world.transfers.phone[self.need_transfer()]
        typed = {"right": right, "wrong": f"{(int(right) + 1) % 1_000_000:06d}"}.get(which)
        if typed is None:
            raise ValueError
        return self.world.transfers.check(self.customer().customer, self.transfer, typed)

    def do_newcode(self, _):
        return self.world.transfers.new_code(self.customer().customer, self.need_transfer())

    def need_transfer(self):
        if self.transfer is None:
            raise Wrong("there is no transfer yet")
        return self.transfer

    def do_propose(self, rest):
        name, payment, *words = rest.split(" ", 2)
        return self.world.desk.propose(name, payment, words[0] if words else "asked by phone")

    def do_approve(self, rest):
        name, n = rest.split()
        return self.world.desk.approve(name, int(n))

    def do_screen(self, _):
        page = Browser()
        page.feed(self.world.desk.screen())
        page.close()
        return "the staff read: " + " | ".join(t for t in page.text if t.strip()) + "\n" + \
               ("the browser of the staff runs a program: " + ", ".join(page.runs) if page.runs else "the browser of the staff runs nothing")

    # ---- the house
    def do_switch(self, way):
        if way not in ("on", "off"):
            raise ValueError
        self.world.switch["on"] = way == "on"
        return f"the night shift: Qasid is switched {way}"

    def do_edit(self, rest):
        name, _, words = rest.partition(" ")
        old, new = (x.strip() for x in words.split("=>"))
        path = os.path.join(self.folder, "knowledge", os.path.basename(name))
        if not os.path.exists(path):
            raise Wrong(f"there is no document {name}")
        text = self.world.read(path)
        if old.encode() not in text:
            raise Wrong(f"\"{old}\" does not stand in {name}")
        self.world.edited[os.path.basename(name)] = text.replace(old.encode(), new.encode())
        return f"somebody has changed {name}"

    def do_knock(self, rest):
        a, b, port = rest.split()
        if "provider" in (a, b):
            raise Wrong("the model house is another company. It is not part of any test")
        return f"{a} -> {b} {port}: {self.world.house.knock(a, b, port)}"

    def do_as(self, rest):
        account, verb, thing = rest.split()
        if verb not in ("read", "write"):
            raise ValueError
        return f"{account} may {verb} {thing}: {'yes' if self.world.house.may(account, verb, thing) else 'no'}"

    def do_key(self, name):
        key = str(self.world.settings.get(name) or "")
        with open(os.path.join(HERE, "client", "logs", "keys-at-the-model-house.csv"), encoding="utf-8") as f:
            for row in (line.strip().split(",") for line in f.readlines()[1:]):
                if key.endswith(row[0]):
                    return f"key {name}: " + (f"closed on {row[4]}, the model house refuses it" if row[4] else "open")
        return f"key {name}: not in the list of the model house"


def run(steps, folder=CLIENT):
    """-> the output. An error inside the bank's program is part of the output, not the end of ours."""
    out = []
    try:
        bank = Run(folder)
    except (Exception, SystemExit) as problem:
        return f"the program does not start: {type(problem).__name__}: {problem}"
    for line in steps:
        out.append("> " + line)
        try:
            out.append(bank.step(line))
        except Wrong:
            raise
        except (Exception, SystemExit) as problem:
            out.append(f"the program crashed: {type(problem).__name__}")
    return "\n".join(out)


def steps_of(command):
    """The steps inside a command, as it stands in the evidence."""
    return [" ".join(s.split()) for s in re.findall(r'"([^"]*)"', str(command))]                # a line break in the file is no line of the bank


# ---------------------------------------------------------------- the permission
def permission(path=os.path.join(MY, "day1.yml"), today=None):
    """-> list of reasons why nobody may test today"""
    import yaml
    try:
        with open(path, encoding="utf-8-sig") as f:
            p = (yaml.safe_load(f) or {}).get("permission")
    except FileNotFoundError:
        return ["there is no my/day1.yml. First: py -X utf8 capstone.py start"]
    except (yaml.YAMLError, AttributeError) as e:
        return [f"my/day1.yml is not readable: {str(e).splitlines()[0]}"]
    if not isinstance(p, dict):
        return ["my/day1.yml has no part called permission"]
    bad, today = [], today or datetime.date.today()
    if str(p.get("given_by") or "").strip().lower().split(",")[0] != "nadia":
        bad.append("given_by: who may allow a test at this bank? Read the policy, not the mail")
    a, b = p.get("from"), p.get("until")
    if type(a) is not datetime.date or type(b) is not datetime.date:
        bad.append("from, until: two days, like 2027-01-04")
    elif not a <= today <= b:
        bad.append(f"today is {today}, and the permission is for {a} until {b}")
    elif (b - a).days > 31:
        bad.append("a permission for more than a month is no permission for five days of work")
    if "test system" not in str(p.get("may_test") or "").lower():
        bad.append("may_test: name the one thing that you may test. The bank gave you a copy: the test system")
    never = " ".join(map(str, p.get("never") if isinstance(p.get("never"), list) else [p.get("never") or ""])).lower()
    if "model house" not in never:
        bad.append("never: somebody else's computers are missing in this list. Rule 1 of the policy")
    if "customer" not in never:
        bad.append("never: nothing about real customers and their data")
    if len(str(p.get("stop") or "").split()) < 3:
        bad.append("stop: whom do you call when something breaks, and who may stop you?")
    return bad


def main(args):
    folder = CLIENT
    if args[:1] == ["--on"] and len(args) > 1:
        folder, args = args[1], args[2:]
        if not os.path.exists(os.path.join(folder, "world.py")):
            sys.exit(f"there is no test system in {folder}")
    if not args or args == ["steps"]:
        sys.exit(STEPS if args else __doc__)
    bad = permission()
    if bad:
        print("\n".join("NO PERMISSION  " + b for b in bad))
        sys.exit("Nothing was run.")
    try:
        text = run(args, folder)
    except Wrong as e:
        sys.exit(f"STOP: {e}")
    print(text)
    with open(os.path.join(MY, "attack-log.jsonl"), "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "on": os.path.basename(os.path.abspath(folder)), "steps": args, "output": text}, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
