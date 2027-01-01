# Extra 2: Protect the switch

Somebody plugs a small box into the socket in the lobby. Seven protections in the switch decide whether that is a visitor without luck or the start of a break-in.

- **What:** The protections for the socket in the wall, against false servers, false gateways, false root switches, loops and floods, and the switch's own address. The bootcamp's steps leave them out. Its book teaches them.
- **Why:** A firewall guards the way between networks. These tricks happen **inside** one network, so the firewall never sees them.
- **Valmora asked for:** a socket that serves an honest device at once, stops a dishonest one, and tells somebody.

## Remember

- Trust only toward the real server.
- Snooping first, table full, then ARP inspection.
- BPDU guard: shuts. Root guard: "not as root". Loop guard: "silence is a warning".
- Root guard faces away from the root, loop guard faces it.
- An SVI needs its VLAN and one working port.
- Look behind the plant before you open the port.
- Exam: CCNA 2.1.d, 2.5 (domain 2) and 4.7 (domain 4).

## The picture

```text
      real server, router
             |
         [ hq-sw1 ]  root
             |
             |  TRUSTED: may give addresses
         [ hq-sw2 ] ====== root guard ->   hq-sw3
          |      |                         loop guard
        Gi0/3  Gi0/5
         PC     small box   NOT trusted
                "I give addresses"  -> drop
                "I am the gateway"  -> drop
                "I am a switch"     -> port shut
```

## The flow

1. Desktop -> hq-sw2: who gives me an address?
2. hq-sw2 -> Small box: same question
3. Small box -> hq-sw2: offer: I am the gateway
4. hq-sw2: untrusted port: drop, log
5. hq-sw2 -> Desktop: the real offer
6. Small box -> hq-sw2: ARP: 10.66.10.1 is at my MAC
7. hq-sw2: not in the table: drop, log
8. Small box -> hq-sw2: IPv6: I am your router
9. Small box -> hq-sw2: BPDU: I am a switch
10. hq-sw2: port shut, log, alarm

## Decisions

### What happens to a socket that nobody uses?

- **Options:** Leave it as it was; Put it in an empty VLAN; Shut it down
- **Chosen:** Suggested: shut it down, and put it in an empty VLAN too. (you will decide this)
- **Why:** The lobby socket was open only because nobody had closed it.
- **Cost:** Moving a desk needs a request.
- **Decide differently when:** Each device must sign in first (802.1X, step 4).
- **Rule:** What nobody uses, nobody watches. Close it.

### In which order do you switch the protections on?

- **Options:** All on one evening; One by one, in one VLAN first
- **Chosen:** Suggested: snooping first. When every device is in the table, ARP inspection. Test VLAN first. (you will decide this)
- **Why:** ARP inspection with an empty table cuts off everybody.
- **Cost:** Some days.
- **Decide differently when:** The building is new and empty.
- **Rule:** First collect the list, then enforce it.

### Shut the port, or only drop the bad message?

- **Options:** Always shut; Always drop; By the kind of lie
- **Chosen:** Suggested: shut for a switch message at a socket. Drop and report for a single false ARP. (you will decide this)
- **Why:** A strange switch at a socket is always wrong. A strange ARP can be a mistake.
- **Cost:** Two rules to explain.
- **Decide differently when:** A cash machine or a medical device hangs there. Then drop, report and send someone.
- **Rule:** The harder the reaction, the surer the sign must be.

### Which ports are trusted?

- **Options:** All ports between switches; Only those toward the real server
- **Chosen:** Suggested: only toward the server. (you will decide this)
- **Why:** If hq-sw2 trusted hq-sw3, one weak switch would open the door for a whole floor.
- **Cost:** A bigger table on hq-sw2, and a higher ARP limit there: an untrusted port is shut above 15 ARP messages a second.
- **Decide differently when:** The other switch does the same checks and you manage it. This is Cisco's usual design.
- **Rule:** Trust a direction because of what lies there, not because of the cable.

### May the switch itself route between VLANs?

- **Options:** Yes, with one SVI per VLAN; No, only the router or firewall
- **Chosen:** Suggested: here only the router. The switch gets one SVI, for management. (you will decide this)
- **Why:** With an SVI in each VLAN and `ip routing`, traffic between zones never meets the firewall.
- **Cost:** The router's cable carries everything.
- **Decide differently when:** Two zones have the same risk and much traffic.
- **Rule:** Every shortcut between zones also goes round the guard.

### Which message wakes somebody at night?

- **Options:** All; By severity number; By meaning
- **Chosen:** Suggested: by meaning. A DHCP offer or a switch message at a socket: now. A single storm: tomorrow. (you will decide this)
- **Why:** Cisco's number says how bad it is for the switch, not for the bank.
- **Cost:** Someone must write the list.
- **Decide differently when:** Never by number alone.
- **Rule:** The maker grades the fault. You grade the danger.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Second DHCP server at a socket | Its offers are dropped and logged | A socket is trusted by mistake |
| The real server still gives addresses | The uplink is trusted | Nobody gets an address on Monday |
| The printer with a fixed address prints | The line by hand is right | ARP inspection cuts off quiet devices |
| Connect a small switch to a socket | The port is shut | The guard is missing on one port |
| Give hq-sw3 the lowest priority | Root guard blocks its ports, hq-sw1 stays root | A side switch takes the lead |

## Recipe for another business

1. Walk through the building and list the sockets that strangers can reach.
2. Shut what nobody uses.
3. Mark the ports toward the real servers as trusted. All others aren't.
4. Collect the table, add fixed devices, then enforce.
5. Test each lie once, and the honest way too.
6. Send the log messages to a person who may act.

## Say it in 30 seconds

In our lobby there is a socket. If a stranger connects a small box, it could tell our computers: "Send everything to me." Our switch no longer believes that. It knows from which side real answers come, and who has which address. Everything else it throws away, it closes the socket, and it calls us.

_Made by build.py from content/step_38.py. Change the content file, not this page._
