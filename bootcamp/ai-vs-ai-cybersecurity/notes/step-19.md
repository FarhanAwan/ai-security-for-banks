# Step 19: Segmentation and zero trust

Someone already controls one staff desktop. Make sure that this gets them almost nothing: closed doors between the zones, and a last door that asks who you are and which computer you use.

- **What:** You write down which zone may talk to which, and why. Everything else is closed. In front of the payments server you put a door that checks the person and the device. Then you try to get through, and an alarm must go off.
- **Why:** You can't stop every bad click. You can decide how far it leads.
- **Valmora asked for:** "Getting one desktop must get you almost nothing." With proof, not with a drawing.

## Remember

- List the good, deny the rest, give each line a reason.
- Stateful: answers pass, new connections need a line.
- Same VLAN: the router sees nothing.
- The network lets you knock. Person and device open.
- A test counts only if the goal was really listening.
- Blocked is half. The alarm is the other half.
- Exam: CCNA domain 4 (services and security). The step says: not on SecAI+.

## The picture

```text
 staff desktop
   |  F1 names, F2 files, F4 logs ------> servers, Wazuh
   |
   |  F3, port 443 ---> [ DOOR ] --- approver + bank laptop ---> payments
   |                       |
   |                       +-------- anyone else: 403
   |
   +--X  directly to payments: dropped, counted, ALARM
```

## The flow

1. Staff desktop -> Firewall hq-rtr: SYN to .70.20
2. Firewall hq-rtr: no line fits: drop
3. Firewall hq-rtr: sensor: alert
4. Staff desktop -> Firewall hq-rtr: SYN to the door, port 443
5. Firewall hq-rtr -> Payments door: line F3: allow
6. Payments door: laptop: known
7. Payments door: analyst: refuse
8. Payments door: approver: allow
9. Payments door -> Payments: this one request

## Decisions

### Which flows does the business need, and what happens to the rest?

- **Options:** Block what is known to be bad; Allow what is needed, deny the rest
- **Chosen:** Allow the list, deny the rest. (given by the bootcamp)
- **Why:** You can finish a list of what a bank needs. A list of bad things never ends.
- **Cost:** The first list is always too short.
- **Decide differently when:** Guests going to the internet: there you can't list the goals. Then block inside zones instead.
- **Rule:** List the good. It is shorter.

### How do you switch it on without stopping the bank?

- **Options:** All at once, at night; Watch first, then close zone by zone
- **Chosen:** Suggested: count and note what would be denied for one full month. Then close one zone at a time, payments first, with a tested way back. (you will decide this)
- **Why:** Some flows run only at month-end, such as the salary file.
- **Cost:** The attacker's way stays open while you watch.
- **Decide differently when:** You are under attack now. Then close first and repair later.
- **Rule:** Watch one full business cycle before you close.

### How small should the zones be?

- **Options:** A few big zones; A border around each service
- **Chosen:** Suggested: big zones for most, a border of its own for payments. (you will decide this)
- **Why:** Each border costs rules and care. Spend them where the money is.
- **Cost:** Servers in one zone can still reach each other.
- **Decide differently when:** Everything runs on a platform that writes the rules for you.
- **Rule:** Draw the smallest circle around the biggest loss.

### What must be true before someone reaches payments?

- **Options:** Right network; Right password; Right person, role and device
- **Chosen:** Person, role and managed device. (given by the bootcamp)
- **Why:** Then a thief needs three things instead of one.
- **Cost:** A broken laptop stops an approver. Keep a spare one ready.
- **Decide differently when:** Machines talk to machines. Then use a certificate per service.
- **Rule:** The network lets you knock. Identity opens.

### What if the identity check itself is down?

- **Options:** Let everybody in; Let nobody in; Nobody, except by a sealed emergency way
- **Chosen:** Suggested: nobody, plus an emergency account that two people open together and that sets off an alarm. (you will decide this)
- **Why:** Otherwise an attacker only has to break the check.
- **Cost:** Payments may wait for an hour.
- **Decide differently when:** Lives depend on access, as in a hospital.
- **Rule:** Decide on a quiet day what fails closed.

### Should each blocked try raise an alarm?

- **Options:** Each one; None, it was blocked; Those without an innocent reason
- **Chosen:** Suggested: alarm for payments and management. Count the rest. (you will decide this)
- **Why:** A printer that searches the network isn't a robber.
- **Cost:** Careful tries elsewhere stay unseen.
- **Decide differently when:** The network is so quiet that each drop is news.
- **Rule:** A closed door that someone tries is still news.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Each line F1 to F4 works | The business runs | A rule that blocks the bank |
| Each other pair fails, while a program listens at the goal and an allowed neighbour reaches it | It is the firewall that blocks | "Blocked" because the server was off |
| The denied counter goes up during your tries | This list stopped them | A missing route that looks like a rule |
| The same over IPv6 | No second road | Rules for IPv4 only |
| Analyst, unknown laptop, approver: no, no, yes | Person and device both count | A door that checks only one |
| Repeat one blocked try and measure the time to the case | Someone hears it | Blocked, but silent |
| Restart the lab, run all again | The rules are in files | Rules that lived only in memory |

## Recipe for another business

1. Name what must never be lost.
2. List who needs it, by which port, and why.
3. Watch the real traffic for a full cycle.
4. Close one zone, test, have the way back ready.
5. Put a door with person and device before the most valuable service.
6. Try to cross, and check that the alarm rings.
7. Review each opening by its date.

## Say it in 30 seconds

Sooner or later, someone clicks on the wrong thing. So from a teller's computer, only a few listed ways are open, each with a reason. The payments system also asks who you are and which computer you use. And if someone rattles at a closed door, we know within minutes.

_Made by build.py from content/step_19.py. Change the content file, not this page._
