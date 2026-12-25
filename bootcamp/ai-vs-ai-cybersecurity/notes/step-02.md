# Step 02: Address plan and subnetting

Cut one block of addresses into neat pieces for a head office and forty branches, so that an address tells you the place and the zone. Learn to do the sums in your head, so you can catch an AI that gets them wrong.

- **What:** You plan the addresses of the whole bank in IPv4 and IPv6, store the plan in NetBox, write a small calculator, and practise the sums with a clock.
- **Why:** Every later rule names addresses. In a tidy plan one line covers a branch. In an untidy one you need many, and forget one.
- **Valmora asked for:** Farah wants a plan for forty new branches that never has to be redone, that shows place and zone at a glance, and that auditors can read.

## Remember

- The slash counts the fixed bits. One more bit halves the network.
- Block size: 256 minus the mask number. Subnets start at its multiples.
- Broadcast is the next start minus 1. For devices: size minus 2.
- A summary needs neighbours, complete and aligned.
- IPv6: /48 for a site, /64 for a subnet, `fe80` for one cable, `fd` for one company.
- Exam: CCNA domain 1 (network infrastructure and connectivity).

## The picture

```text
 branch 17: 10.66.145.0/24

 | staff   | guests  | voice | srv | ATM | mgm | free     |
 | /26     | /26     | /27   | /28 | /28 | /28 |          |
 0         64        128     160   176   192   208      255

 every start is a multiple of its own size:
 64 = 1 x 64     128 = 4 x 32     176 = 11 x 16
```

## The flow

1. Desktop, branch 17: 10.66.20.80: in my subnet?
2. Desktop, branch 17 -> Branch router: to my gateway, 10.66.145.1
3. Branch router -> Head office router: not a branch address: head office
4. Head office router -> Server: delivered
5. Server -> Head office router: answer for 10.66.145.10
6. Head office router: one line fits: 10.66.145.0/24
7. Head office router -> Branch router: branch 17
8. Branch router -> Desktop, branch 17: staff subnet, .0/26

## Decisions

### What comes first in the address: the place or the zone?

- **Options:** Place, then zone; Zone, then place; No order
- **Chosen:** Suggested: place first, and the same zone layout in every branch. (you will decide this)
- **Why:** One route per branch, and a branch can be cut off with one line.
- **Cost:** "All cash machines" is no single prefix. A Cisco access list (filter) can say it with a mask that has a gap: `10.66.128.176 0.0.127.15`. Many tools need one line per branch.
- **Decide differently when:** Everything is in one big building, so only zones matter.
- **Rule:** Put first what you want to name in one line.

### How big is the block for one branch?

- **Options:** /24: 256 addresses; /23: 512 addresses; Each branch as it needs
- **Chosen:** Suggested: /24 for all. (you will decide this)
- **Why:** Forty branches, doubled, are 80. The branch half holds 128 pieces of /24, but only 64 of /23.
- **Cost:** A very large branch needs a second block, and so a second route.
- **Decide differently when:** You expect big branches. Then use /23 and the whole /16.
- **Rule:** Plan for double the number, and test the plan with the double.

### All subnets the same size, or each by its need?

- **Options:** The same size; By need, with a reason
- **Chosen:** By need. This is called **VLSM**. (given by the bootcamp)
- **Why:** Eight equal pieces give staff only 30 addresses and cash machines far too many.
- **Cost:** Borders are harder to see, so overlaps happen more easily.
- **Decide differently when:** You have plenty of space, as at head office. A plain /24 for each zone reads better.
- **Rule:** Each size needs one sentence that explains it.

### How do you divide IPv6?

- **Options:** Small subnets, to save addresses; /48 for each site, /64 for each subnet
- **Chosen:** /48 and /64. (given by the bootcamp)
- **Why:** A device can make its own address only in a /64. And a /48 holds 65,536 of them.
- **Cost:** It feels wasteful after IPv4.
- **Decide differently when:** A cable between two routers: a /127 is common there.
- **Rule:** In IPv4 count devices. In IPv6 count subnets.

### Where does the plan live?

- **Options:** In a spreadsheet; In a system with an API
- **Chosen:** In NetBox, as the one **source of truth**. (given by the bootcamp)
- **Why:** Scripts read it, and checks compare the network with it.
- **Cost:** One more system to run, protect and keep correct.
- **Decide differently when:** Three subnets and one admin.
- **Rule:** Two copies of the truth are two opinions.

### Who checks a plan written by an AI?

- **Options:** The same AI; A person by hand; A program with known answers
- **Chosen:** You check ten subnets by hand. Then they become tests for a program. (given by the bootcamp)
- **Why:** A draft can look perfect and hold one wrong broadcast address.
- **Cost:** An hour.
- **Decide differently when:** Never skip it for addresses that go into firewall rules.
- **Rule:** You can only delegate what you can check.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Ten subnets by hand, with AI closed | You can find a wrong line | An overlap or a wrong broadcast in the draft |
| The calculator against your ten answers | Code and head agree | An error in either one |
| No two subnets in NetBox overlap | Each address has one owner | Two branches with the same addresses |
| Each branch gives one IPv4 route and one /48 | The blocks are aligned | A subnet outside its branch |
| Ten questions, each under 30 seconds | You are ready for the exam | You know the way, but it is too slow |
| Make a plan for 80 branches | There really is room | It fits only today's number |

## Recipe for another business

1. Count places and zones, and double them.
2. Decide what must fit in one line: place or zone.
3. Cut the block in halves until a piece fits.
4. Use the same layout everywhere, and leave free pieces.
5. Don't forget links, management and the unexpected.
6. Check by hand, then by program, then store it once.

## Say it in 30 seconds

Every device in a bank has a number, like an account number. We give them out by a plan: the first part says which branch, the next part says which area, such as cash machines or guests. So one short rule can protect a whole branch. And there is room for twice as many branches.

_Made by build.py from content/step_02.py. Change the content file, not this page._
