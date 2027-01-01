#!/usr/bin/env python3
"""One cable too many: three switches in a ring, and who decides which cable rests. Run as root in BankLab. It doesn't need the bank.

    python3 loop.py up              three switches, a teller, a server. The third cable of the ring is not plugged in yet
    python3 loop.py storm           close the ring for 2 seconds without protection, send ONE broadcast, count the copies
    python3 loop.py tree            spanning tree on, close the ring, wait until the teller reaches the server
    python3 loop.py show            who is the root, and which cable rests
    python3 loop.py pull            pull the cable that the teller uses, and measure the silence      (--silent: it dies in the middle)
    python3 loop.py mend            plug it in again, and measure once more
    python3 loop.py laptop          somebody plugs a laptop into the store room, and it says "I am the root"     (--out: it goes away)
    python3 loop.py down            take everything away

    py -X utf8 loop.py plan         only the rules, on paper: works on Windows too     (--priority main=4096 --laptop)

Safe by design: the ring lives in its own namespaces and touches no real network card. Each cable of the ring is slow on purpose (5 ms, 1 Mbit/s),
so a storm stays small. An error in the middle, Ctrl+C and a closed window take the whole lab away.
"""
import argparse
import json
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
import time

# priority, MAC address. Nobody has chosen a priority, so all have the one from the factory. The old switch in the store room has the lowest address.
SWITCHES = {"main": (32768, "02:00:00:00:00:b1"), "hall": (32768, "02:00:00:00:00:c1"), "store": (32768, "02:00:00:00:00:11")}
LAPTOP = (0, "02:00:00:00:00:99")
RING = [("main", "hall"), ("main", "store"), ("hall", "store")]          # the last one is the second cable "for safety"
SOCKET = ("store", "laptop")
IP = {"teller": "10.66.70.21", "server": "10.66.70.80"}
DELAY, RATE = 0.005, 1_000_000               # the brake on each cable of the ring: seconds on the way, bits per second
SMALL = 60                                   # bytes of a small frame
STORM, MOST = 2.0, 20                        # a storm lasts 2 seconds, with at most 20 broadcasts
PATIENCE = 25                                # seconds to watch before we say "the teller noticed nothing"
OURS = 0x88B5                                # a frame type that the standard keeps free for experiments


# ---------------------------------------------------------------- the rules, without any network
def elect(switches):
    """The lowest priority wins. If it is equal, the lowest MAC address."""
    return min(switches, key=lambda name: switches[name])


def plan(switches, cables, cost=2):
    """Who is the root, and what does each end of each cable do? Gives back (root, {(cable, switch): "root", "designated" or "blocked"})."""
    root = elect(switches)
    far = {name: 0 if name == root else float("inf") for name in switches}          # the price of the way to the root
    for _ in switches:
        for a, b in cables:
            far[a], far[b] = min(far[a], far[b] + cost), min(far[b], far[a] + cost)
    best = {}                                                                       # each switch: its one best cable towards the root
    for name in switches:
        ways = [(far[other] + cost, switches[other], n) for n, c in enumerate(cables) if name in c for other in c if other != name]
        if name != root and ways: best[name] = min(ways)[2]
    roles = {}
    for n, cable in enumerate(cables):
        boss = min(cable, key=lambda name: (far[name], switches[name]))             # one end serves the cable: the one nearer to the root
        for name in cable:
            roles[n, name] = "designated" if name == boss else "root" if best[name] == n else "blocked"
    return root, roles


def resting(cables, roles):
    """The cables that carry no data, as (cable, the end that is blocked)."""
    return [(cables[n], name) for (n, name), role in roles.items() if role == "blocked"]


def line(a, b, one, two, rest):
    """One cable, and what each end of it does."""
    return f"  {a + ' - ' + b:<16}{a}: {one:<12}{b}: {two:<12}{'<- rests' if rest in (one, two) else ''}".rstrip()


def rounds(seconds, cables=3, delay=DELAY, rate=RATE):
    """How often does one small frame get round the ring in this time? Each cable costs the way and the sending, bit by bit."""
    return int(seconds / (cables * (delay + SMALL * 8 / rate)) + 1e-9)


def answers(lines):
    """The times in the lines of `ping -D` that are answers."""
    return [float(m[1]) for m in (re.match(r"\[(\d+\.\d+)\] \d+ bytes from ", line) for line in lines) if m]


def silence(times, start, end):
    """The longest time without an answer between start and end, in seconds."""
    points = [start] + [t for t in times if start < t < end] + [end]
    return round(max(b - a for a, b in zip(points, points[1:])), 1)


