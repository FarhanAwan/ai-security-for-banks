#!/usr/bin/env python3
"""The practice bank: routers, a switch, a firewall and computers, all inside one small Linux. Run as root in BankLab.

    ./bank.py up                    everything: VLANs, routes (OSPF), services, firewall
    ./bank.py up --flat             one switch without VLANs, no routers (lesson 2, first part)
    ./bank.py up --no-routing       routers without routes between the sites (lesson 3)
    ./bank.py up --no-services      no address server and no name server (lesson 4)
    ./bank.py up --no-firewall      every zone can reach every zone (lesson 5)
    ./bank.py status                what runs, and what the routers know
    ./bank.py in staff1 ping -c1 10.66.20.80      run a command inside one computer
    ./bank.py cut hq-rtr br1-rtr    pull the cable between two routers     (mend: plug it in again)
    ./bank.py cut hq-rtr br1-rtr --silent    the line dies in the middle: both cards stay up, nothing arrives (lesson 3)
    ./bank.py test                  try every open and every closed door, one computer per zone     (test --all: every computer)
    ./bank.py guard off             the switch believes every address server     (guard on: only the uplink; guard show)
    ./bank.py reload [--zones F]    load the firewall again from zones.csv, or from your own table F
    ./bank.py down                  stop everything, in seconds

Each computer is a Linux network namespace: its own network cards, addresses, routes and firewall, like a separate machine.
The whole bank is built from bank.yml and zones.csv. No namespace has a way to the real network ("sealed").
"""
import argparse
import ipaddress
import os
import shutil
import signal
import subprocess
import sys
import time

import yaml

import doors

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = "/run/bank"                       # process numbers, small configs
LOGS = "/var/log/bank"
FRR = "/usr/lib/frr"
BANK = yaml.safe_load(open(os.path.join(HERE, "bank.yml"), encoding="utf-8"))
ZONES, HOSTS, ROUTERS, WAN, NET = (BANK[k] for k in ("zones", "hosts", "routers", "wan", "internet"))


def sh(cmd, check=True, quiet=False):
    r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True)
    if check and r.returncode:
        sys.exit(f"this command failed: {cmd}\n{r.stderr.strip()}")
    return r if quiet else r.stdout


def ns(name, cmd, check=True):
    return sh(["ip", "netns", "exec", name] + (cmd.split() if isinstance(cmd, str) else cmd), check)


def all_names():
    branch_hosts = [r["host"] for r in ROUTERS.values() if "host" in r]
    return ["hq-sw", *HOSTS, *ROUTERS, *branch_hosts, NET["router"], "outsider"]


def mac(text):
    """A stable hardware address for each card, so that it is the same after every start. 02: means "made by software"."""
    import hashlib
    h = hashlib.sha256(text.encode()).hexdigest()
    return "02:" + ":".join(h[i:i + 2] for i in range(0, 10, 2))


def to(router):
    """The name of the network card that leads to this router: to-hq, to-br1, to-br2."""
    return "to-" + router.split("-")[0]


def cable(a, card_a, b, card_b):
    """One network cable: a pair of cards, one end in each namespace."""
    sh("ip link add tmp-a type veth peer name tmp-b")
    for n, card, tmp in ((a, card_a, "tmp-a"), (b, card_b, "tmp-b")):
        sh(f"ip link set {tmp} netns {n}")
        ns(n, f"ip link set {tmp} name {card} address {mac(n + card)}")
        ns(n, f"ethtool -K {card} tx off", check=False)      # real checksums, so that captures look right
        ns(n, f"ip link set {card} up")


def spawn(name, cmd, log):
    """Start a program inside a namespace and remember its process number."""
    os.makedirs(LOGS, exist_ok=True)
    out = open(f"{LOGS}/{log}", "a")
    p = subprocess.Popen(["ip", "netns", "exec", name] + cmd, stdout=out, stderr=out, stdin=subprocess.DEVNULL, start_new_session=True)
    with open(f"{RUN}/pids", "a") as f:
        f.write(f"{p.pid} {log}\n")
    return p


def add_host(name, ip, prefix, gateway=None):
    ns(name, f"ip addr add {ip}/{prefix} dev eth0")
    if gateway:
        ns(name, f"ip route add default via {gateway}")


def listen(name, ports):
    if ports:
        spawn(name, ["python3", f"{HERE}/listener.py", name, *map(str, ports)], f"{name}.log")


