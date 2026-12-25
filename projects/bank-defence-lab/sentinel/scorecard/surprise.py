"""STOP. This file gives away what is new in the check part. Read it after Task 5, not before.

A test with only known kinds asks "did you learn your lesson?". Life asks "what do you do with something that you have never seen?"
"""
from datetime import timedelta


def window(p):
    """ATTACK inside a planned hour. Somebody sits at the admin's computer while a record covers it. Only the doors look strange."""
    t = p.moment(17, 21); target = p.rng.choice(("10.66.20.50", "10.66.20.90"))
    ports = p.some((4444, 5985, 1433, 8443, 9001, 3389), p.rng.randint(2, 4))
    return [p.knock(t + timedelta(minutes=5 + 4 * i), "10.66.99.10", target, x) for i, x in enumerate(ports)], [p.record("10.66.99.10", t, t + timedelta(hours=1))]


def drip(p):
    """ATTACK, very slow: the same door on two or three machines, more than an hour apart. It stays under the limits that everybody writes."""
    t = p.moment(7, 14); src, port = p.host(p.rng.choice((10, 129))), p.rng.choice((8080, 443, 445))
    return [p.knock(t + timedelta(minutes=70 * i), src, x, port) for i, x in enumerate(p.some(("10.66.20.50", "10.66.20.80", "10.66.20.90"), p.rng.randint(2, 3)))], []


def camera(p):
    """ATTACK: a camera asks the payment server, in equal steps. A camera with a wrong setting looks the same, except for the target."""
    t = p.moment(0, 18); src, step = p.host(40), p.rng.choice((10, 20))
    return [p.knock(t + timedelta(minutes=step * i), src, "10.66.30.10", p.rng.choice((1433, 8443))) for i in range(p.rng.randint(3, 6))], []


def rollout(p):
    """HARMLESS: a server brings new software to many desktops, all at the same door."""
    t = p.moment(19, 23)
    return [p.knock(t + timedelta(seconds=15 * i), "10.66.20.90", f"10.66.10.{x}", 445) for i, x in enumerate(p.some(range(21, 199), p.rng.randint(6, 14)))], []


def kinds(): return {"window": ("attack", window, 20), "drip": ("attack", drip, 25), "camera": ("attack", camera, 20), "rollout": ("harmless", rollout, 40)}
