# Extra 1: Cables, virtual machines and checking a PC

A branch says "the network is slow". Find out in a few minutes whether it is the cable, the computer or the network, and prove it with numbers.

- **What:** Copper and fibre, error counters, power over the cable, virtual machines, and the first checks on Windows, macOS and Linux. The bootcamp's steps leave them out. Its book teaches them.
- **Why:** Every later step assumes that the cable works. In real life it often doesn't, and then the best firewall rule helps nobody.
- **Valmora asked for:** to say after a few minutes which part is ill, and how you know.

## Remember

- Ping the gateway first. It halves the problem.
- Late collisions here and CRC there: duplex mismatch. CRC alone: cable.
- Different fixed speeds: no link. Different duplex: a slow link.
- Only a counter that grows counts.
- A star in the middle of a traceroute is no fault.
- VM: own kernel. Container: shared kernel.
- Exam: CCNA 1.1, 1.2, 1.6 (domain 1), 2.2 and 2.4 (domain 2).

## The picture

```text
 PC ------- switch ------- router ~~~~~~~ head office
 |            |              |                |
 address      duplex         ping with        ping
 gateway      CRC            source           by name
 DNS          late coll.     traceroute       by number

 |<-- loss here? ------------>|
      cable, card, port       |<-- or here? --->|
                                line, route, server
```

## The flow

1. Teller's PC: address, gateway, DNS?
2. Teller's PC -> br3-sw: 100 pings to the gateway
3. br3-sw -> br3-rtr: not all arrive
4. br3-rtr -> br3-sw: 88 of 100 come back
5. br3-rtr -> Web server: 100 pings from the router
6. Web server -> br3-rtr: 100 of 100
7. br3-sw: port: half duplex, late collisions
8. Teller's PC: card back to automatic
9. br3-sw: counters to zero, wait, look

## Decisions

### Where do you start to look?

- **Options:** At the cable, then upwards; At the program, then downwards; In the middle
- **Chosen:** Suggested: in the middle, with a ping to the gateway. (you will decide this)
- **Why:** One test rules out half of the causes.
- **Cost:** You need a current drawing.
- **Decide differently when:** The light at the socket is off. Then start with the cable.
- **Rule:** Choose the test that halves the problem, not the one you like.

### Fix speed and duplex, or leave them on automatic?

- **Options:** Fixed on one side; Fixed on both sides; Automatic on both sides
- **Chosen:** Suggested: automatic on both sides. (you will decide this)
- **Why:** One fixed side leads to the mismatch from the flow. Gigabit on copper needs the automatic agreement anyway.
- **Cost:** A bad cable may quietly agree on a lower speed.
- **Decide differently when:** A very old device can't agree. Then fix both sides, and write it down.
- **Rule:** A setting that two sides share is changed on both or on none.

### Copper or fibre between two buildings?

- **Options:** Copper; Multimode fibre; Single-mode fibre
- **Chosen:** Suggested: single-mode fibre. (you will decide this)
- **Why:** Copper ends at 100 metres and conducts lightning. Single-mode has room for faster devices.
- **Cost:** Dearer light modules, and plugs that must be clean.
- **Decide differently when:** Inside one room: copper is cheap and carries power.
- **Rule:** What is buried in the ground must outlive the devices at its ends.

### Two clients' systems on one server: VMs or containers?

- **Options:** Containers in one system; One VM for each client; One real server for each
- **Chosen:** Suggested: one VM for each client, containers inside it. (you will decide this)
- **Why:** A hole in a shared kernel would open every container on it.
- **Cost:** More memory and more updates.
- **Decide differently when:** All containers belong to one team and one risk. Then share.
- **Rule:** Share a kernel only with those you would also share a room with.

### When is it repaired?

- **Options:** When the user stops calling; When the number that proved the fault stays at zero
- **Chosen:** Suggested: the number, under load, for a day. (you will decide this)
- **Why:** Slowness comes and goes.
- **Cost:** A second look tomorrow.
- **Decide differently when:** The cause is visible, such as a broken plug. Then an hour is enough.
- **Rule:** Close a case with the same measurement that opened it.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Fix one side at 100/full, copy a big file, read both ports | You recognise a duplex mismatch | Blaming the cable because of the CRC errors |
| Set two different fixed speeds | No link at all, so it is no duplex fault | Mixing up the two signs |
| Ping with and without `source` | You test the user's way, not the router's | A missing way back stays hidden |
| Switch DHCP off and renew the address | `169.254...` appears | "The network is down", when only the address is missing |
| Turn off the name server, then ping by name and by number | Names and network are two things | Changing cables for a DNS fault |

## Recipe for another business

1. Ask: one person or all, one program or all, since when?
2. Check address, gateway and DNS on the computer.
3. Ping the gateway, then the goal, under load.
4. Read the port: speed, duplex, errors, log.
5. Change one thing. Reset the counters. Measure again.
6. Write down number, cause and repair.

## Say it in 30 seconds

When a branch says "slow", I don't guess. I check if the computer has a proper address. Then I ask the first router for an answer, a hundred times. If answers get lost there, the fault is in the branch, not in the line. The switch counts errors, and these tell me whether it is the cable or a setting. After the repair I count again.

_Made by build.py from content/step_37.py. Change the content file, not this page._
