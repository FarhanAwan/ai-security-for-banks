#!/usr/bin/env python3
"""Hides one of ten faults in the practice bank. You find it, repair it and prove it. Run as root in BankLab, in the folder net/.

    python3 ../lesson-06/fault.py plant            open a fresh bank, hide a fault that you haven't solved yet, start the clock
    python3 ../lesson-06/fault.py plant 7          the same with fault number 7, for practice
    python3 ../lesson-06/fault.py note "..."       write a line with the time into your log: what you expect, what you found
    python3 ../lesson-06/fault.py check            is the symptom gone, are all doors right, and is everything else as before?
    python3 ../lesson-06/fault.py report           make a fault report from your notes. You complete it
    python3 ../lesson-06/fault.py explain          open the sealed answer, after a green check  (--give-up: without one)

The check does not know the fault. It asks what people do every day, runs the door test, and compares the whole bank with a picture that was
taken before the fault. So a repair that only hides the symptom stays red.
"""
import base64
import concurrent.futures as cf
import hashlib
import json
import os
import random
import secrets
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
NET = os.path.join(HERE, "..", "net")
MY = os.path.join(HERE, "my")                                  # your clock, your notes, the sealed answer. Not for git
REPORTS = os.path.join(HERE, "reports")
BEFORE = "/run/bank/before-the-fault.json"                     # lives as long as this bank. "bank.py up" makes a new bank and deletes it
sys.path.insert(0, HERE)
from faults import FAULTS                                      # noqa: E402

# who, what they do in words, name, protocol, port, a word that must stand in the answer
PEOPLE = ["staff1", "staff2", "br1-staff1", "br2-staff1"]
EVERY_DAY = [(p, *w) for p in PEOPLE for w in (("open the intranet page", "web.sitara.lab", "tcp", 80, "Hello from web"),
                                             ("open the shared files", "files.sitara.lab", "tcp", 445, "files port 445"),
                                             ("open a website", "www.example.com", "tcp", 80, "Hello from outsider"))]
EVERY_DAY += [("admin1", "check the intranet page", "web.sitara.lab", "tcp", 80, "Hello from web"),
              ("admin1", "work on the payment database", "pay.sitara.lab", "tcp", 1433, "pay port 1433"),
              ("web", "send a payment order", "pay.sitara.lab", "tcp", 8443, "pay port 8443"),
              ("guest1", "open a website", "www.example.com", "tcp", 80, "Hello from outsider"),
              ("cam1", "send a message to the log server", "logs.sitara.lab", "udp", 514, "got it")]
NEVER = [(p, "reach the payment machine", "10.66.30.10", "tcp", port, "") for p in ("staff1", "staff2") for port in (8443, 1433)]

ASK = r"""
import socket, sys
name, proto, port, word = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
try: ip = socket.gethostbyname(name)
except OSError: print("no address for the name"); sys.exit()
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM if proto == "udp" else socket.SOCK_STREAM); s.settimeout(3)
try:
    s.connect((ip, port))
    if port == 80: s.sendall(b"GET / HTTP/1.0\r\n\r\n")
    if proto == "udp": s.send(b"everyday check")
    got = b""
    while word.encode() not in got:
        part = s.recv(4096)
        if not part: break
        got += part
    print("ok" if word.encode() in got else "somebody else answered")
except ConnectionRefusedError: print("refused")
except (TimeoutError, socket.timeout): print("silent")
except OSError as e: print("error:", e.strerror)
"""


# ---------------------------------------------------------------- 1. what people do every day
def ask(who, _what, name, proto, port, word):
    r = subprocess.run(["ip", "netns", "exec", who, "python3", "-c", ASK, name, proto, str(port), word], capture_output=True, text=True,
                       env={**os.environ, "RES_OPTIONS": "timeout:1 attempts:2"})
    return r.stdout.strip() or "error: " + r.stderr.strip()[-80:]


def everyday():
    """What doesn't work although it should, and what works although it never should."""
    with cf.ThreadPoolExecutor(8) as pool:
        good, bad = list(pool.map(lambda j: ask(*j), EVERY_DAY)), list(pool.map(lambda j: ask(*j), NEVER))
    return ([f"{j[0]} can't {j[1]}: {got}" for j, got in zip(EVERY_DAY, good) if got != "ok"]
            + [f"{j[0]} can {j[1]}, port {j[4]}" for j, got in zip(NEVER, bad) if got != "silent"])


