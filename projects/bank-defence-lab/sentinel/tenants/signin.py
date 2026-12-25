"""A stand-in for the bank's sign-in service: it hands out a signed token, and it checks one.

    py -X utf8 signin.py dania          a token for Dania (Noor Bank)
    py -X utf8 signin.py check <token>  what does the desk read from this token?

SIMULATED: a real desk uses the bank's own sign-in service (OpenID Connect) and never asks "who are you?" in a command.
REAL: the signature. Change one letter of the token and it is worthless. The company stands inside the signed part, so nobody can choose it.
"""
import hashlib
import hmac
import os
import re
import secrets
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = {                                      # person: (company, role). In a real desk this list is in the sign-in service.
    "asma": ("sitara", "analyst"),
    "saba": ("sitara", "approver"),
    "dania": ("noor", "analyst"),
    "kamran": ("noor", "approver"),
}
LIFE = 8 * 3600                                 # one shift


class NotSignedIn(Exception):
    pass


def key():
    """The secret of the sign-in service. Made once, kept out of git."""
    path = os.path.join(HERE, ".run", "signin.key")
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "x") as f:
            f.write(secrets.token_hex(32))
    with open(path) as f:
        return bytes.fromhex(f.read())


def sign(text, k):
    return hmac.new(k, text.encode(), hashlib.sha256).hexdigest()


def issue(person, k=None, now=None):
    if person not in PEOPLE:
        raise NotSignedIn("unknown person")
    company, role = PEOPLE[person]
    text = f"{person}.{company}.{role}.{int(now or time.time()) + LIFE}"
    return f"{text}.{sign(text, k or key())}"


def read(token, k=None, now=None):
    """Returns (person, company, role), or refuses. First the signature, then the content."""
    text, _, seal = str(token).rpartition(".")
    if not hmac.compare_digest(sign(text, k or key()).encode(), seal.encode("utf-8", "replace")):
        raise NotSignedIn("this token was not made by our sign-in service, or somebody changed it")
    if not re.fullmatch(r"[a-z]+\.[a-z]+\.[a-z]+\.\d+", text):
        raise NotSignedIn("wrong form")
    person, company, role, until = text.split(".")
    if (now or time.time()) >= int(until):
        raise NotSignedIn("the token is too old, sign in again")
    return person, company, role


if __name__ == "__main__":
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "check":
            person, company, role = read(sys.argv[2])
            print(f"person {person}, company {company}, role {role}")
        elif len(sys.argv) == 2:
            print(issue(sys.argv[1]))
        else:
            print(__doc__)
    except NotSignedIn as e:
        sys.exit(f"refused: {e}")
