# Step 05: Routing between sites

Head office and three branches become one network. You write the ways by hand first, then let the routers find them, then cut a line and see who still works.

- **What:** You connect the sites: first with ways typed by hand, then with OSPF, a protocol by which routers tell each other the ways. You add a backup way and measure how long each failure hurts.
- **Why:** Who can read a router's table can explain an outage, and also see traffic that was led astray.
- **Valmora asked for:** when a line dies, the branch must find another way by itself, in seconds. And someone must be able to say why a packet went where it did.

## Remember

- Longest prefix, then distance, then cost.
- Connected 0, static 1, OSPF 110.
- Floating route: same block, higher distance, on each router that needs it.
- Port down: at once. Silence: up to 40 seconds.
- A spare must share nothing.
- Exam: CCNA domain 3 (IP routing). Nothing for SecAI+.

## The picture

```text
              head office
              /         \
        cost 10          cost 10
          X               \
        cut                \
     branch 1 ---------- branch 2
              backup [200]

 there: b1 -> b2 -> hq
 back:  hq -> b2 -> b1   (needs routes on hq and b2)
```

## The flow

1. Branch 1 router -> Head office router: Hello, area 0, every 10 s
2. Head office router -> Branch 1 router: Hello, I see you
3. Head office router -> Branch 1 router: I have 10.66.20.0/24
4. Branch 1 router: work out the cheapest way
5. Branch 1 router -> Head office router: packet for 10.66.20.80
6. Branch 1 router: the line is dead
7. Branch 1 router: OSPF route out, backup in
8. Branch 1 router -> Branch 2 router: same packet, other way
9. Branch 2 router -> Branch 1 router: the answer comes back

## Decisions

### Type the ways by hand, or let routers learn them?

- **Options:** Static routes; OSPF; OSPF with a few static routes
- **Chosen:** OSPF, and static routes only as a backup. (given by the bootcamp)
- **Why:** With 40 branches, each change by hand touches many routers, at the worst moment.
- **Cost:** Routers now believe their neighbours. You must guard who may be one.
- **Decide differently when:** One site with one way out. A single default route never goes wrong.
- **Rule:** Write down what never changes. Let a protocol carry what does.

### Which line is preferred, and which is the backup?

- **Options:** The direct line, then through a neighbour branch; Two lines from two providers
- **Chosen:** Suggested: direct line first. Branches 1 and 2 are each other's backup. Branch 3 needs its own answer. (you will decide this)
- **Why:** The lab can show this with one extra cable.
- **Cost:** Branch 2's line must carry two branches on a bad day.
- **Decide differently when:** The branch is important enough to pay for a second provider.
- **Rule:** A backup counts only if it shares nothing with the thing it replaces.

### Two ways cost the same. Is that good?

- **Options:** Equal costs: OSPF uses both; Different costs: one works, one waits
- **Chosen:** Suggested: different costs. (you will decide this)
- **Why:** You know where a packet goes, and one firewall sees both directions.
- **Cost:** You pay for a line that mostly waits.
- **Decide differently when:** You need the speed of both.
- **Rule:** Share the load for speed. Choose one way for clarity.

### One area, or one per branch?

- **Options:** One area for all; Area 0 between sites, one area per branch
- **Chosen:** Suggested: an area per branch, if head office shall see one line per branch. (you will decide this)
- **Why:** The step asks for a single area **and** for summaries. By FRRouting's manual, `area range` works only on a router between two areas.
- **Cost:** More to explain.
- **Decide differently when:** No wish for summaries. One area is simpler, and it is what CCNA asks for.
- **Rule:** Summarise where two groups meet, not inside one.

### How fast must a failure be noticed?

- **Options:** The defaults: 10 and 40 seconds; Shorter timers; A separate fast check (BFD)
- **Chosen:** Suggested: start with the defaults, measure, then shorten on both ends. (you will decide this)
- **Why:** The goal is "a few seconds". With a silent failure the defaults need up to 40.
- **Cost:** Very short timers see a failure where there is only a hiccup.
- **Decide differently when:** People wouldn't notice a minute.
- **Rule:** First count how long you may be blind, then set the timer.

### Who may speak the routing protocol?

- **Options:** Every port; Only lines between routers
- **Chosen:** Ports with desktops are passive. Suggested: also a shared key between routers. (given by the bootcamp)
- **Why:** A strange device that becomes a neighbour can announce a more exact way and pull traffic to itself.
- **Cost:** One more line per port.
- **Decide differently when:** Never on a port where people plug things in.
- **Rule:** Take directions only from those you chose to ask.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Every site pings every other site | Ways exist in both directions | A way there, and none back |
| Cut branch 1's line during a ping, count what is lost | The backup takes over | The backup was only typed on one side |
| Stop the first head office router during a ping to a branch | The second gateway really helps | It answers, but has no line to any branch |
| Listen on a staff port: no Hello is seen | Desktops can't join OSPF | A forgotten passive line |
| An alarm when a neighbour appears or disappears | Someone sees a strange router or a dead line | The backup works, and nobody repairs the first line |

## Recipe for another business

1. Draw the sites and the lines, with one price per line.
2. For each site: which way first, which way second, and what do they share?
3. Plan the way back as well.
4. Let only chosen neighbours announce ways.
5. Cut each line on purpose and count the seconds.
6. Raise an alarm when the backup is in use.

## Say it in 30 seconds

Every site has a preferred road to head office and a second one. The routers tell each other when a road is closed and change over by themselves. We cut each line on purpose and count the seconds. So we know that it works before the bad day, not after it.

_Made by build.py from content/step_05.py. Change the content file, not this page._
