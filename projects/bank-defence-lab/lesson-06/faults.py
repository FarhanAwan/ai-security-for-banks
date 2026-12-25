"""STOP. This file holds all ten faults and their repairs. Read it after you have found some of them yourself.

Each fault: words (what Junaid says, never the cause), plant (what fault.py does), cause and repair (shown by "fault.py explain"),
hide and unhide (a repair that only hides the symptom, used by prove.py). All commands run in the folder net/.
"""
B = "python3 bank.py in "
CLIENTS = "staff1 staff2 br1-staff1 br2-staff1 admin1 web guest1 cam1"
NAMES = "10.66.20.80 web.sitara.lab\\n10.66.20.90 files.sitara.lab\\n10.66.20.50 logs.sitara.lab\\n10.66.30.10 pay.sitara.lab\\n198.51.100.66 www.example.com\\n"
START_NAMES = B + "hq-rtr dnsmasq --conf-file=/run/bank/dnsmasq.conf --log-facility=/var/log/bank/dns-dhcp.log"
STOP_NAMES = "kill $(cat /run/bank/dnsmasq.pid); sleep 1"
FORWARD = "nft {} rule inet bank forward "
LAHORE = "The Lahore branch (branch 1) has nothing: no intranet page, no shared files, no websites. The other branch works."
INTRANET = "The intranet page doesn't open, for anybody. The shared files are fine."
PAYMENTS = "No payment has gone out for some time. The web server can't hand its orders to the payment program. All pages open normally."


def write_hosts(who):
    """A private list of names on each computer: the classic way to hide a broken name service."""
    return f'for c in {who}; do printf "{NAMES}" > /etc/netns/$c/hosts; done'