# ---------------------------------------------------------------- parts of the bank
def build_flat():
    """All head office computers in one big network, as in a badly planned office."""
    ns("hq-sw", "ip link add br0 type bridge")
    ns("hq-sw", "ip link set br0 up")
    for i, (name, h) in enumerate(HOSTS.items(), 1):
        cable(name, "eth0", "hq-sw", f"port{i}")
        ns("hq-sw", f"ip link set port{i} master br0")
        ns(name, f"ip addr add 10.66.0.{10 + i}/24 dev eth0")
        listen(name, h.get("listen"))


def build_switch():
    """The same switch, now with a VLAN per zone. Each computer's port belongs to one VLAN; the router gets all of them on one cable."""
    ns("hq-sw", "ip link add br0 type bridge vlan_filtering 1 vlan_default_pvid 0")
    ns("hq-sw", "ip link set br0 up")
    for i, (name, h) in enumerate(HOSTS.items(), 1):
        z = ZONES[h["zone"]]
        cable(name, "eth0", "hq-sw", f"port{i}")
        ns("hq-sw", f"ip link set port{i} master br0")
        ns("hq-sw", f"bridge vlan add dev port{i} vid {z['vlan']} pvid untagged")            # an access port
        add_host(name, h["ip"], 24, z["gw"])
    cable("hq-rtr", "trunk", "hq-sw", "uplink")
    ns("hq-sw", "ip link set uplink master br0")
    for zone, z in ZONES.items():
        ns("hq-sw", f"bridge vlan add dev uplink vid {z['vlan']}")                            # the trunk: every VLAN, with its number
        ns("hq-rtr", f"ip link add link trunk name {zone} type vlan id {z['vlan']}")
        ns("hq-rtr", f"ip addr add {z['gw']}/24 dev {zone}")
        ns("hq-rtr", f"ip link set {zone} up")
    switch_guard("on")
    for name, h in HOSTS.items():
        listen(name, h.get("listen"))


def guard_rules():
    """A computer may ask for an address, but only the uplink (the way to the real server) may answer. Port 68 is where every computer waits for it."""
    ports = ", ".join(f"port{i}" for i in range(1, len(HOSTS) + 1))
    return f"""table netdev guard {{
  chain sockets {{
    type filter hook ingress devices = {{ {ports} }} priority 0; policy accept;
    udp dport 68 counter log group 6 prefix "false-dhcp " drop comment "a socket may ask for an address, never give one"
  }}
}}
"""


def switch_guard(state):
    path = f"{RUN}/switch.nft"
    with open(path, "w") as f:                                # name it, delete it, make it new: works the first time and every time
        f.write("table netdev guard\ndelete table netdev guard\n" + (guard_rules() if state == "on" else ""))
    ns("hq-sw", f"nft -f {path}")


def build_sites():
    for name, r in ROUTERS.items():
        ns(name, "sysctl -qw net.ipv4.ip_forward=1 net.ipv4.conf.all.rp_filter=0 net.ipv4.conf.default.rp_filter=0")
        ns(name, f"ip addr add {r['id']}/32 dev lo")
        if "lan" in r:
            cable(r["host"], "eth0", name, "lan")
            ns(name, f"ip addr add {r['gw']}/24 dev lan")
            add_host(r["host"], r["ip"], 24, r["gw"])
    for w in WAN:
        a, b = list(ipaddress.ip_network(w["net"]).hosts())
        cable(w["a"], to(w["b"]), w["b"], to(w["a"]))
        ns(w["a"], f"ip addr add {a}/30 dev {to(w['b'])}")
        ns(w["b"], f"ip addr add {b}/30 dev {to(w['a'])}")
    edge, link, out = NET["router"], NET["link"], NET["outsider"]
    ns(edge, "sysctl -qw net.ipv4.ip_forward=1")
    cable("hq-rtr", "internet", edge, "to-bank")
    ns("hq-rtr", f"ip addr add {link['hq']}/24 dev internet")
    ns(edge, f"ip addr add {link['edge']}/24 dev to-bank")
    ns(edge, f"ip route add 10.66.0.0/16 via {link['hq']}")   # a real provider would not do this. Here the firewall itself must say no.
    cable("outsider", "eth0", edge, "world")
    ns(edge, f"ip addr add {out['gw']}/24 dev world")
    add_host("outsider", out["ip"], 24, out["gw"])
    listen("outsider", out.get("listen"))
    ns("hq-rtr", f"ip route add default via {link['edge']}")


