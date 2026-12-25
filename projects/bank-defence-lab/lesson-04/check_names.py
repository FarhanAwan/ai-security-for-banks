#!/usr/bin/env python3
"""Can every zone look up a name? Run as root in BankLab, with the bank open:  python3 ../lesson-04/check_names.py

Each computer asks the name server that it was told to use. The door test knocks on addresses, so it can't notice when only the names are missing.
"""
import subprocess
import sys

ASK = {"staff1": "staff", "web": "servers", "pay": "payments", "cam1": "cameras", "guest1": "guest", "admin1": "admin", "br1-staff1": "branch 1", "br2-staff1": "branch 2"}

bad = 0
for name, zone in ASK.items():
    r = subprocess.run(["ip", "netns", "exec", name, "dig", "+short", "+time=2", "+tries=1", "web.sitara.lab"], capture_output=True, text=True)
    got = r.stdout.strip().split("\n")[0]
    ok = got == "10.66.20.80"
    bad += not ok
    print(f"{zone:<10} {'ok' if ok else 'WRONG: ' + (got or 'no answer')}")
print(f"{len(ASK) - bad} of {len(ASK)} zones can look up names")
sys.exit(1 if bad else 0)
