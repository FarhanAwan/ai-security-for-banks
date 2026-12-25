#!/usr/bin/env python3
"""The small box in the socket: a second address server that nobody ordered. Only for the practice bank, only to test the switch.

    python3 bank.py in staff2 python3 ../lesson-04/false_server.py

It names itself as gateway and name server, and that is all: it passes nothing on and it stores nothing. It refuses to run anywhere
but in the practice computer staff2.
"""
import argparse
import struct
import subprocess
import sys
import time

from dhcp import CARD, GATEWAY, KIND, LEASE, MASK, NAMES, SERVER, build, open_socket, raw, read

ME, GIVES = "10.66.10.22", "10.66.10.200"

p = argparse.ArgumentParser()
p.add_argument("--seconds", type=float, default=60)
p.add_argument("--from-port", type=int, default=67, help="the port that it sends from")
a = p.parse_args()

name = subprocess.run(["ip", "netns", "identify"], capture_output=True, text=True).stdout.strip()
cards = subprocess.run(["ip", "-o", "-4", "addr", "show", "dev", CARD], capture_output=True, text=True).stdout
if name != "staff2" or f"{ME}/24" not in cards:
    sys.exit("this program runs only inside the practice computer staff2")

ear = open_socket(67)
mouth = ear if a.from_port == 67 else open_socket(a.from_port)
end = time.time() + a.seconds
print("the box is listening", flush=True)
while (left := end - time.time()) > 0:
    ear.settimeout(left)
    try: m = read(ear.recvfrom(2048)[0])
    except TimeoutError: break
    except ValueError: continue
    if m["kind"] not in ("DISCOVER", "REQUEST") or m["server"] not in ("?", ME): continue
    kind = b"\x02" if m["kind"] == "DISCOVER" else b"\x05"
    options = [(KIND, kind), (SERVER, raw(ME)), (LEASE, struct.pack(">I", 3600)), (MASK, raw("255.255.255.0")), (GATEWAY, raw(ME)), (NAMES, raw(ME))]
    mouth.sendto(build(2, m["number"], m["mac"], options, yours=GIVES), ("255.255.255.255", 68))
    print(f"heard {m['kind']}, answered from port {a.from_port}: \"I am the gateway\"", flush=True)
