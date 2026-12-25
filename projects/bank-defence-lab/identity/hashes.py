"""What a thief sees in a stolen password table, and what one guess costs. Invented people and passwords only.

    py -X utf8 hashes.py table      the same eight people, stored in three ways
    py -X utf8 hashes.py price      measure four kinds of hash on this laptop
"""
import collections
import hashlib
import os
import sys
import time

PEOPLE = {"amna": "Sitara2026!", "bilal": "cricket-under-lights", "daud": "Sitara2026!", "erum": "mango season in june",
          "fahad": "Karachi123", "gul": "Sitara2026!", "hamid": "Karachi123", "iqra": "seven blue trucks waiting"}


def sha(password, salt=b""):
    return hashlib.sha256(salt + password.encode()).digest()


def groups(hashes):
    """GROUP BY hash HAVING COUNT(*) > 1"""
    return [n for n in collections.Counter(hashes.values()).values() if n > 1]


def table():
    plain = {who: sha(pw) for who, pw in PEOPLE.items()}
    salts = {who: os.urandom(16) for who in PEOPLE}
    salted = {who: sha(pw, salts[who]) for who, pw in PEOPLE.items()}
    print(f"  {'account':<8} {'SHA-256, no salt':<18} {'salt (stored beside it)':<25} SHA-256 with salt")
    for who in PEOPLE:
        print(f"  {who:<8} {plain[who].hex()[:12]}...    {salts[who].hex()[:12]}...           {salted[who].hex()[:12]}...")
    print(f"  equal hashes, no salt:   groups of {groups(plain)}    <- the thief sees who shares a password, without one guess")
    print(f"  equal hashes, with salt: groups of {groups(salted)}")


KINDS = [
    ("SHA-256, one round", lambda: hashlib.sha256(b"0123456789abcdef" + b"guess").digest()),
    ("SHA-512, one round (SQL Server 2012 to 2022)", lambda: hashlib.sha512("guess".encode("utf-16-le") + b"salt").digest()),
    ("PBKDF2-SHA-256, 600,000 rounds", lambda: hashlib.pbkdf2_hmac("sha256", b"guess", b"0123456789abcdef", 600_000)),
    ("scrypt, N=2^17, r=8, p=1 (128 MB)", lambda: hashlib.scrypt(b"guess", salt=b"0123456789abcdef", n=2**17, r=8, p=1, maxmem=2**28)),
]


def cost(work, seconds=0.5):
    """Processor time for one call. Other programs on the laptop disturb it less than the clock on the wall."""
    rounds, begin = 0, time.process_time()
    while time.process_time() - begin < seconds:
        for _ in range(1 if rounds < 3 else rounds):
            work()
            rounds += 1
    return (time.process_time() - begin) / rounds


def in_words(seconds):
    for size, word in ((31_557_600, "years"), (86_400, "days"), (3_600, "hours"), (60, "minutes"), (1, "seconds")):
        if seconds >= size:
            return f"{seconds / size:,.1f} {word}"
    return f"{seconds * 1000:,.1f} ms"


def price():
    print("  one core of this laptop, Python; a thief with graphics cards is much faster, above all in the first two lines")
    print(f"  {'kind':<46} {'one guess':>12} {'1 million guesses':>18} {'times SHA-256':>14}")
    first = None
    for name, work in KINDS:
        one = cost(work)
        first = first or one
        shown = f"{one * 1e6:,.2f} us" if one < 0.001 else f"{one * 1000:,.0f} ms"
        print(f"  {name:<46} {shown:>12} {in_words(one * 1e6):>18} {one / first:>14,.0f}")


if __name__ == "__main__":
    {"table": table, "price": price}[sys.argv[1] if len(sys.argv) > 1 else "table"]()