# ---------------------------------------------------------------- 3. a picture of the whole bank
PICTURE = {      # what is compared, and the command that shows it. Nothing here changes by itself while the bank runs
    "address": "ip -o -4 addr | awk '{print $2, $4}'",
    "card": """ip -o link | sed -E 's/^[0-9]+: ([^:@]+)[^<]*<([^>]*)> mtu ([0-9]+).*/\\1 \\2 mtu \\3/' | awk '{print $1, ($2 ~ /(^|,)UP(,|$)/ ? "up" : "down"), $3, $4}'""",
    "hardware address": "ip -o link | sed -nE 's/^[0-9]+: ([^:@]+).*link.ether ([0-9a-f:]+).*/\\1 \\2/p'",
    "queue": "tc qdisc show | sed -E 's/ [0-9a-f]+: / /; s/ refcnt [0-9]+//'",                    # a line that is slow or loses packets on purpose
    "route": "ip route | grep -v 'proto ospf' | grep -v nexthop | sed 's/ *linkdown//; s/ *$//'",      # OSPF's own lines come and go. Lines from a person don't
    "way rule": "ip rule",
    "fixed neighbour": "ip neigh show nud permanent",
    "setting": "sysctl -a 2>/dev/null | grep -E '^net.ipv4.(ip_forward|conf.*(proxy_arp|rp_filter|forwarding|accept_redirects|arp_ignore)) |^net.ipv6.conf.*disable_ipv6 '",
    "vlan": "bridge vlan show 2>/dev/null | awk 'NR>1 {if ($1 !~ /^[0-9]+$/) {p=$1; $1=\"\"} print p, $0}' | tr -s ' '; ip -d -o link show br0 2>/dev/null | grep -o 'vlan_filtering [01]'",
    "socket": "bridge -d link show 2>/dev/null | sed -E 's/^[0-9]+: ([^:@]+).*/\\1/' | awk '/^[^ \\t]/ {p=$1; next} {$1=$1; print p, $0}'",
    "firewall": "nft -s list ruleset",
    "program": "ss -H -lntup | awk '{print $1, $5, $7}' | sed -E 's/users:\\(\\(\"([^\"]+)\".*/\\1/'",
    "file": "cat /etc/hosts /etc/resolv.conf | grep -v '^#'",
}
ROUTING = "vtysh -N {n} -c 'show running-config' 2>/dev/null | grep -v -E '^(Building|Current|!|$)'"


def machines():
    out = subprocess.run(["ip", "netns", "list"], capture_output=True, text=True).stdout
    return sorted(line.split()[0] for line in out.splitlines() if line.strip())


def picture():
    """{machine: {kind: [lines]}}"""
    def one(n):
        jobs = {**PICTURE, **({"routing": ROUTING.format(n=n)} if n.endswith("-rtr") else {})}
        script = "\n".join(f"echo '@@{kind}'\n{cmd}" for kind, cmd in jobs.items())
        text = subprocess.run(["ip", "netns", "exec", n, "bash", "-c", script], capture_output=True, text=True).stdout
        kinds, now = {}, None
        for line in text.splitlines():
            if line.startswith("@@"): now = kinds.setdefault(line[2:], [])
            elif line.strip(): now.append(line.strip())
        for kind in kinds:
            if kind != "firewall": kinds[kind] = sorted(set(kinds[kind]))      # in a firewall the order counts, elsewhere it doesn't
        return n, kinds
    with cf.ThreadPoolExecutor(4) as pool:
        all_of_them = dict(pool.map(one, machines()))
    with open("/run/bank/dnsmasq.conf") as f: all_of_them["hq-rtr"]["name table"] = sorted(line.strip() for line in f if line.strip())
    all_of_them["hq-rtr"]["name program"] = name_program()
    return all_of_them


def name_program():
    """How the name service was started. An option on its command line can add a false name that stands in no file."""
    try:
        with open("/run/bank/dnsmasq.pid") as f: pid = f.read().strip()
        with open(f"/proc/{pid}/cmdline") as f: words = f.read().split("\0")[1:]
    except OSError: return []
    return sorted(w for w in words if w and w != "-k")        # -k: it stays in the foreground. bank.py starts it so, a person doesn't


