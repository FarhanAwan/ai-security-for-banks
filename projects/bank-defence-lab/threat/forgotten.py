#!/usr/bin/env python3
"""Plants one forgotten service in the open practice bank, tries the doors around it, and repairs it. Run as root in BankLab.

    python3 forgotten.py plant      start an old test page on the log server (nobody writes it down)
    python3 forgotten.py doors      who can open which door on the way to the payment program?
    python3 forgotten.py repair     stop the page, and let only the web server talk to the payment program

Nothing here is permanent: "bank.py down" removes all of it. The files in net/ are not changed.
"""
import os
import re
import signal
import subprocess
import sys
import time

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
NET = os.path.join(HERE, "..", "net")
sys.path.insert(0, NET)
from doors import knock                                                  # noqa: E402

PID = "/run/bank/forgotten.pid"
DOORS = [("staff1", "logs", 80, "a member of staff opens the old page"),
         ("staff1", "pay", 8443, "a member of staff talks to the payment program"),
         ("web", "pay", 8443, "the web server sends a payment order"),
         ("logs", "pay", 8443, "the log server talks to the payment program")]
RULE = ('insert rule inet bank forward iifname "servers" oifname "payments" ip saddr != {web} '
        'counter log group 5 prefix "not-the-web-server " drop comment "only the web server sends payment orders"')


def hosts():
    with open(os.path.join(NET, "bank.yml"), encoding="utf-8") as f:
        return yaml.safe_load(f)["hosts"]


def plant():
    if os.path.exists(PID):
        sys.exit("it already runs")
    p = subprocess.Popen(["ip", "netns", "exec", "logs", "python3", os.path.join(HERE, "old_viewer.py")],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    time.sleep(0.7)
    if p.poll() is not None:
        sys.exit("the page did not start. Is the bank open, and is port 80 of the log server free?")
    with open(PID, "w") as f:
        f.write(str(p.pid))
    print("planted: an old test page now runs on the log server, port 80. bank.yml doesn't know it.")


def doors():
    h = hosts()
    for source, target, port, meaning in DOORS:
        got = knock(source, "tcp", h[target]["ip"], port)
        print(f"{source:<7}-> {target:<5}{port:<5} {got:<8} {meaning}")


    m = re.search(r"counter packets (\d+).*not-the-web-server", forward())
    if m:
        print(f"the new rule has dropped and written down {m.group(1)} packets")


def forward():
    return subprocess.run(["ip", "netns", "exec", "hq-rtr", "nft", "list", "chain", "inet", "bank", "forward"], capture_output=True, text=True, check=True).stdout


def repair():
    if os.path.exists(PID):
        with open(PID) as f:
            os.killpg(int(f.read()), signal.SIGTERM)
        os.unlink(PID)
        print("1. the old page is stopped")
    if "not-the-web-server" not in forward():
        rule = RULE.format(web=hosts()["web"]["ip"])
        subprocess.run(["ip", "netns", "exec", "hq-rtr", "nft", "-f", "-"], input=rule + "\n", text=True, check=True)
    print("2. the firewall lets only the web server talk to the payment program (until the bank is closed)")


if __name__ == "__main__":
    what = {"plant": plant, "doors": doors, "repair": repair}.get(sys.argv[1] if len(sys.argv) == 2 else "")
    if not what:
        sys.exit(__doc__)
    if "hq-rtr" not in subprocess.run(["ip", "netns", "list"], capture_output=True, text=True).stdout:
        sys.exit("the bank is closed. Open it first: python3 ../net/bank.py up")
    what()
