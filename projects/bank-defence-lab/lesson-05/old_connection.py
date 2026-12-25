#!/usr/bin/env python3
"""A door is closed while somebody stands in it. What happens? Run as root in BankLab, with the bank open:

    python3 ../lesson-05/old_connection.py

staff1 opens a connection to the web server. Then the line "staff, servers, tcp, 80" leaves the table and the firewall is loaded again.
Then the open connection asks for a page, and after that staff1 tries a new connection.
"""
import csv
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NET = os.path.join(HERE, "..", "net")
INSIDE = r"""
import socket, sys
old = socket.create_connection(("10.66.20.80", 80), timeout=2)
print("open", flush=True)
sys.stdin.readline()
old.sendall(b"GET / HTTP/1.0\r\n\r\n")
print("the old connection: ", old.recv(200).split(b"\r\n")[0].decode(), flush=True)
try: socket.create_connection(("10.66.20.80", 80), timeout=2); print("a new connection:    open")
except TimeoutError: print("a new connection:    silence, the door is closed")
"""


def reload(*more):
    subprocess.run([sys.executable, os.path.join(NET, "bank.py"), "reload", *more], check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    if os.geteuid(): sys.exit("run this as root inside BankLab")
    with open(os.path.join(NET, "zones.csv"), encoding="utf-8") as f: rows = list(csv.reader(f))
    left = [r for r in rows if r[:4] != ["staff", "servers", "tcp", "80"]]
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="") as f: csv.writer(f).writerows(left)
    try:
        p = subprocess.Popen(["ip", "netns", "exec", "staff1", "python3", "-c", INSIDE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        if p.stdout.readline().strip() != "open": sys.exit("staff1 could not open the first connection. Is the bank open?")
        print("staff1 has an open connection to web, port 80")
        reload("--zones", f.name)
        print("the door is taken out of the table, the firewall is loaded again")
        print(p.communicate("go\n")[0].strip())
    finally:
        reload()
        os.unlink(f.name)
    print("(the table is back to normal)")
