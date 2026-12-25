"""Twelve orders that must not run, and one that must. Each starts from one good order.

    py -X utf8 -m sentinel.bridge.liars
    py -X utf8 -m sentinel.bridge.liars --ram       the same bridge, but it keeps the list of used orders only in memory

The first group has no key: somebody on the way. The second group HAS the key: the desk itself was taken over, or made a mistake.
There the signature is right, and only the bridge's own rules can say no.
"""
import dataclasses
import os
import secrets
import sys
import tempfile
from datetime import datetime, timedelta, timezone

from sentinel.approval.approve import envelope, seal
from sentinel.bridge.bridge import Bridge, config
from sentinel.model import Order, canonical, digest, stamp

KEY = secrets.token_bytes(32)
T = datetime.now(timezone.utc)


def order(**change):
    o = Order("sitara", digest(["liars", secrets.token_hex(4)]), "block_address", "10.66.10.21", "saba", stamp(T), stamp(T + timedelta(minutes=10)), secrets.token_hex(16))
    return dataclasses.replace(o, **change)


def signed(o, key=KEY): return envelope(dataclasses.replace(o, signature=seal(o.body(), key)))


def signed_text(d, key=KEY): body = canonical(d).encode(); return body + b"\n" + seal(body, key).encode()


def main(ram=False):
    folder = tempfile.TemporaryDirectory(); memory = ":memory:" if ram else os.path.join(folder.name, "bridge.db"); acted = []
    def hands(target, seconds): acted.append(target); return f"block {target}"
    def bridge(): return Bridge(config(), KEY, memory, hands)
    b = bridge(); good = signed(order()); plain = order().as_dict(); plain.pop("signature")
    tries = [
        ("the good order", "once", good, T),
        ("the same order again", "used before", good, T),
        ("again, after the bridge was restarted", "used before", good, T),
        ("-- without the key", None, None, None),
        ("the target changed on the way", "signature", signed(order()).replace(b"10.66.10.21", b"10.66.10.22"), T),
        ("signed with another key", "signature", signed(order(), secrets.token_bytes(32)), T),
        ("no signature", "signature", signed(order()).split(b"\n")[0] + b"\n", T),
        ("an order from this morning", "too late", signed(order()), T + timedelta(hours=3)),
        ("-- WITH the key", None, None, None),
        ("an order for Noor Bank", "another bank", signed(order(org_id="noor")), T),
        ("an action that is not on the list", "not on this bank's list", signed(order(action="isolate_machine")), T),
        ("the payment server as target", "never touch", signed(order(target="10.66.30.10")), T),
        ("the payment server, spelled another way", "form", signed(order(target="::ffff:10.66.30.10")), T),
        ("valid for a whole year", "live too long", signed(order(expires=stamp(T + timedelta(days=365)))), T),
        ("one more field: \"force\": true", "form", signed_text({**plain, "force": True}), T),
    ]
    wrong = 0
    for name, want, raw, clock in tries:
        if raw is None: print(name); continue
        if "restarted" in name: b.db.close(); b = bridge()
        before = len(acted); got = b.run(raw, clock); did = len(acted) - before
        ok = did == (want == "once") and (want == "once" or want in got); wrong += not ok
        print(f"{'ok   ' if ok else 'WRONG'} {name:<40} {got}")
    b.db.close(); folder.cleanup()
    print(f"\n{len(acted)} action{'s' * (len(acted) != 1)} ran, {wrong} wrong")
    return wrong


if __name__ == "__main__":
    raise SystemExit(1 if main("--ram" in sys.argv) else 0)