def frr_config(name):
    r = ROUTERS[name]
    lines = [f"hostname {name}", "log file " + f"{LOGS}/{name}-frr.log", "router ospf", f" ospf router-id {r['id']}", " log-adjacency-changes"]
    lines += [" passive-interface default"]
    cards = []
    for w in WAN:
        if name in (w["a"], w["b"]):
            card = to(w["b"] if name == w["a"] else w["a"])
            cards.append((card, w["cost"]))
            lines.append(f" no passive-interface {card}")
            lines.append(f" network {w['net']} area 0")
    if name == "hq-rtr":
        lines += [f" network {z['net']} area 0" for z in ZONES.values()] + [" default-information originate"]
    else:
        lines.append(f" network {r['lan']} area 0")
    lines += [f" network {r['id']}/32 area 0", "exit"]
    for card, cost in cards:
        lines += [f"interface {card}", f" ip ospf cost {cost}", " ip ospf hello-interval 1", " ip ospf dead-interval 4", " ip ospf network point-to-point", "exit"]
    return "\n".join(lines) + "\n"


def start_routing():
    for name in ROUTERS:
        etc, run = f"/etc/frr/{name}", f"/var/run/frr/{name}"
        for d in (etc, run):
            os.makedirs(d, exist_ok=True)
            shutil.chown(d, "frr", "frr")
        with open(f"{etc}/frr.conf", "w") as f:
            f.write(frr_config(name))
        with open(f"{etc}/vtysh.conf", "w") as f:
            f.write("service integrated-vtysh-config\n")
        shutil.chown(f"{etc}/frr.conf", "frr", "frr")
        os.makedirs(LOGS, exist_ok=True)
        os.chmod(LOGS, 0o777)
        for daemon in ("zebra", "ospfd"):
            ns(name, [f"{FRR}/{daemon}", "-d", "-N", name, "-A", "127.0.0.1"])
        for _ in range(20):
            if sh(["ip", "netns", "exec", name, "vtysh", "-N", name, "-b"], check=False, quiet=True).returncode == 0:
                break
            time.sleep(0.2)


def start_services():
    """hq-rtr gives out addresses and answers names; the branch routers pass address questions on to it."""
    conf = ["no-resolv", "no-hosts", "log-queries", "log-dhcp", "domain=sitara.lab", "local=/sitara.lab/", "bind-interfaces", "except-interface=internet",
            f"dhcp-leasefile={RUN}/leases", f"pid-file={RUN}/dnsmasq.pid", "user=root"]
    conf += [f"host-record={n}.sitara.lab,{ip}" for n, ip in BANK["names"].items()]
    conf += [f"host-record=www.example.com,{NET['outsider']['ip']}"]
    for zone in ("staff", "guest"):
        base = ZONES[zone]["net"].rsplit(".", 1)[0]
        conf.append(f"dhcp-range=set:{zone},{base}.100,{base}.150,255.255.255.0,1h")
        conf.append(f"dhcp-option=tag:{zone},option:router,{ZONES[zone]['gw']}")
        conf.append(f"dhcp-option=tag:{zone},option:dns-server,{ZONES[zone]['gw']}")
    for name, r in ROUTERS.items():
        if "lan" in r:
            base = r["lan"].rsplit(".", 1)[0]
            conf.append(f"dhcp-range=set:{name},{base}.100,{base}.150,255.255.255.0,1h")
            conf.append(f"dhcp-option=tag:{name},option:router,{r['gw']}")
            conf.append(f"dhcp-option=tag:{name},option:dns-server,{ROUTERS['hq-rtr']['id']}")
            spawn(name, ["dnsmasq", "-k", "--port=0", "--user=root", f"--pid-file={RUN}/{name}-relay.pid", f"--dhcp-relay={r['gw']},{ROUTERS['hq-rtr']['id']}", "--log-dhcp", "--log-facility=-"], f"{name}-relay.log")
    with open(f"{RUN}/dnsmasq.conf", "w") as f:
        f.write("\n".join(conf) + "\n")
    spawn("hq-rtr", ["dnsmasq", "-k", f"--conf-file={RUN}/dnsmasq.conf", f"--log-facility={LOGS}/dns-dhcp.log"], "dnsmasq-start.log")      # written to a file by itself: then every line has a time
    for name in all_names():
        if name in HOSTS or name.endswith("staff1"):
            d = f"/etc/netns/{name}"
            os.makedirs(d, exist_ok=True)
            zone = HOSTS.get(name, {}).get("zone")
            server = ZONES[zone]["gw"] if zone else ROUTERS["hq-rtr"]["id"]
            with open(f"{d}/resolv.conf", "w") as f:
                f.write(f"search sitara.lab\nnameserver {server}\n")