# ---------------------------------------------------------------- the lab
def sh(*cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode: raise RuntimeError(f"this command failed: {' '.join(cmd)}\n{r.stderr.strip()}")
    return r.stdout


def ns(name, command, check=True):
    return sh("ip", "netns", "exec", "loop-" + name, *command.split(), check=check)


def names():
    return [*SWITCHES, "laptop", *IP]


def is_open():
    return "loop-main" in sh("ip", "netns", "list")


def cable(a, card_a, b, card_b):
    """Both ends are born inside the lab, so nothing ever appears beside the machine's real card."""
    ns(a, f"ip link add {card_a} type veth peer name {card_b} netns loop-{b}")


def up():
    down()
    for name in names():
        sh("ip", "netns", "add", "loop-" + name)
        ns(name, "sysctl -qw net.ipv6.conf.all.disable_ipv6=1 net.ipv6.conf.default.disable_ipv6=1")      # no chatter of its own
    for name, (priority, mac) in {**SWITCHES, "laptop": LAPTOP}.items():
        ns(name, f"ip link add br0 address {mac} type bridge priority {priority}")
    ns("laptop", "ip link set br0 type bridge stp_state 1")
    for a, b in RING:
        cable(a, "to-" + b, b, "to-" + a)
        for here, there in ((a, b), (b, a)):
            ns(here, f"tc qdisc add dev to-{there} root netem delay {DELAY * 1000:g}ms rate {RATE}bit limit 100")
            ns(here, f"ip link set to-{there} master br0")
    for name, switch in (("teller", "hall"), ("server", "main"), ("laptop", "store")):
        cable(name, "eth0", switch, "port1")
        ns(switch, "ip link set port1 master br0 up")
    for name, ip in IP.items():
        ns(name, f"ip addr add {ip}/24 dev eth0")
        ns(name, "ip link set eth0 up")
    ns("laptop", "ip link set eth0 master br0")                              # its cable is not plugged in yet
    for name in [*SWITCHES, "laptop"]: ns(name, "ip link set br0 up")
    for a, b in RING[:2]: plug(a, b)


def down():
    there = sh("ip", "netns", "list").split()
    for name in names():
        if "loop-" + name not in there: continue
        for pid in sh("ip", "netns", "pids", "loop-" + name, check=False).split():
            try: os.kill(int(pid), signal.SIGKILL)
            except ProcessLookupError: pass
        sh("ip", "netns", "del", "loop-" + name, check=False)


def plug(a, b, state="up"):
    for here, there in ((a, b), (b, a)): ns(here, f"ip link set to-{there} {state}")


def look(name):
    """What Linux itself says about one switch: {"priority", "root": MAC of the root, "ports": {port: state}}"""
    out = {"ports": {}}
    for link in json.loads(ns(name, "ip -j -d link show")):
        info = link.get("linkinfo", {})
        if info.get("info_kind") == "bridge":
            out["priority"], out["stp"] = info["info_data"]["priority"], info["info_data"]["stp_state"]
            # "ip" (iproute2 6.1) prints the switch's own number as root_id. The kernel's own file has the right one: 8000.020000000011
            out["root"] = ns(name, "cat /sys/class/net/br0/bridge/root_id").strip().split(".")[1]
        elif info.get("info_slave_kind") == "bridge":
            out["ports"][link["ifname"]] = info["info_slave_data"]["state"] if link["operstate"] == "UP" else "no cable"
    return out


def settled(limit=70):
    """Wait until no port is on its way (listening, learning) and every switch names the same root. Gives back what each switch says."""
    end = time.time() + limit
    calm = 0
    while True:
        seen = {name: look(name) for name in SWITCHES}
        moving = [p for s in seen.values() for p, state in s["ports"].items() if state in ("listening", "learning") and p != "port1"]
        calm = calm + 1 if not moving and len({s["root"] for s in seen.values()}) == 1 else 0
        if calm == 3 or time.time() > end: return seen
        time.sleep(1)


def show(seen=None):
    seen = seen or settled()
    who = {mac.replace(":", ""): name for name, (_, mac) in {**SWITCHES, "laptop": LAPTOP}.items()}
    print(f"root: {who.get(seen['main']['root'], 'somebody else')}" if seen["main"]["stp"] else "spanning tree is off: nobody is the root")
    for name, (_, mac) in SWITCHES.items(): print(f"  {name:<8}{seen[name]['priority']:>6}  {mac}")
    for a, b in RING:
        one, two = seen[a]["ports"]["to-" + b], seen[b]["ports"]["to-" + a]
        print(line(a, b, one, two, "blocking"))
    print(f"  socket in the store room: {seen['store']['ports']['port1']}")
    first = way()
    print("  teller to server: " + {"store": "hall -> store -> main", "main": "hall -> main", None: "no way"}[first])


def mac_of(name):
    return json.loads(ns(name, "ip -j link show eth0"))[0]["address"]


def fdb(name):
    """The line in which the switch of the tellers has written down where this computer is."""
    mac = mac_of(name)
    return "\n".join(line for line in ns("hall", "bridge fdb show br br0").split("\n") if line.startswith(mac))


def way(wait=20):
    """Where does the switch of the tellers send a frame for the server: to "main" or to "store"? None: the server doesn't answer."""
    if " 0 received" in ns("teller", f"ping -c 1 -w {wait} {IP['server']}", check=False): return None      # until the first answer, or until this many seconds are over
    return re.search(r"dev to-(\w+)", fdb("server"))[1]


def plug_in_socket(name, kind):
    """A raw socket that lives inside one of our namespaces."""
    home = os.open("/proc/self/ns/net", os.O_RDONLY)
    there = os.open(f"/run/netns/loop-{name}", os.O_RDONLY)
    try:
        os.setns(there, os.CLONE_NEWNET)
        s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(kind))
        s.bind(("eth0", kind))
        return s
    finally:
        os.setns(home, os.CLONE_NEWNET)
        os.close(home), os.close(there)


