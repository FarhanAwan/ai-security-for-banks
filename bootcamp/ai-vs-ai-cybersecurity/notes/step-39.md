# Extra 3: Routing for IPv6

Step 5 again, with the long addresses: how a computer makes its own address, how a router finds the way, and how a backup waits until it is needed.

- **What:** What CCNA tests, the bootcamp's steps leave out and its book now teaches: addresses that computers make themselves, typed IPv6 routes, and OSPFv3, the protocol by which routers tell each other the IPv6 ways.
- **Why:** Most computers already speak IPv6. If nobody plans it, it still runs, and nobody watches it.
- **Valmora asked for:** "Our partner bank will reach us by IPv6 next year. Does a failed line hurt IPv6 as little as IPv4?"

## Remember

- EUI-64: cut, `ff:fe`, turn bit 7.
- `fe80` is for one cable: always name the port.
- `::/0` default, `/64` network, `/128` host.
- Floating: same block, distance above 110.
- OSPFv3: per port, by `fe80`, with a 32-bit router ID.
- Exam: CCNA 1.4 (IPv6 addresses), 3.2 (static routes) and 3.3 (OSPFv3).

## The picture

```text
 desktop                 branch 1 router              head office
    |  fe80::... is mine      |                            |
    |-- any routers? -------->|                            |
    |<- RA: fd66:0:1:10::/64 -|                            |
    |                         |                            |
    |-- to fd66:0:0:20::80 -->|== fe80::1, eth1 [110] ====>|
    |                         |                            |
    |                         |-- fe80::12, eth4 [200] --> branch 2 --> head office
    |                         |   (only if the first is gone)
```

## The flow

1. Staff desktop: make an fe80 address
2. Staff desktop -> Branch 1 router: is this address taken?
3. Staff desktop -> Branch 1 router: any routers here?
4. Branch 1 router -> Staff desktop: RA: prefix, and I am your gateway
5. Staff desktop: prefix + interface ID
6. Staff desktop -> Branch 1 router: to fd66:0:0:20::80
7. Branch 1 router -> Head office router: next hop fe80::1, port eth1
8. Branch 1 router: 40 s without Hello: route out
9. Branch 1 router: floating route moves in

## Decisions

### How do computers get their address?

- **Options:** SLAAC; DHCPv6; By hand
- **Chosen:** Suggested: SLAAC for staff and guests, by hand for servers and routers. (you will decide this)
- **Why:** Desktops come and go. Servers are named in rules and in DNS.
- **Cost:** No list says who had which address. Collect the routers' neighbour tables.
- **Decide differently when:** Auditors want a lease list. Then use DHCPv6.
- **Rule:** Fix the address of what others look for. Let the rest choose.

### Privacy addresses on the bank's own desktops?

- **Options:** On everywhere; Off everywhere; On for guests and laptops, off for fixed desktops
- **Chosen:** Suggested: the third. (you will decide this)
- **Why:** A laptop in a hotel shouldn't be followed. At a teller's desk, a new address each day makes logs harder to read.
- **Cost:** Two settings to manage.
- **Decide differently when:** Your logs name the user, not only the address.
- **Rule:** Be hard to follow for strangers, not for your own auditor.

### Do lines between routers get planned addresses?

- **Options:** Link-local only; A planned /127 per line
- **Chosen:** Suggested: link-local on the lines, and one planned address per router for management. (you will decide this)
- **Why:** Fewer addresses to plan, and the lines can't be reached from far away.
- **Cost:** You can't ping one line from head office, and a trace shows less.
- **Decide differently when:** Your monitoring checks each line by ping, or the device needs an address there. Cisco's Catalyst guide asks for one on each port that forwards IPv6.
- **Rule:** Give a public name only to what must be called from far away.

### One OSPF for both worlds, or two?

- **Options:** OSPFv2 for IPv4 and OSPFv3 for IPv6; OSPFv3 for both
- **Chosen:** Suggested: two, with the same costs. (you will decide this)
- **Why:** CCNA asks for it, and a mistake in one leaves the other running.
- **Cost:** Each change is made and tested twice.
- **Decide differently when:** All devices support both address families in OSPFv3.
- **Rule:** Two systems side by side need one plan and two tests.

### May the firewall drop all ICMPv6?

- **Options:** Drop it all; Allow it all; Allow the kinds that IPv6 needs
- **Chosen:** Suggested: the third. (you will decide this)
- **Why:** ICMPv6 carries RAs, the search for neighbours and the message "packet too big". Without them IPv6 breaks.
- **Cost:** A longer list of rules.
- **Decide differently when:** Never drop everything.
- **Rule:** Before you block a thing, ask who lives on it.

### The client says: "We don't use IPv6." What now?

- **Options:** Ignore it; Switch it off everywhere; Manage it: filter, watch, plan
- **Chosen:** Suggested: manage it. (you will decide this)
- **Why:** Computers make `fe80` addresses anyway. The first false router gives them more.
- **Cost:** Work for something without users yet.
- **Decide differently when:** A closed network, such as cash machines, may switch it off, with a test.
- **Rule:** What runs without an owner belongs to whoever uses it first.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Work out one EUI-64 address on paper, then compare with a script | You can do it in the exam | Adding 2 instead of turning the bit |
| Ping the web server by IPv6, both ways | Ways there and back | A route in one direction only |
| Cut the line during a ping, count what is lost | The floating route works | It has the wrong block, or distance 1 |
| Send an RA from a test computer in the lab | The switch drops it, and an alarm comes | Nobody would notice a false gateway |
| Try a forbidden way by IPv6 | The filter covers both worlds | A rule list for IPv4 only |

## Recipe for another business

1. List what already speaks IPv6.
2. Give each site a /48, each network a /64.
3. Copy the IPv4 design: same lines, same costs, same backups.
4. Write filters for both.
5. Test every failure twice, once per world.

## Say it in 30 seconds

Our network speaks two languages, the old internet addresses and the new ones. Each has its own signs and its own detours. We gave the new one the same roads, the same backups and the same guards as the old one, and we tested both. So a broken line no longer stops half of the traffic.

_Made by build.py from content/step_39.py. Change the content file, not this page._