FAULTS = {
    1: {"title": "a socket in the wrong VLAN", "layer": "switch",
        "words": "One of my people at head office, on the computer staff2, can open nothing since this morning. The colleague at the next desk, staff1, works normally.",
        "plant": [B + "hq-sw bridge vlan del dev port2 vid 10", B + "hq-sw bridge vlan add dev port2 vid 50 pvid untagged"],
        "cause": "On the switch, the socket of staff2 (port2) stood in VLAN 50 (guests) and not in VLAN 10 (staff). So staff2 couldn't even reach its own gateway.",
        "repair": [B + "hq-sw bridge vlan del dev port2 vid 50", B + "hq-sw bridge vlan add dev port2 vid 10 pvid untagged"],
        "hide_name": "add VLAN 10, but leave VLAN 50 on the socket",
        "hide": [B + "hq-sw bridge vlan add dev port2 vid 10 pvid untagged"], "unhide": []},
    2: {"title": "a wrong mask on the web server", "layer": "address", "words": INTRANET,
        "plant": [B + "web ip addr add 10.66.20.80/16 dev eth0", B + "web ip addr del 10.66.20.80/24 dev eth0"],
        "cause": "The web server had the mask /16 and not /24. It took every computer in 10.66 for a neighbour, asked for them with ARP on its own cable, and never sent its answers to the router. "
                 "Junaid didn't know that payments were stuck too: the payment program was such a false neighbour.",
        "repair": [B + "web ip addr add 10.66.20.80/24 dev eth0", B + "web ip addr del 10.66.20.80/16 dev eth0"],
        "hide_name": "let the router answer ARP questions for everybody (proxy ARP)",
        "hide": [B + "hq-rtr sysctl -qw net.ipv4.conf.servers.proxy_arp=1"], "unhide": [B + "hq-rtr sysctl -qw net.ipv4.conf.servers.proxy_arp=0"]},
    3: {"title": "a missing default route on the file server", "layer": "route", "words": "Nobody can open the shared files. The intranet page is fine.",
        "plant": [B + "files ip route del default"],
        "cause": "The file server had no default route. Questions arrived, but it knew no way back to anybody outside its own subnet.",
        "repair": [B + "files ip route add default via 10.66.20.1"],
        "hide_name": "give it a route for 10.66.0.0/16 only",
        "hide": [B + "files ip route add 10.66.0.0/16 via 10.66.20.1"], "unhide": [B + "files ip route del 10.66.0.0/16"]},
    4: {"title": "a dead line, and a backup that was dead before", "layer": "line", "words": LAHORE,
        "plant": ["python3 bank.py cut br1-rtr br2-rtr", "python3 bank.py cut hq-rtr br1-rtr --silent"],
        "cause": "Two lines were dead. The cable of the backup line had been out for some time, and nobody had noticed. Then the main line died in the middle: its cards still say \"up\".",
        "repair": ["python3 bank.py mend hq-rtr br1-rtr", "python3 bank.py mend br1-rtr br2-rtr", "sleep 13"],
        "hide_name": "mend only the main line",
        "hide": ["python3 bank.py mend hq-rtr br1-rtr", "sleep 13"], "unhide": []},
    5: {"title": "a routing program that is off", "layer": "route", "words": LAHORE,
        "plant": ["for p in $(ip netns pids br1-rtr); do [ \"$(cat /proc/$p/comm)\" = ospfd ] && kill $p; done"],
        "cause": "The lines were fine. The program ospfd on the branch router was not running, so nobody told the routers the ways.",
        "repair": [B + "br1-rtr /usr/lib/frr/ospfd -d -N br1-rtr -A 127.0.0.1", B + "br1-rtr vtysh -N br1-rtr -b", "sleep 13"],
        "hide_name": "type static routes on both sides",
        "hide": [B + "br1-rtr ip route add default via 10.66.255.1", B + "hq-rtr ip route add 10.66.129.0/24 via 10.66.255.2"],
        "unhide": [B + "br1-rtr ip route del default", B + "hq-rtr ip route del 10.66.129.0/24"]},
    6: {"title": "a wrong name record", "layer": "name", "words": INTRANET,
        "plant": ["sed -i 's/web.sitara.lab,10.66.20.80/web.sitara.lab,10.66.20.90/' /run/bank/dnsmasq.conf", STOP_NAMES, START_NAMES],
        "cause": "The name web.sitara.lab led to 10.66.20.90, the file server. It has no web page, so it refused. The web server itself was fine.",
        "repair": ["sed -i 's/web.sitara.lab,10.66.20.90/web.sitara.lab,10.66.20.80/' /run/bank/dnsmasq.conf", STOP_NAMES, START_NAMES],
        "hide_name": "write the right address into the hosts file of every computer",
        "hide": [write_hosts(CLIENTS)], "unhide": [f"for c in {CLIENTS}; do rm -f /etc/netns/$c/hosts; done"]},
    7: {"title": "the name service is down", "layer": "name", "words": "Nothing opens, for nobody: no intranet page, no shared files, no websites. Every branch is calling me.",
        "plant": [STOP_NAMES],
        "cause": "The program dnsmasq on the head office router was not running. No names for anybody, and no new addresses either. Everything else was fine.",
        "repair": [START_NAMES],
        "hide_name": "write all names into the hosts file of every computer",
        "hide": [write_hosts(CLIENTS)], "unhide": [f"for c in {CLIENTS}; do rm -f /etc/netns/$c/hosts; done"]},
    8: {"title": "a missing firewall line", "layer": "rule", "words": PAYMENTS,
        "plant": [B + "hq-rtr nft delete rule inet bank forward handle $(" + B + "hq-rtr nft -a list chain inet bank forward | grep 'sends payment orders' | sed 's/.*handle //')"],
        "cause": "On the router, the firewall line \"servers to payments, port 8443\" was gone. The table zones.csv still has it: the router had drifted away from its source.",
        "repair": ["python3 bank.py reload"],
        "hide_name": "open everything between servers and payments",
        "hide": [B + "hq-rtr " + FORWARD.format("insert") + "iifname servers oifname payments accept"], "unhide": []},
    9: {"title": "a wide firewall line", "layer": "rule",
        "words": "Nothing is broken. But somebody at head office typed a wrong address and got an answer from the payment database. Is that right?",
        "plant": [B + "hq-rtr " + FORWARD.format("insert") + "iifname staff accept"],
        "cause": "Somebody had typed \"accept everything from staff\" on the router, above all other lines. Nobody calls about a door that is too wide.",
        "repair": ["python3 bank.py reload"],
        "hide_name": "add one more line that blocks staff from payments",
        "hide": [B + "hq-rtr " + FORWARD.format("insert") + "iifname staff oifname payments drop"], "unhide": []},
    10: {"title": "a dead program behind a good firewall", "layer": "program", "words": PAYMENTS,
         "plant": ["kill $(ip netns pids pay)"],
         "cause": "The machine pay was on, and the firewall let the web server through. But the payment program was not running, and neither was the database port 1433 beside it.",
         "repair": [B + "pay python3 listener.py pay 8443 1433 >> /var/log/bank/pay.log 2>&1 &", "sleep 1"],
         "hide_name": "start it by hand with one port too many",
         "hide": [B + "pay python3 listener.py pay 8443 1433 80 > /dev/null 2>&1 &", "sleep 1"], "unhide": ["kill $(ip netns pids pay)", "sleep 1"]},
}
