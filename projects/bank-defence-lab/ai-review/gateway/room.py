"""Lesson 28: who gets the key? The check that a bank makes before it trusts a closed room in somebody else's data centre.

    py -X utf8 room.py              four rooms ask for the key
    py -X utf8 room.py print        the fingerprint of room_worker.py, as it is now

SIMULATED: there is no closed room in this laptop's Python. A secret in this file plays the chip and signs with HMAC. A real chip signs
with a private key that never leaves it, and the bank checks with the maker's public certificates. The bank's four questions are real ones.
Missing here: the real paper also carries the room's public key, and the bank locks its key with that. Without it, a false room could
pass on the paper of a true one.
"""
import hashlib
import hmac
import json
import secrets
import sys
from pathlib import Path

CHIP = b"stand-in for the key inside the chip"
WORKER = Path(__file__).with_name("room_worker.py")

# The fingerprints that the bank has read, tested and signed off. Whoever may change this line decides who reads the letters.
ALLOWED = {"5c58e5d85e3ef05b531a0a48b05f0347c50a999d8316e086859d3d23396106b1"}


def fingerprint(path=WORKER):
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def sign(paper, chip=CHIP):
    return hmac.new(chip, json.dumps(paper, sort_keys=True).encode(), "sha256").hexdigest()


def room_says(number, program=None, debug=False, chip=CHIP):
    """The room shows its paper: what runs in me, can somebody look inside, and the number that you just sent."""
    paper = {"program": program or fingerprint(), "debug": debug, "number": number}
    return paper, sign(paper, chip)


def check(paper, signature, number, allowed=None):
    """The bank's side. None if the key may go, else the reason for the no."""
    if not hmac.compare_digest(sign(paper), signature): return "not signed by a real chip"
    if paper["number"] != number: return "an old paper, not an answer to our number"
    if paper["debug"] is not False: return "the room has a window: debug is on"
    if paper["program"] not in (ALLOWED if allowed is None else allowed): return f"another program is running: {paper['program'][:12]}..."
    return None


def main():
    if sys.argv[1:] == ["print"]:
        print(fingerprint())
        return
    yesterday, number = secrets.token_hex(8), secrets.token_hex(8)
    rooms = (("the room with our worker", room_says(number)), ("a paper from yesterday", room_says(yesterday)),
             ("a room in debug mode", room_says(number, debug=True)), ("a computer without the chip", room_says(number, chip=b"a guess")))
    for name, (paper, signature) in rooms:
        why = check(paper, signature, number)
        print(f"{name:<29}{'NO KEY, ' + why if why else 'key sent, the room may open the letter'}")


if __name__ == "__main__":
    main()