def count(ear, seconds):
    """How many of our frames arrive in this time?"""
    n, end = 0, time.time() + seconds
    while (left := end - time.time()) > 0:
        ear.settimeout(left)
        try: ear.recv(200)
        except TimeoutError: break
        n += 1
    return n


def greet():
    """The server speaks first. After a storm the switches have a wrong place for it in their tables, and only its own frame corrects that."""
    for _ in range(5):
        ns("server", f"ping -c 1 -W 1 {IP['teller']}", check=False)
        if way(2): return
    raise RuntimeError("the teller and the server don't reach each other")


def storm(frames):
    if look("main")["stp"]: sys.exit("spanning tree is on, so there will be no storm. Start again:  loop.py up")
    greet()                                                                  # both learn each other's address now, so that ARP stays quiet later
    mac = bytes.fromhex(mac_of("server").replace(":", ""))
    ear, mouth = plug_in_socket("teller", OURS), plug_in_socket("server", OURS)
    frame = b"\xff" * 6 + mac + OURS.to_bytes(2, "big") + b"is anybody there?".ljust(SMALL - 14, b"\0")
    mouth.send(frame)
    print(f"ring open, 1 broadcast: copies that reach the teller: {count(ear, 0.5)}")
    a, b = RING[2]
    # If this program is killed in the middle, the watchman still pulls the cable.
    watchman = subprocess.Popen(["sh", "-c", f"sleep {STORM + 3}; ip netns exec loop-{a} ip link set to-{b} down"], start_new_session=True)
    try:
        plug(a, b)
        while [look(x)["ports"]["to-" + y] for x, y in ((a, b), (b, a))] != ["forwarding"] * 2: time.sleep(0.1)
        for _ in range(frames): mouth.send(frame)
        end = time.time() + STORM
        heard = count(ear, 0.5)
        ping = subprocess.Popen(["ip", "netns", "exec", "loop-teller", "ping", "-c", "10", "-i", "0.1", "-W", "1", IP["server"]], stdout=subprocess.PIPE, text=True)
        ports = []
        while (left := end - time.time()) > 0:
            heard += count(ear, min(left, 0.15))
            ports.append(re.search(r"dev to-(\w+)", fdb("server"))[1])
    finally:
        plug(a, b, "down")
        os.killpg(watchman.pid, signal.SIGKILL)
        watchman.wait()
    print(f"ring closed, {frames} broadcast{'s' if frames > 1 else ''}: copies that reach the teller in {STORM:g} seconds: {heard}")
    print(f"  on paper: {rounds(STORM)} rounds x 2 directions x {frames} = {2 * frames * rounds(STORM)}")
    print(f"  \"where is the server?\" The switch of the tellers, asked {len(ports)} times: {' '.join(ports)}")
    came = re.search(r"(\d+) received", ping.communicate()[0])[1]
    print(f"  ping from the teller to the server: {came} of 10 came back")
    count(ear, 0.2)                                                          # the last frames that were still in a cable
    print(f"cable pulled again: {count(ear, 0.5)}")
    greet()


def measure(action, what, limit=75):
    """Ping all the time, do something to the network, and say how long the teller was cut off.

    "Noticed nothing" needs patience: a switch believes an old message for up to 20 seconds, so trouble can begin that late."""
    with tempfile.NamedTemporaryFile("w") as log:
        p = subprocess.Popen(["ip", "netns", "exec", "loop-teller", "ping", "-D", "-i", "0.1", "-W", "1", IP["server"]], stdout=log, stderr=log)
        try:
            time.sleep(1)
            t0 = time.time()
            action()
            while True:
                time.sleep(0.5)
                now = time.time()
                with open(log.name) as so_far: times = answers(so_far)
                cut = silence(times, t0, now)
                back = len([t for t in times if t > now - 1.5]) >= 10        # a steady flow again, not one lucky answer
                if back and (cut > 1 or now - t0 > PATIENCE): break
                if now - t0 > limit: break
        finally:
            p.kill()
            p.wait()
    if not back: print(f"{what}: no answer for {now - t0:.0f} seconds, and still none")
    elif cut < 1: print(f"{what}: the teller noticed nothing (longest silence {cut} s)")
    else: print(f"{what}: the teller was cut off for {cut} seconds")


