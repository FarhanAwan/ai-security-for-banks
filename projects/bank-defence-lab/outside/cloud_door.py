"""Lesson 11, part 4: a very small cloud that knows keys, rights and tokens. SIMULATED: one file on your laptop, no network.

    py -X utf8 cloud_door.py reset                              one key that may do everything, and one week of log
    py -X utf8 cloud_door.py try KEY read customers/list.csv    may this key do that?
    py -X utf8 cloud_door.py log                                who used which key, from where
    py -X utf8 cloud_door.py rotate night-export                a new key with one job, the old one stops
    py -X utf8 cloud_door.py token KEY                          a pass for 15 minutes, made from the key
    ... try TOKEN ... --later 20                                the same question 20 minutes later

What is real: only the hash of a key is stored, the rights are checked at every call, and a token is signed (HMAC-SHA256).
"""
import argparse
import base64
import hashlib
import hmac
import json
import secrets
import tempfile
from datetime import datetime, timedelta
from fnmatch import fnmatchcase
from pathlib import Path

from planted_repo import LETTERS, NIGHT_KEY, make_key

FILE = Path(tempfile.gettempdir()) / "sitara-cloud.json"
WIDE = ["* *"]                                  # every action on every thing
NARROW = ["write statements/*"]                 # one job
BANK = "203.0.113.25"
STAMP = "%Y-%m-%d %H:%M"


def digest(key):
    return hashlib.sha256(key.encode()).hexdigest()    # fast is fine here: 28 random letters can't be guessed. For passwords: lesson 10


def reset():
    state = {"sign": secrets.token_hex(32), "keys": [{"name": "night-export", "hash": digest(NIGHT_KEY), "rights": WIDE, "active": True}], "log": []}
    for day in range(6, 13):
        state["log"].append([f"2026-10-{day:02d} 23:30", "night-export", "write", f"statements/2026-10-{day:02d}.csv", BANK, "yes"])
    state["log"].insert(4, ["2026-10-10 03:12", "night-export", "list", "/", "198.51.100.77", "yes"])
    state["log"].insert(5, ["2026-10-10 03:14", "night-export", "read", "customers/list.csv", "198.51.100.77", "yes"])
    save(state)


def load():
    if not FILE.exists():
        raise SystemExit("  First: py -X utf8 cloud_door.py reset")
    return json.loads(FILE.read_text(encoding="utf-8"))


def save(state):
    FILE.write_text(json.dumps(state, indent=1), encoding="utf-8")


def seal(state, body):
    return base64.urlsafe_b64encode(hmac.new(bytes.fromhex(state["sign"]), body.encode(), hashlib.sha256).digest()).decode().rstrip("=")


def make_token(state, key, now, minutes=15):
    owner = next((k for k in state["keys"] if k["active"] and hmac.compare_digest(k["hash"], digest(key))), None)
    if not owner:
        raise SystemExit("  no: this key is unknown or switched off")
    inside = json.dumps({"name": owner["name"], "rights": owner["rights"], "until": int(now + minutes * 60)}, separators=(",", ":"))
    body = base64.urlsafe_b64encode(inside.encode()).decode().rstrip("=")
    return f"kct_{body}.{seal(state, body)}"


def who(state, card, now):
    """Return (name, rights, problem) for a key or a token."""
    if card.startswith("kct_"):
        body, _, mark = card[4:].partition(".")
        if not hmac.compare_digest(mark.encode(), seal(state, body).encode()):      # first the seal, then the content
            return "?", [], "the seal doesn't fit: somebody changed this token"
        inside = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        if now >= inside["until"]:
            return inside["name"], [], "this token is too old"
        return inside["name"], inside["rights"], None
    for k in state["keys"]:
        if hmac.compare_digest(k["hash"], digest(card)):
            return k["name"], k["rights"], None if k["active"] else "this key was switched off"
    return "?", [], "nobody knows this key"


def may(state, card, action, thing, now, source="your laptop"):
    name, rights, problem = who(state, card, now)
    if not problem and (".." in thing or not any(fnmatchcase(f"{action} {thing}", r) for r in rights)):
        problem = f"'{name}' has no right to {action} {thing}"
    state["log"].append([datetime.fromtimestamp(now).strftime(STAMP), name, action, thing, source, "no" if problem else "yes"])
    return problem


def rotate(state, name):
    old = [k for k in state["keys"] if k["name"] == name and k["active"]]
    if not old:
        raise SystemExit(f"  there is no active key with the name {name}")
    new = make_key("".join(secrets.choice(LETTERS) for _ in range(28)))
    for k in old:
        k["active"] = False
    state["keys"].append({"name": name, "hash": digest(new), "rights": NARROW, "active": True})
    return new


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("do", choices=["reset", "try", "log", "rotate", "token"])
    p.add_argument("rest", nargs="*")
    p.add_argument("--later", type=int, default=0, help="pretend that so many minutes have passed")
    a = p.parse_args()
    need = {"try": 3, "rotate": 1, "token": 1}.get(a.do, 0)
    if len(a.rest) != need:
        raise SystemExit(__doc__)
    now = (datetime.now() + timedelta(minutes=a.later)).timestamp()
    if a.do == "reset":
        reset()
        print("  The cloud has one key: night-export. Rights: every action on everything.")
    else:
        cloud = load()
        if a.do == "try":
            problem = may(cloud, *a.rest, now)
            print(f"  NO: {problem}" if problem else f"  yes: {a.rest[1]} {a.rest[2]}")
        elif a.do == "rotate":
            print(f"  new key, shown only once:  {rotate(cloud, a.rest[0])}\n  its rights: {', '.join(NARROW)}\n  the old key is switched off")
        elif a.do == "token":
            print(f"  {make_token(cloud, a.rest[0], now)}\n  good until {datetime.fromtimestamp(now + 900).strftime('%H:%M')}")
        else:
            print(f"  {'time':<18}{'key':<14}{'action':<8}{'what':<27}{'from':<16}ok")
            for t, name, action, thing, source, ok in cloud["log"]:
                print(f"  {t:<18}{name:<14}{action:<8}{thing:<27}{source:<16}{ok}")
        save(cloud)
