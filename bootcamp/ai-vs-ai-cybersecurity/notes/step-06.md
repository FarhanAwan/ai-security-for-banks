# Step 06: Network services and security

Follow one branch computer through its first minutes: it gets an address, asks for a name, meets a list of rules, and every refusal is written down with the right time.

- **What:** You add the services that every network needs quietly: addresses, names, time and logs. Then you write the lists that say who may talk to whom, test each line, and encrypt the traffic between the sites.
- **Why:** Rules without a log can't be proved. A log with a wrong clock proves nothing.
- **Valmora asked for:** logs that arrive, clocks that agree, no "allow everything" at the end of a list, and encrypted lines.

## Remember

- First match wins. No match: no.
- nftables: write `policy drop` yourself.
- DORA: Discover, Offer, Request, Acknowledge. A broadcast needs a relay.
- Extended near the sender, standard near the receiver.
- Syslog: 0 is worst.
- Exam: CCNA domain 4 (services and security). In v2.0, SNMP and syslog are in domain 5, DHCP in 1.

## The picture

```text
 desktop
    |  1 answers to allowed questions?  -> pass
    |  2 names (53)?                    -> pass
    |  3 files (445)?                   -> pass
    |  4 web (80)?                      -> pass
    |  5 keep the address (67)?         -> pass
    |  nothing fits                     -> DROP + LOG
    v                                          |
 [====== tunnel ======] head office            v
                                       one server, one clock
```

## The flow

1. Desktop, branch 1 -> Branch router: DHCP Discover, to all
2. Branch router -> Head office services: relay: from 10.66.129.1
3. Head office services -> Branch router: Offer: 10.66.129.10
4. Branch router -> Desktop, branch 1: Offer
5. Desktop, branch 1 -> Branch router: to the file server, port 445
6. Branch router: line 3 fits: allow
7. Branch router -> Head office services: inside the tunnel
8. Desktop, branch 1 -> Branch router: to 10.66.60.10, port 22
9. Branch router: no line fits: drop
10. Branch router -> Head office services: syslog: who, where, 09:02:11

## Decisions

### Which traffic goes first when the branch line is full?

- **Options:** Voice; Cash machines and core banking; First come, first served
- **Chosen:** Suggested: voice first with a small fixed limit, then cash machines and core banking with a guaranteed share. Updates and backups are dropped first. (you will decide this)
- **Why:** Voice needs little but can't wait. Payments can wait a moment, but must not starve.
- **Cost:** Someone may mark their own traffic as voice. So mark at the switch.
- **Decide differently when:** The line is never full. Then QoS changes nothing.
- **Rule:** Ask what is hurt by waiting, and what is only slower.

### What stands at the end of the list?

- **Options:** Allow the rest; Deny the rest; Deny and log the rest
- **Chosen:** Deny. Suggested: write it out, with a log. (given by the bootcamp)
- **Why:** One "allow any" at the bottom cancels every line above it.
- **Cost:** Calls about forgotten ways.
- **Decide differently when:** You are still finding out what is used. Then log for two weeks, with an end date.
- **Rule:** What nobody asked for stays closed, and leaves a trace.

### Where does the list hang?

- **Options:** Near the sender; Near the receiver; Everywhere
- **Chosen:** An extended list near the sender. (given by the bootcamp)
- **Why:** Forbidden traffic never uses the line to head office.
- **Cost:** Forty copies. They must come from one file (step 7).
- **Decide differently when:** Your list knows only the sender. Then put it near the receiver, or it blocks too much.
- **Rule:** Stop it as early as you can judge it.

### Where are the logs kept?

- **Options:** On each router; On one server in the management network
- **Chosen:** On one server. Suggested: level 6 and more serious. A Cisco list reports its refusals at level 6, so level 5 would lose them. (given by the bootcamp)
- **Why:** Whoever takes over a router can delete its log, but not the copy.
- **Cost:** Storage, and someone who reads it.
- **Decide differently when:** Never only on the device.
- **Rule:** A witness must not live in the suspect's house.

### Addresses from head office, or from each branch?

- **Options:** One DHCP server and relays; A server in each branch
- **Chosen:** One server at head office. (given by the bootcamp)
- **Why:** One plan, one place to look up who had which address.
- **Cost:** When the line is down, new computers get no address.
- **Decide differently when:** The branch must open even without a line.
- **Rule:** Centralise what you must know. Keep local what must survive.

### WireGuard or IPsec?

- **Options:** WireGuard; IPsec
- **Chosen:** WireGuard in the lab, IPsec on paper. (given by the bootcamp)
- **Why:** The first is quick to understand. The second is what partners usually have.
- **Cost:** You learn two sets of words.
- **Decide differently when:** A rule demands certain approved methods, or the other side has only IPsec.
- **Rule:** In your own house choose the simple one. With partners choose the common one.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| One line in `tests/zones.sh` for each allow and each deny | The list does what it says | A rule in the wrong order |
| Record the line before and after the tunnel | Only encrypted UDP remains | A route that goes round the tunnel |
| One message from each router arrives | The log works | A new list that blocks the log itself |
| Break one service and name it from the symptoms | You know who depends on whom | Guessing |
| Try the management network, then find the drop in the log | A forbidden try is seen | Dropped, but silent |

## Recipe for another business

1. Write in words who needs what, and why.
2. Turn each sentence into one line, exact ones first.
3. End with deny and log.
4. Test each line, the noes too.
5. Send logs away from the device, with one clock.
6. Give each rule an owner and a date for review.

## Say it in 30 seconds

Each branch computer gets an address, finds the right server, and passes a guard with a short list. What isn't on the list is refused and written down. All devices share one clock, so we can later say who tried what, and when. And nobody on the line between the sites can read along.

_Made by build.py from content/step_06.py. Change the content file, not this page._
