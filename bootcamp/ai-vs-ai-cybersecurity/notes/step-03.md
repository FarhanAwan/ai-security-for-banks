# Step 03: Switching: zones on shared cables

Divide one set of switches into separate networks for staff, servers, cash machines and guests. Make sure that a cable in the wrong socket doesn't stop the bank. Then prove both.

- **What:** You add a second switch, put each device into a zone (**VLAN**), connect the switches with two bundled cables, and switch on the protection against loops.
- **Why:** After a break-in, the attacker wants to move on from the first desktop. Zones make that hard, at almost no cost.
- **Valmora asked for:** zones that can't see each other, and switches that survive a cable in the wrong port.

## Remember

- A switch learns senders and floods what it doesn't know.
- The port decides the VLAN. The tag carries it over a trunk.
- Between VLANs there is only the router.
- Lowest bridge ID wins. Choose it, or luck will.
- Before you believe a "blocked", see a ping that works.
- Exam: CCNA domain 2 (switching and network access).

## The picture

```text
 desktop A        hq-sw1  =====trunk=====  hq-sw2        desktop B
 [to|from|data] -> eth3   [to|from|10|data]  eth4 -> [to|from|data]
   no tag         VLAN 10      tag 10       VLAN 10       no tag

                                            eth7    X  guest
                                            VLAN 40    gets nothing
```

## The flow

1. Desktop A -> hq-sw1: to all: who is 10.66.10.12?
2. hq-sw1: port eth3: VLAN 10, learn MAC
3. hq-sw1 -> hq-sw2: same frame + tag 10
4. hq-sw2: guest port? VLAN 40: no
5. hq-sw2 -> Desktop B: tag removed, delivered
6. Desktop B -> hq-sw2: that is me
7. hq-sw2 -> hq-sw1: A is behind the trunk + tag 10
8. hq-sw1 -> Desktop A: only port eth3, no tag

## Decisions

### What makes a zone?

- **Options:** Each department; Each floor; Each kind of risk
- **Chosen:** Each kind of risk: staff, servers, cash machines, guests, voice, management. (given by the bootcamp)
- **Why:** A zone is a place for one rule.
- **Cost:** Every wish to cross needs a router and a reason.
- **Decide differently when:** The law demands a wall between departments.
- **Rule:** If the damage would be different, make it a different zone.

### Which switch is the root?

- **Options:** Leave it to chance; Choose root and backup
- **Chosen:** Suggested: hq-sw1, because the router is connected there. hq-sw2 is the backup. (you will decide this)
- **Why:** By default the lowest MAC wins, often an old switch. Traffic then takes a longer way.
- **Cost:** Remember it when replacing a switch.
- **Decide differently when:** There is only one switch. Protect its device ports anyway.
- **Rule:** If a system elects a boss, decide who should win.

### What may cross the trunk?

- **Options:** All VLANs, native VLAN 1; Only ours, and an unused native VLAN
- **Chosen:** Only ours. Suggested native VLAN: 999, on both ends. (given by the bootcamp)
- **Why:** If attackers sit in the native VLAN, they can send a frame with two tags. The first switch removes one, the second obeys the other: the frame lands in another zone (**VLAN hopping**). In an unused native VLAN nobody sits.
- **Cost:** Each new VLAN must be allowed on each trunk.
- **Decide differently when:** An old device can't tag. Give it an access port.
- **Rule:** Don't use a default value for anything that matters.

### A port was shut by BPDU guard. Who opens it again?

- **Options:** It opens itself after some minutes; A person, after a look
- **Chosen:** Suggested: a person. (you will decide this)
- **Why:** The strange switch may still be there.
- **Cost:** The desk is offline until someone comes.
- **Decide differently when:** A far branch without staff who can help. Then use a timer, and an alarm.
- **Rule:** Stop by machine. Restart by a person who knows the reason.

### Two cables: one as a spare, or both together?

- **Options:** Spanning tree blocks one; LACP bundles them
- **Chosen:** Bundle them. (given by the bootcamp)
- **Why:** Both work, and a break costs almost no time. Spanning tree sees only one cable.
- **Cost:** Both ends must match. One conversation still uses only one cable.
- **Decide differently when:** The cables go to two separate switches.
- **Rule:** A spare that works every day is a spare that works.

### When is "blocked" a proof?

- **Options:** When the ping fails; When it fails for the right reason
- **Chosen:** Suggested: change one thing at a time, and also show a **ping** ("are you there?") that works. (you will decide this)
- **Why:** A ping can fail because an address is missing. That says nothing about the zone.
- **Cost:** More test cases.
- **Decide differently when:** Never for security tests.
- **Rule:** Before you believe a no, get a yes from the same test.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Each zone against each other zone | Zones are separate | A port in the wrong VLAN |
| Record the trunk | The frame carries tag 10 | Staff traffic in the native VLAN |
| Second cable without a bundle | One port gets blocked | Spanning tree is off |
| A strange switch at a staff port | The port is shut | The guard is missing on one port |
| Pull one cable of the bundle during a ping | At most a few are lost | Only one cable was really in use |
| Two devices in different VLANs, for a moment with addresses from **one** subnet | The VLAN itself blocks | `vlan_filtering` is off, and nobody notices |

## Recipe for another business

1. List the kinds of risk. Each becomes a zone.
2. Give each port exactly one zone. Unused ports: off.
3. Allow only named zones on cables between switches.
4. Choose the root and its backup.
5. Guard every device port, and send its alarm to someone.
6. Test each pair of zones, with one test that must succeed.

## Say it in 30 seconds

All devices in the bank share the same cables and boxes. We divide them into zones, as if each had its own. A guest can't see a cash machine, although both are connected to the same box. And if someone plugs a cable into the wrong socket, the box notices and closes that socket, so the bank keeps running.

_Made by build.py from content/step_03.py. Change the content file, not this page._
