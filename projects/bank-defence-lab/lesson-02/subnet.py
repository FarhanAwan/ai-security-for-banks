#!/usr/bin/env python3
"""Show an address the way a router reads it, as 32 bits, and work out its network by hand-made arithmetic.

    py -X utf8 subnet.py 10.66.40.31/24             one address: network, broadcast, room for devices
    py -X utf8 subnet.py 10.66.40.31/24 10.66.10.21   two addresses: direct, or through the router?

No library does the sums here. The tests compare every result with Python's own `ipaddress`.
"""
import sys


def to_number(ip):
    """'10.66.40.31' -> one number with 32 bits."""
    parts = ip.split(".")
    if len(parts) != 4 or not all(p.isascii() and p.isdigit() and len(p) <= 3 and int(p) <= 255 for p in parts):
        raise ValueError(f"{ip!r} is not an IPv4 address: four numbers from 0 to 255 are needed")
    n = 0
    for p in parts: n = n * 256 + int(p)
    return n


def to_text(n):
    """One number with 32 bits -> '10.66.40.31'."""
    return ".".join(str(n >> shift & 255) for shift in (24, 16, 8, 0))


def split(cidr):
    ip, _, slash = cidr.partition("/")
    if not (slash.isascii() and slash.isdigit() and int(slash) <= 32):
        raise ValueError(f"{cidr!r}: a slash and a number from 0 to 32 are needed, for example 10.66.40.31/24")
    return to_number(ip), int(slash)


def mask(prefix):
    """The first `prefix` bits are 1, the others 0."""
    return (2 ** prefix - 1) << (32 - prefix)


def network(cidr):
    """First address of the subnet: keep the fixed bits, set the free bits to 0."""
    n, prefix = split(cidr)
    return n & mask(prefix)


def broadcast(cidr):
    """Last address of the subnet: keep the fixed bits, set the free bits to 1."""
    n, prefix = split(cidr)
    return n | (2 ** (32 - prefix) - 1)


def same_subnet(cidr, other):
    """The question each computer asks before it sends: do the fixed bits of the other address match mine?"""
    return to_number(other) & mask(split(cidr)[1]) == network(cidr)


def bits(n, prefix):
    """The 32 bits in groups of 8, with a | between the fixed and the free part."""
    out = ""
    for i, b in enumerate(f"{n:032b}"):
        if i == prefix: out += "|"
        elif i and i % 8 == 0: out += "."
        out += b
    return out + ("|" if prefix == 32 else "")


def main(args):
    if not 1 <= len(args) <= 2: sys.exit(__doc__)
    n, prefix = split(args[0])
    size = 2 ** (32 - prefix)
    print(f"address     {to_text(n):<16} {bits(n, prefix)}")
    print(f"mask        {to_text(mask(prefix)):<16} {bits(mask(prefix), prefix)}")
    print(f"network     {to_text(network(args[0])):<16} {bits(network(args[0]), prefix)}")
    print(f"broadcast   {to_text(broadcast(args[0])):<16} {bits(broadcast(args[0]), prefix)}")
    print(f"{prefix} bits fixed, {32 - prefix} free: {size} addresses" + (f", {size - 2} for devices" if prefix <= 30 else ""))
    if len(args) == 2:
        other = to_number(args[1])
        print(f"\nother       {to_text(other):<16} {bits(other, prefix)}")
        if same_subnet(*args): print("the fixed bits are equal: same subnet. Ask with ARP and send it directly")
        else: print("the fixed bits differ: another subnet. Send it to the router")


if __name__ == "__main__":
    try: main(sys.argv[1:])
    except ValueError as e: sys.exit(f"stopped: {e}")
