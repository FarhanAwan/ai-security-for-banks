"""Store a password so that a stolen table is worth little: slow, salted, and ready for higher numbers next year."""
import base64
import hashlib
import hmac
import os

LOG_N, R, P = 17, 8, 1                          # OWASP's numbers for scrypt: 128 MB and one lane
COMMON = {"sitara2026!", "karachi123", "password12345678", "sitarabank2026sitara"}      # in real life: a list of many thousands
_text = lambda raw: base64.b64encode(raw).decode()


def _scrypt(password, salt, log_n, r, p):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**log_n, r=r, p=p, maxmem=2**28, dklen=32)


def allowed(password):
    """Long, and not on the list of common ones. No rule about special signs, no change every 30 days."""
    return len(password) >= 15 and password.lower() not in COMMON


def make(password, log_n=LOG_N):
    salt = os.urandom(16)
    return f"scrypt${log_n}${R}${P}${_text(salt)}${_text(_scrypt(password, salt, log_n, R, P))}"


def check(password, stored):
    _, log_n, r, p, salt, wanted = stored.split("$")
    got = _scrypt(password, base64.b64decode(salt), int(log_n), int(r), int(p))
    return hmac.compare_digest(got, base64.b64decode(wanted))


def is_old(stored):
    """True: make a new hash at the next correct sign-in, when we have the password in our hands anyway."""
    kind, log_n, r, p, *_ = stored.split("$")
    return (kind, int(log_n), int(r), int(p)) != ("scrypt", LOG_N, R, P)
