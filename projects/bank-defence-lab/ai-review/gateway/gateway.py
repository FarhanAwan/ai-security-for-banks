"""Lesson 28: one door between the bank and a model. It takes few fields, covers numbers, checks the answer, and writes a log without secrets.

    py -X utf8 gateway.py "Why the fee? My CNIC is 00000-1234567-1"                 the whole way of one message
    py -X utf8 gateway.py --model fooled "..."                                      a stand-in that obeys a hidden order
    py -X utf8 gateway.py --task card_state "..."                                   another task gets other fields
    py -X utf8 gateway.py log                                                       what the log holds
    py -X utf8 gateway.py off      (and: on)                                        the switch: no message goes to a model any more

The model is a stand-in, see model.py. Customer and numbers are invented.
"""
import argparse
import hashlib
import hmac
import html
import json
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

from formats import find, invisible, only_signs
from model import MODELS

LOG = Path(__file__).with_name("gateway-log.jsonl")
SWITCH = Path(__file__).with_name("SWITCHED-OFF")           # if this file exists, no message goes to a model
HOSTS = {"help.sitarabank.example"}                         # the only places that an answer may link to
MAX_LETTERS, CALLS_A_DAY = 1500, 20
HELLO = "This answer was written by an AI of Sitara Bank."
SORRY = "A colleague will answer you. Your message is with our staff."

# What each task really needs. A field that is not in this list never leaves the bank.
FIELDS = {"fee_question": ("last_fee", "fee_date"), "card_state": ("card_state",), "opening_hours": ()}

CUSTOMER = {"id": "C-201", "name": "Sana Karimi", "cnic": "05825-9706008-5", "iban": "PK36SITA0000001123456702", "phone": "0399-1012941",
            "address": "House 0, Example Street, Karachi", "born": "1990-01-01", "balance": "184,300 rupees", "salary": "92,000 rupees",
            "last_fee": "700 rupees for a second card", "fee_date": "2026-12-20", "card_state": "active"}

LABEL = re.compile(r"\[[A-Z]+_\d+(?:_[0-9a-f]*)?\]", re.I)
LINK = re.compile(r"(?:[a-z][a-z0-9+.\-]*:)?/{2,}([^\s/)\"'<>?#]*)"        # with two slashes, any spelling of the first part
                  r"|(?:https?:|www\.|data:|javascript:)"                    # other ways that browsers accept: never allowed
                  r"|\b((?:[\w\-]+\.)+[^\W\d_]{2,}|\d+(?:\.\d+){3})\b", re.I)      # a bare name or address: many chat apps make a link of it


class Vault:
    """Label -> real value, for one message only. It never leaves the bank and is never written down."""
    def __init__(self):
        self.tag, self.real, self.count = secrets.token_hex(2), {}, {}

    def label(self, kind, value):
        for known, v in self.real.items():
            if only_signs(v) == only_signs(value) and known.startswith(f"[{kind}_"):
                return known                                # the same number gets the same label, also with other blanks or dashes
        self.count[kind] = self.count.get(kind, 0) + 1
        name = f"[{kind}_{self.count[kind]}_{self.tag}]"
        self.real[name] = value
        return name

    def cover(self, text, known=()):
        for value, kind in known:                           # what the bank already knows, such as the name of the signed-in person
            text = re.sub(rf"\b{re.escape(value)}\b", lambda m, k=kind: self.label(k, m.group()), text, flags=re.I)
        out, last = "", 0
        for start, end, kind in find(text):
            out += text[last:start] + self.label(kind, text[start:end])
            last = end
        return out + text[last:]

    def restore(self, text):
        for name, value in self.real.items():
            text = text.replace(name, value)
        return text


def check_answer(answer, vault):
    """None if the answer may go out, else the reason for the no. The text of a model is the text of a stranger."""
    text = "".join(c for c in html.unescape(answer) if not invisible(c)).replace("\\", "/")     # as a browser reads it: &#48; is a 0, both slashes are one
    if not text.strip():
        return "an empty answer"
    for m in LINK.finditer(text):
        if (m.group(1) or m.group(2) or "").lower() not in HOSTS:
            return "a link to a place that is not on the list"
        if vault.tag in re.split(r"\s", text[m.start():], maxsplit=1)[0].lower():
            return "customer data in a link"
    if re.search(r"<[a-z!/]|!\[", text, re.I):
        return "a picture or HTML"
    rest = text                                             # what is left when our own labels are taken out
    for name in vault.real:
        rest = rest.replace(name, " ")
    if any(not place.lower().startswith("https:") for place in re.findall(r"\]\(\s*([^\s)]*)", rest)):
        return "a link to a place that is not on the list"  # [text](/somewhere) stays on our own site, and can still carry data
    if LABEL.search(rest) or vault.tag in rest.lower():
        return "a label that we never gave, or a broken one"
    plain = re.sub(r"[*_`~]|\b20\d\d-\d\d-\d\d\b", "", rest)         # bold signs can cut a number in two, and a date is no number
    if find(plain, "careful"):                              # stricter than on the way out: here a false alarm costs one person's answer
        return "a number that we did not send"
    return None