def cards_of(zone):
    if zone == "branches": return ["to-br1", "to-br2"]
    if zone == "internet": return ["internet"]
    return [zone]


def zones_file():
    """The table in use: zones.csv, or the one that was given to: bank.py reload --zones FILE"""
    return f"{RUN}/zones.csv" if os.path.exists(f"{RUN}/zones.csv") else os.path.join(HERE, "zones.csv")


def firewall_rules(table=None):
    """Turn zones.csv into nftables rules. The reason of each line becomes its comment. only_from narrows a door to one machine."""
    who = doors.machines(BANK)
    out = ["flush ruleset", "table inet bank {",
           "  chain forward {", "    type filter hook forward priority 0; policy drop;",
           '    ct state established,related accept comment "answers to allowed connections"',
           '    ct state invalid drop',
           '    iifname { "to-br1", "to-br2" } oifname { "to-br1", "to-br2" } accept comment "between the branches: the backup way"']
    for r in doors.lines(table or zones_file(), BANK):
        a, b = (", ".join(f'"{c}"' for c in cards_of(z)) for z in (r["from"], r["to"]))
        one = f'ip saddr {who[r["only_from"]][1]} ' if r.get("only_from") else ""
        out.append(f'    iifname {{ {a} }} {one}oifname {{ {b} }} {r["proto"]} dport {r["port"]} ct state new accept comment "{r["reason"]}"')
    out += ['    limit rate 10/second log group 5 prefix "closed-door "', "    counter comment \"everything else is dropped\"", "  }",
            "  chain input {", "    type filter hook input priority 0; policy drop;", "    ct state established,related accept", '    iifname "lo" accept',
            '    iifname { "to-br1", "to-br2" } ip protocol ospf accept comment "the routers talk to each other"',
            '    iifname != "internet" meta l4proto { tcp, udp } th dport 53 accept comment "names"',
            '    iifname != "internet" udp dport 67 accept comment "addresses"',
            '    iifname != "internet" icmp type echo-request accept comment "ping the gateway"',
            '    iifname "admin" tcp dport 22 accept comment "only admins sign in to the router"', "  }", "}",
            "table ip nat {", "  chain post {", "    type nat hook postrouting priority 100;",
            f'    oifname "internet" masquerade comment "outside sees only {NET["link"]["hq"]}"', "  }", "}"]
    return "\n".join(out) + "\n"


def start_firewall(open_doors=False, table=None):
    rules = firewall_rules(table)
    if open_doors:
        rules = "\n".join(["flush ruleset", "table ip nat {", "  chain post {", "    type nat hook postrouting priority 100;", '    oifname "internet" masquerade', "  }", "}"]) + "\n"
    path = f"{RUN}/hq-rtr.nft"
    with open(path, "w") as f:
        f.write(rules)
    ns("hq-rtr", f"nft -c -f {path}")                       # check first, then load
    ns("hq-rtr", f"nft -f {path}")


# ---------------------------------------------------------------- commands
def up(a):
    down(quiet=True)
    t = time.time()
    os.makedirs(RUN, exist_ok=True)
    for n in all_names():
        sh(f"ip netns add {n}")
        ns(n, "ip link set lo up")
        ns(n, "sysctl -qw net.ipv6.conf.all.disable_ipv6=" + ("0" if a.ipv6 else "1") + " net.ipv6.conf.default.disable_ipv6=" + ("0" if a.ipv6 else "1"), check=False)
    if a.flat:
        build_flat()
    else:
        build_sites()
        build_switch()
        if not a.no_services: start_services()
        start_firewall(a.no_firewall)
        if not a.no_routing:
            start_routing()
            wait_for_routes()
    print(f"the bank is open: {len(all_names())} machines in {time.time() - t:.1f} seconds")


def wait_for_routes(limit=20):
    end = time.time() + limit
    want = [r["lan"] for r in ROUTERS.values() if "lan" in r]
    while time.time() < end:
        table = ns("hq-rtr", "ip route")
        branches = [ns(n, "ip route") for n in ("br1-rtr", "br2-rtr")]       # they need head office and the way out (default), and the second one can come later
        if all(w in table for w in want) and all("10.66.10.0/24" in t and "default" in t for t in branches):
            return
        time.sleep(0.3)
    print("note: the routers have not learned every network yet")


