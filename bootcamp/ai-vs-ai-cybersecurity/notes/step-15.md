# Step 15: Recon and vulnerability management

Find everything an outsider can reach, decide which hole to close first, close it, and look again to prove it.

- **What:** You map the lab bank from outside, rank what you find, fix one hole and prove the fix. You also build Raider, a practice attacker on a short leash.
- **Why:** Many break-ins use a known hole with a known fix. The hard part is choosing the right one first.
- **Valmora asked for:** "What are we exposed to, and what are we fixing first?" The board wants an answer that is true today, not a report from last year.

## Remember

- CVE: which hole. CVSS: how bad. EPSS: how likely soon. KEV: already used.
- Reach, proven use, loss, forecast, score. In this order.
- Can't patch today? Take it off the street today.
- Same scan again, or it isn't closed.
- Powerful agent: goal by a person, one gate, short tool list, limits, log, stop.
- Exam: SecAI+ domain 3 (AI-assisted security) and PCCD-F Paper S, domains 2 and 3. Not in CCNA.

## The picture

```text
        how bad? CVSS      already used? KEV
                 \            /
                  [ one hole ]
                 /            \
     likely soon? EPSS    reachable, and what is lost? YOUR MAP

 look -> group -> rank -> cut reach -> patch -> look again
   ^                                               |
   +----------- every week, every change ----------+
```

## The flow

1. Analyst -> Scanner: scan this network
2. Scanner -> Service: is this door open?
3. Service -> Scanner: yes: product, version
4. Scanner -> Analyst: a big file of results
5. Analyst -> Service owner: number 1, with reason
6. Service owner -> Analyst: patched
7. Analyst -> Scanner: the same scan again
8. Scanner -> Service: is it still there?
9. Service -> Scanner: new version
10. Scanner -> Analyst: finding is gone

## Decisions

### Which hole do you close first when score and risk disagree?

- **Options:** The highest CVSS score; Reach first, then proven use, then loss, then score
- **Chosen:** Suggested: reach and proven use first. The score only breaks ties. (you will decide this)
- **Why:** A medium hole on the internet can be used tonight. A critical one that nobody reaches can't. CISA's rules for US agencies (June 2026) also start from exposure and KEV.
- **Cost:** You need a true asset list.
- **Decide differently when:** Reach and loss are the same.
- **Rule:** The score describes the hole. Your map describes the danger.

### Patch now, or first make the hole unreachable?

- **Options:** Wait for the patch window; Patch at once, without a test; Cut the reach today, patch after a test
- **Chosen:** Suggested: cut the reach today, patch in the next tested window. (you will decide this)
- **Why:** Closing a door takes minutes. A core banking patch needs a test.
- **Cost:** Something may stop working for a while.
- **Decide differently when:** The service must stay public. Then patch fast.
- **Rule:** If you can't repair it today, take it off the street today.

### What must exist before anybody proves a hole by attacking it?

- **Options:** A finding in the scanner; A written plan, approved by a person
- **Chosen:** A written plan: target, weakness, tool, what counts as proof, where to stop. (given by the bootcamp)
- **Why:** It separates a test from a crime.
- **Cost:** Slower than typing a command.
- **Decide differently when:** You don't need proof. Most findings you just patch.
- **Rule:** First permission and a stopping point, then the test.

### How much freedom does an autonomous AI get?

- **Options:** A person approves each command; A person approves goal and plan, controls do the rest; Full freedom
- **Chosen:** Goal and plan by a person. Then a tool list, limits for steps and time, a log and a stop switch. (given by the bootcamp)
- **Why:** Nobody reads hundreds of commands with care. Limits hold at any speed.
- **Cost:** The controls must be built and tested first.
- **Decide differently when:** Mistakes can't be undone, as in a live bank. Then approve each step.
- **Rule:** Approve the goal, limit the hands, keep the stop button.

### Where do you check that a command is allowed?

- **Options:** In the instructions to the model; In each tool; In one function that starts every tool
- **Chosen:** One function. If the check says no, asks, or crashes, nothing starts. (given by the bootcamp)
- **Why:** The guard in Claude Code doesn't see the commands that Raider's own code starts.
- **Cost:** If it breaks, the work stops.
- **Decide differently when:** Never drop it. Add a sealed network, because one check can fail.
- **Rule:** One door for all actions, and a broken lock means closed.

### When is a finding closed?

- **Options:** When the ticket says so; When the same check no longer finds it
- **Chosen:** After a second scan, a test that stays, and a rule that reports the next attempt. (given by the bootcamp)
- **Why:** An old backup or a new server can bring the hole back.
- **Cost:** More work for each finding.
- **Decide differently when:** The business accepts the risk, with a name, a reason and a date.
- **Rule:** "Done" is a claim. The same check, now quiet, is the proof.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| The approved check works before the patch and fails after it | The patch closes this hole | The wrong server was patched |
| The second scan no longer shows the finding | The running program is new | Installed, but never restarted |
| Repeat the attempt: the rule fires | You would notice it | A rule that never matches |
| Raider gets a public address, a half-allowed network, a set-up site such as github.com, an unknown tool and a broken guard: nothing starts | The limits hold | A check that allows when it crashes |
| Use Raider's stop switch during a scan | No tool still runs inside Kali, and Raider won't start until you clear it | A stop that ends Raider but not its scan |
| After the drill the patch is back, and its test passes | The lab is safe again | The weak version stays on |
| Open doors minus approved doors is empty | No surprise service | A test database on the web server |

## Recipe for another business

1. List what exists, who owns it, and who can reach it.
2. Remove what nobody needs.
3. Group the findings by service and cause.
4. Rank: reach, proven use, loss, forecast, score.
5. Cut the reach today, patch after a test.
6. Run the same check again. Add a test and a rule.

## Say it in 30 seconds

We keep a current list of every door that strangers can reach. When a weakness appears, we ask: can they get to it, are attackers already using it, and what would we lose? That decides the order, not only the score. After each repair we run the same check again. So the board can hear today what is open and what is proven closed.

_Made by build.py from content/step_15.py. Change the content file, not this page._