def compare(before, now):
    """Each difference in one line. A line in another place of the firewall is a difference too."""
    out = []
    for n in sorted(set(before) | set(now)):
        for kind in sorted(set(before.get(n, {})) | set(now.get(n, {}))):
            old, new = before.get(n, {}).get(kind, []), now.get(n, {}).get(kind, [])
            gone, extra = [x for x in old if x not in new], [x for x in new if x not in old]
            out += [f"{n}, {kind}: missing: {x}" for x in gone] + [f"{n}, {kind}: new: {x}" for x in extra]
            if old != new and not gone and not extra: out.append(f"{n}, {kind}: the same lines, but another order or number")
    return out


# ---------------------------------------------------------------- the sealed answer, the clock, the notes
def seal(number, secret):
    """An envelope, not a lock: it stops you from reading the answer by accident. The secret makes the fingerprint impossible to guess."""
    text = base64.b64encode(json.dumps({"fault": number, "secret": secret}).encode()).decode()
    return text, hashlib.sha256(text.encode()).hexdigest()[:12]


def unseal(text, fingerprint):
    if hashlib.sha256(text.encode()).hexdigest()[:12] != fingerprint: sys.exit("the sealed answer was changed after the start")
    return json.loads(base64.b64decode(text))["fault"]


def path(name): return os.path.join(MY, name)


def load():
    if not os.path.exists(path("now.json")): sys.exit("no fault is hidden. Start with: python3 ../lesson-06/fault.py plant")
    with open(path("now.json"), encoding="utf-8") as f: return json.load(f)


def save(d):
    with open(path("now.json"), "w", encoding="utf-8") as f: json.dump(d, f, indent=1)


def solved():
    if not os.path.exists(path("solved.txt")): return []
    with open(path("solved.txt"), encoding="utf-8") as f: return [int(x) for x in f.read().split()]


def choose(done, pick=random.SystemRandom().choice):
    return pick([n for n in FAULTS if n not in done] or list(FAULTS))


def clock(seconds): return f"{int(seconds) // 60} min {int(seconds) % 60:02d} s"


def run(commands, quiet=True):
    """The commands of faults.py, one after the other, in the folder net/."""
    for c in commands:
        r = subprocess.run(["bash", "-c", c], cwd=NET, capture_output=quiet, text=True, stdin=subprocess.DEVNULL)
        if r.returncode: sys.exit(f"this command failed: {c}\n{r.stderr or ''}")


# ---------------------------------------------------------------- commands
def plant(args):
    if args and not (args[0].isdigit() and int(args[0]) in FAULTS): sys.exit("a number from 1 to 10, or nothing")
    number = int(args[0]) if args else choose(solved())
    os.makedirs(MY, exist_ok=True)
    for old in ("now.json", "answer.sealed"):                  # stopped in the middle, the old clock and answer must not stay
        if os.path.exists(path(old)): os.remove(path(old))
    print("a fresh bank ...", flush=True)
    run(["python3 bank.py up"])
    end = time.time() + 15
    while (wrong := everyday()) and time.time() < end: time.sleep(1)
    if wrong: sys.exit("the bank is not healthy, so nothing was planted:\n  " + "\n  ".join(wrong))
    with open(BEFORE, "w") as f: json.dump(picture(), f)
    run(FAULTS[number]["plant"])
    end = time.time() + 20                                     # a silent line needs some seconds until the routers notice
    while not everyday():
        if time.time() > end: sys.exit("the fault shows no symptom. That is a mistake in our lab, not yours")
        time.sleep(1)
    text, mark = seal(number, secrets.token_hex(8))
    with open(path("answer.sealed"), "w") as f: f.write(text)
    save({"start": time.time(), "mark": mark, "words": FAULTS[number]["words"], "notes": [], "checks": 0, "green": None})
    print(f"\nJunaid calls:\n  \"{FAULTS[number]['words']}\"\n\nThe answer is sealed in lesson-06/my/answer.sealed (fingerprint {mark}). Your clock runs.")


def note(args):
    d = load()
    if not args: sys.exit('what do you want to write down? For example: note "expect: the gateway answers"')
    d["notes"].append([time.time() - d["start"], " ".join(args)])
    save(d)
    print(f"{clock(d['notes'][-1][0])}  {d['notes'][-1][1]}")