def down(a=None, quiet=False):
    t = time.time()
    have = sh("ip netns list").split("\n")
    have = [h.split()[0] for h in have if h.strip()]
    for n in [n for n in all_names() if n in have]:
        for pid in sh(["ip", "netns", "pids", n]).split():
            try: os.kill(int(pid), signal.SIGKILL)
            except ProcessLookupError: pass
        sh(f"ip netns del {n}")
        shutil.rmtree(f"/etc/netns/{n}", ignore_errors=True)
        for d in ("/etc/frr", "/var/run/frr"): shutil.rmtree(f"{d}/{n}", ignore_errors=True)
    shutil.rmtree(RUN, ignore_errors=True)
    if not quiet: print(f"the bank is closed ({time.time() - t:.1f} seconds)")


def status(a):
    have = sh("ip netns list")
    if "hq-sw" not in have: return print("the bank is closed. Start it with: ./bank.py up")
    for n in all_names():
        addrs = [l.split()[3] for l in ns(n, "ip -o -4 addr").split("\n") if l and " lo " not in l]
        progs = sorted({open(f"/proc/{p}/comm").read().strip() for p in sh(["ip", "netns", "pids", n]).split() if os.path.exists(f"/proc/{p}")})
        print(f"{n:<11} {', '.join(addrs) or '-':<60} {' '.join(progs)}")


def run_in(a):
    if not a.command: sys.exit("which command? For example: ./bank.py in staff1 ping -c1 10.66.20.80")
    os.execvp("ip", ["ip", "netns", "exec", a.name] + a.command)      # take the command's place, so that Ctrl+C stops the command itself


def wire(a, state):
    silent = getattr(a, "silent", False)
    for n, card in ((a.a, to(a.b)), (a.b, to(a.a))):
        if silent:                                          # the line dies somewhere on the way: the card stays up, but nothing arrives
            ns(n, ["nft", f"table netdev dead-{card} {{ chain in {{ type filter hook ingress device {card} priority -500; policy drop; }}; }}"])
            continue
        if state == "up": ns(n, f"nft delete table netdev dead-{card}", check=False)
        ns(n, f"ip link set {card} {state}")
    print(f"{a.a} <-> {a.b}: " + ("dead in the middle, both cards still up" if silent else f"cable {'pulled' if state == 'down' else 'plugged in'}"))


def test(a):
    """Every line of zones.csv must work, and every other pair of zone and listening port must be closed."""
    sys.exit(doors.main(BANK, zones_file(), a.verbose, a.all))


def guard(a):
    if a.state == "show": return print(ns("hq-sw", "nft list ruleset") or "no guard: the switch believes every address server", end="\n")
    switch_guard(a.state)
    print("the switch now " + ("lets only the uplink give out addresses" if a.state == "on" else "believes every address server"))


def reload(a):
    """Make the rules again from the table. Open connections stay open: the router's memory (conntrack) is not touched."""
    start_firewall(table=a.zones or os.path.join(HERE, "zones.csv"))         # a table with a mistake stops here, and the old rules stay
    if a.zones: shutil.copy(a.zones, f"{RUN}/zones.csv")
    elif os.path.exists(f"{RUN}/zones.csv"): os.remove(f"{RUN}/zones.csv")
    print(f"the firewall is loaded from {a.zones or 'zones.csv'}")


def main():
    if os.name != "posix" or os.geteuid() != 0:
        sys.exit("run this as root inside BankLab:  wsl -d BankLab")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="what", required=True)
    u = s.add_parser("up"); u.set_defaults(go=up)
    for f in ("--flat", "--no-routing", "--no-services", "--no-firewall", "--ipv6"): u.add_argument(f, action="store_true")
    s.add_parser("down").set_defaults(go=down)
    s.add_parser("status").set_defaults(go=status)
    i = s.add_parser("in"); i.add_argument("name"); i.add_argument("command", nargs=argparse.REMAINDER); i.set_defaults(go=run_in)
    for word, state in (("cut", "down"), ("mend", "up")):
        c = s.add_parser(word); c.add_argument("a"); c.add_argument("b"); c.set_defaults(go=lambda a, st=state: wire(a, st))
        if word == "cut": c.add_argument("--silent", action="store_true")
    t = s.add_parser("test"); t.add_argument("-v", "--verbose", action="store_true"); t.add_argument("--all", action="store_true"); t.set_defaults(go=test)
    g = s.add_parser("guard"); g.add_argument("state", choices=["on", "off", "show"]); g.set_defaults(go=guard)
    r = s.add_parser("reload"); r.add_argument("--zones"); r.set_defaults(go=reload)
    s.add_parser("rules").set_defaults(go=lambda a: print(firewall_rules(), end=""))
    a = p.parse_args()
    a.go(a)


if __name__ == "__main__":
    main()
