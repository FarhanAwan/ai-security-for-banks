#!/usr/bin/env python3
"""Does the switch stop a false address server? Run as root in BankLab, with the bank open:

    python3 ../lesson-04/check_guard.py

The test plugs the box into the socket of staff2, asks from staff1, and looks who answered. It also proves that the box really tried:
a box that never spoke would make every switch look good.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = "10.66.10.1"


def inside(name, *cmd):
    return ["ip", "netns", "exec", name, "python3", f"{HERE}/{cmd[0]}", *cmd[1:]]


def one_round(port):
    box = subprocess.Popen(inside("staff2", "false_server.py", "--seconds", "20", "--from-port", str(port)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    first = box.stdout.readline()                                        # wait until it listens
    asked = subprocess.run(inside("staff1", "dhcp.py", "who", "--trusted", REAL), capture_output=True, text=True)
    box.terminate()
    said = first + box.communicate()[0]
    servers = [l.split()[2] for l in asked.stdout.splitlines() if l.startswith("offer from")]
    if "answered" not in said: return False, "THE BOX NEVER SPOKE, the test proves nothing: " + said.strip()[-80:]
    if REAL not in servers: return False, f"WRONG: the real server's offer did not arrive (got: {', '.join(servers) or 'nothing'})"
    if servers != [REAL]: return False, f"WRONG: staff1 also got an offer from {', '.join(s for s in servers if s != REAL)}"
    return True, f"ok, the box spoke, and staff1 heard only {REAL}"


if __name__ == "__main__":
    if os.geteuid(): sys.exit("run this as root inside BankLab")
    good = True
    for title, port in (("the box answers like a server, from port 67", 67), ("the box answers from another port, 6767", 6767)):
        ok, text = one_round(port)
        good &= ok
        print(f"{title:<44} {text}")
    sys.exit(0 if good else 1)