def tree():
    def start():
        for name in SWITCHES: ns(name, "ip link set br0 down")
        for name in SWITCHES: ns(name, "ip link set br0 type bridge stp_state 1")
        plug(*RING[2])
        for name in SWITCHES: ns(name, "ip link set br0 up")
    measure(start, "spanning tree on, all switches start")
    show()


def pull(silent):
    settled()
    other = way() or sys.exit("the teller doesn't reach the server even now. Plug everything in first:  loop.py mend")
    if silent:
        def cut():
            for here, there in (("hall", other), (other, "hall")): ns(here, f"tc qdisc change dev to-{there} root netem loss 100%")
    else:
        def cut(): plug("hall", other, "down")
    measure(cut, f"cable hall - {other} " + ("dead in the middle, both cards still up" if silent else "pulled"))
    show()


def mend():
    def again():
        for a, b in RING:
            for here, there in ((a, b), (b, a)): ns(here, f"tc qdisc change dev to-{there} root netem delay {DELAY * 1000:g}ms rate {RATE}bit limit 100 loss 0%")
            plug(a, b)
    measure(again, "all cables plugged in")
    show()


def laptop(out):
    measure(lambda: ns("laptop", f"ip link set eth0 {'down' if out else 'up'}"), "the laptop goes away" if out else "a laptop with priority 0 in the store room")
    show()


def on_paper(priorities, with_laptop):
    switches = dict(SWITCHES)
    for name, value in priorities: switches[name] = (value, switches[name][1])
    cables = list(RING)
    if with_laptop: switches["laptop"] = LAPTOP; cables.append(SOCKET)
    root, roles = plan(switches, cables)
    for name in sorted(switches, key=lambda n: switches[n]): print(f"  {name:<8}{switches[name][0]:>6}  {switches[name][1]}" + ("   <- lowest, so it is the root" if name == root else ""))
    for n, (a, b) in enumerate(cables): print(line(a, b, roles[n, a], roles[n, b], "blocked"))


def pair(text):
    name, _, value = text.partition("=")
    if name not in SWITCHES or not value.isdigit() or int(value) > 61440 or int(value) % 4096: raise argparse.ArgumentTypeError("write it like main=4096: main, hall or store, and a multiple of 4096 up to 61440")
    return name, int(value)


def stop(number, frame):
    raise KeyboardInterrupt


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="what", required=True)
    for word in ("up", "tree", "show", "mend", "down"): s.add_parser(word)
    s.add_parser("storm").add_argument("--frames", type=int, default=1, choices=range(1, MOST + 1), metavar=f"1..{MOST}")
    s.add_parser("pull").add_argument("--silent", action="store_true")
    s.add_parser("laptop").add_argument("--out", action="store_true")
    o = s.add_parser("plan"); o.add_argument("--priority", type=pair, action="append", default=[]); o.add_argument("--laptop", action="store_true")
    a = p.parse_args()
    if a.what == "plan": return on_paper(a.priority, a.laptop)
    if os.name != "posix" or os.geteuid() != 0: sys.exit("run this as root inside BankLab:  wsl -d BankLab   (only \"plan\" works on Windows)")
    if a.what not in ("up", "down") and not is_open(): sys.exit("the ring is not there. Build it first:  python3 loop.py up")
    for number in (signal.SIGTERM, signal.SIGHUP): signal.signal(number, stop)          # a closed window counts as Ctrl+C
    try:
        if a.what == "up": up(); print("three switches, a teller and a server. The cable hall - store is not plugged in yet")
        elif a.what == "down": down(); print("the ring is gone")
        elif a.what == "storm": storm(a.frames)
        elif a.what == "pull": pull(a.silent)
        elif a.what == "laptop": laptop(a.out)
        else: {"tree": tree, "show": show, "mend": mend}[a.what]()
    except BaseException as problem:
        if isinstance(problem, SystemExit): raise
        for number in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(number, signal.SIG_IGN)
        down()
        sys.exit("stopped, and the whole lab is closed" if isinstance(problem, KeyboardInterrupt) else f"{type(problem).__name__}: {problem}\nthe whole lab is closed")


if __name__ == "__main__":
    main()