def check(_):
    d = load()
    if "hq-rtr" not in machines(): sys.exit("the bank is closed. A closed bank has no symptom, and no proof. Plant again")
    if not os.path.exists(BEFORE):
        sys.exit("NOT A REPAIR: this is a new bank. \"bank.py up\" has removed the fault, the evidence and every connection of 180 branches.\nPlant again.")
    d["checks"] += 1
    save(d)
    wrong = everyday()
    print(f"1. everyday work   {'WRONG' if wrong else 'ok   '}  {len(EVERY_DAY)} things that must work, {len(NEVER)} that must not")
    if wrong:
        print(f"\nThe symptom is still there. {clock(time.time() - d['start'])} so far.")
        return 1
    r = subprocess.run(["python3", "bank.py", "test", "--all"], cwd=NET, capture_output=True, text=True)
    lines = r.stdout.strip().splitlines()
    print(f"2. the door test   {'WRONG' if r.returncode else 'ok   '}  {lines[-1] if lines else r.stderr.strip()}")
    for x in lines:
        if "WRONG" in x or "proves nothing" in x: print("     " + x)
    with open(BEFORE) as f: other = compare(json.load(f), picture())
    print(f"3. as before       {'WRONG' if other else 'ok   '}  " + (f"differences to the bank before the fault: {len(other)}" if other else "nothing else has changed"))
    for x in other[:12]: print("     " + x)
    if r.returncode or other:
        print("\nThe symptom is gone, the work is not done. Junaid would be happy now. You should not be.")
        return 1
    if d["green"] is None:
        d["green"] = time.time() - d["start"]
        save(d)
        with open(path("answer.sealed")) as f: n = unseal(f.read(), d["mark"])
        with open(path("solved.txt"), "a", encoding="utf-8") as f: f.write(f"{n}\n")
    print(f"\nREPAIRED after {clock(d['green'])}, checks used: {d['checks']}. Now: fault.py report, then fault.py explain")
    return 0


def report(_):
    d = load()
    os.makedirs(REPORTS, exist_ok=True)
    file = os.path.join(REPORTS, time.strftime("fault-%Y-%m-%d-%H%M.md", time.localtime(d["start"])))
    if os.path.exists(file): sys.exit(f"{os.path.basename(file)} exists already. It is yours, we don't overwrite it")
    start = time.strftime("%H:%M", time.localtime(d["start"]))
    log = "\n".join(f"- {clock(t)}: {text}" for t, text in d["notes"]) or "- (no notes. Next time write down what you expect, before you press Enter)"
    proof = f"fault.py check green after {clock(d['green'])}: everyday work, door test, nothing else changed." if d["green"] is not None else "(no green check yet)"
    with open(file, "w", encoding="utf-8") as f:
        f.write(f"# Fault report, {time.strftime('%d %B %Y', time.localtime(d['start']))}, {start}\n\n**Symptom.** {d['words']}\n\n**Who else has it, who doesn't.** \n\n"
                f"**Log.**\n\n{log}\n\n**Cause.** \n\n**Repair.** \n\n**Proof.** {proof}\n\n**What stops it from coming back, or shows it earlier.** \n")
    print(f"written: lesson-06/reports/{os.path.basename(file)}. Four lines are empty. They are the ones that only you can write.")


def explain(args):
    d = load()
    if d["green"] is None and "--give-up" not in args: sys.exit("still sealed: the check has not been green yet. If you want to stop here: fault.py explain --give-up")
    with open(path("answer.sealed")) as f: n = unseal(f.read(), d["mark"])
    x = FAULTS[n]
    print(f"Fault {n}: {x['title']}  (layer: {x['layer']})\n\n{x['cause']}\n\nOur repair, in the folder net/:")
    for c in x["repair"]: print("  " + c)
    print(f"\nThis would only hide the symptom: {x['hide_name']}.")


def main():
    what = {"plant": plant, "note": note, "check": check, "report": report, "explain": explain}.get(sys.argv[1] if len(sys.argv) > 1 else "")
    if not what: sys.exit(__doc__)
    if os.name != "posix" or os.geteuid() != 0: sys.exit("run this as root inside BankLab:  wsl -d BankLab")
    try: sys.exit(what(sys.argv[2:]) or 0)
    except KeyboardInterrupt: sys.exit("\nstopped." + (" Nothing is hidden. Plant again" if what is plant else ""))


if __name__ == "__main__":
    main()