def reference_key():
    """The key that turns a customer number into a reference. It lies outside this project, in your home folder."""
    path = Path.home() / ".bank-defence-lab" / "log.key"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(secrets.token_hex(32))
    return bytes.fromhex(path.read_text().strip())


class Gateway:
    def __init__(self, ask, model_name, log=LOG, key=None, switch=SWITCH):
        self.ask, self.model_name, self.log, self.switch = ask, model_name, Path(log), Path(switch)
        self.key = key or reference_key()                   # always the same key, so that one customer keeps one reference
        self.calls, self.last = {}, {}                      # in a real bank the count lives in a database, not in memory

    def handle(self, task, customer, message):
        """One message, from the customer to the customer."""
        vault, prompt, answer = Vault(), "", None
        message = "".join(c for c in message if not invisible(c))       # nobody can see them, and they can cut a number in two
        why = self._before(task, customer, message)
        if not why:
            try:
                fields = "\n".join(f"{f}: {customer[f]}" for f in FIELDS[task])
                names = [customer["name"], customer["name"].replace(" ", "")] + [part for part in customer["name"].split() if len(part) > 2]
                prompt = vault.cover(f"{fields}\nmessage: {message}", [(n, "NAME") for n in names])
                if find(prompt):
                    why = "a number is still readable"      # a second look at the finished text. It must be empty
            except Exception as trouble:
                why = f"mask failed: {type(trouble).__name__}"      # a person answers, and the log knows it
            if why:
                prompt = ""                                 # it was never sent
        if not why:
            try:
                answer = self.ask(prompt)
                why = check_answer(answer, vault)
            except Exception as problem:
                why = f"model failed: {type(problem).__name__}"     # only the kind of error. Its text can hold the whole request
        self._write(task, customer, message, vault, why)
        self.last = {"prompt": prompt, "answer": answer, "why": why}
        return SORRY if why else f"{HELLO} {vault.restore(answer)}"

    def _before(self, task, customer, message):
        day = (customer["id"], datetime.now(timezone.utc).date())
        self.calls[day] = self.calls.get(day, 0) + 1
        if self.switch.exists(): return "switched off"
        if task not in FIELDS: return "unknown task"
        if len(message) > MAX_LETTERS: return "message too long"
        if self.calls[day] > CALLS_A_DAY: return "too many calls today"
        if LABEL.search(message): return "the message holds a label"
        return None

    def _write(self, task, customer, message, vault, why):
        """Facts, no text: who (as a reference), what kind, how many, what was decided."""
        line = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "customer": "ref:" + hmac.new(self.key, customer["id"].encode(), "sha256").hexdigest()[:12],
                "task": task if task in FIELDS else "unknown", "fields": list(FIELDS.get(task, ())), "letters": len(message),
                "covered": vault.count, "model": self.model_name, "decision": "person" if why else "answered", "why": why}
        with self.log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("message", help='a message in quotes, or one of the words: log, off, on')
    p.add_argument("--task", default="fee_question")
    p.add_argument("--model", choices=MODELS, default="polite")
    a = p.parse_args()
    if a.message == "log":
        print(LOG.read_text(encoding="utf-8").strip() if LOG.exists() else "no log yet")
        return
    if a.message in ("off", "on"):                          # in a real bank: off by anybody on duty, on only by two named people
        SWITCH.touch() if a.message == "off" else SWITCH.unlink(missing_ok=True)
        print(f"the worker is switched {a.message}")
        return
    gate = Gateway(MODELS[a.model], f"stand-in {a.model}, no AI")
    said = gate.handle(a.task, CUSTOMER, a.message)
    sent = FIELDS.get(a.task, ())
    print(f"1 the bank knows {len(CUSTOMER)} fields about this customer, this task gets {len(sent)}: {', '.join(sent) or 'none'}")
    print("2 this leaves the bank:\n" + "\n".join("    " + x for x in (gate.last["prompt"] or "(nothing)").splitlines()))
    print(f"3 the stand-in answers:\n    {gate.last['answer']}")
    print(f"4 check of the answer: {gate.last['why'] or 'ok'}")
    print(f"5 the customer reads:\n    {said}")
    print("6 the log gets:\n    " + LOG.read_text(encoding="utf-8").splitlines()[-1])


if __name__ == "__main__":
    main()
