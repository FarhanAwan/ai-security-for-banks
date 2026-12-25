# Step 07: AI and the network as code

Stop typing into routers. Describe the network as data, let a program write the configuration, let a second program check it, and let a person say yes.

- **What:** You build a release line for the network: data in NetBox, generated files, a check with Batfish, your approval, and an apply script that puts the old version back if something fails. Branch 4 goes through it first.
- **Why:** An AI writes a network change in seconds. A wrong one cuts off a branch, or opens a door to the ATMs, just as fast.
- **Valmora asked for:** "We made 300 changes by hand last year and can't say who made half of them." The client wants each change recorded, checked, approved and easy to undo.

## Remember

- Data, files, check, person, one router, look, next.
- "Never" means: the list of arriving packets is empty.
- Always ask the opposite question too.
- Roll back the router **and** the data.
- Drift: ask who, before you overwrite.
- Exam: CCNA domain 5 (AI, and network operations and management), SecAI+ domains 3 and 4.

## The picture

```text
 NetBox --> generator --> files --> Batfish --> YOU --> apply --> router
   ^                                   |                  |          |
   |                              fail: stop        fail: old file   |
   |                                                                 |
   +------------------- drift check: same as the plan? --------------+
```

## The flow

1. Script -> NetBox: add branch 4, status "planned"
2. Script -> NetBox: read all sites and interfaces
3. NetBox -> Script: JSON
4. Script: write the files
5. Script: ask Batfish
6. Script -> You: pull request: change and report
7. You -> Lab routers: approved: apply to one router
8. Lab routers -> You: neighbours and ping: OK?
9. Lab routers -> You: next day: any drift?

## Decisions

### Which questions stop a change, and which only warn?

- **Options:** Each finding stops it; Stop for safety and lost service, warn for tidiness; Only warn
- **Chosen:** You decide before asking the AI. Suggested: stop if a forbidden way opens or a needed way closes. Warn for a rule that is never used. (given by the bootcamp)
- **Why:** If everything stops, people go around the check.
- **Cost:** Someone must read the warnings.
- **Decide differently when:** A warning caused a real fault. Then it becomes a stop.
- **Rule:** Block what you would wake someone for. List the rest.

### NetBox and a router disagree. Which one is right?

- **Options:** The router: it works; NetBox: it is the plan; Whichever is newer
- **Chosen:** NetBox. A change by hand is treated as a fault. (given by the bootcamp)
- **Why:** With two truths, each repair can undo the other.
- **Cost:** Wrong data makes wrong routers. Review data too.
- **Decide differently when:** On the first day. Then the existing network fills the record once.
- **Rule:** One place decides. All others are copies.

### What may the AI do on this line?

- **Options:** Read only; Read and propose; Read, propose and apply
- **Chosen:** Read and propose. The check proves, a person decides. (given by the bootcamp)
- **Why:** Writing is slow for people and easy to check. For a decision, somebody must answer.
- **Cost:** At night a change waits.
- **Decide differently when:** One small, repeated kind of change went well many times and rolls back. Allow that kind, by name.
- **Rule:** Give the machine the pen, not the signature.

### Does the check read what you will really load?

- **Options:** Trust the translation; Check the file that is loaded; Check the translation, then test the real network too
- **Chosen:** Suggested: the third. Batfish checks IOS files, but the routers run FRRouting, and Linux runs the access lists (rules for packets). (you will decide this)
- **Why:** If the two forms differ, the check passes for a network that doesn't exist.
- **Cost:** `tests/zones.sh` must also run after each apply.
- **Decide differently when:** The tool reads your real format. Batfish lists FRRouting as supported, but the lab's script is made for IOS.
- **Rule:** Test the thing that you ship, not its twin.

### Who approves, if one person does everything?

- **Options:** Nobody; The author, later and with a list; A second person
- **Chosen:** Suggested: in the lab, you, later, with a written list. In a bank, a second person. (you will decide this)
- **Why:** Authors read what they meant, not what is written. GitHub doesn't let them approve their own pull request, so in the lab your merge is the yes.
- **Cost:** Waiting time.
- **Decide differently when:** An emergency. Act, and review the next morning.
- **Rule:** The person who writes a change is its worst reader.

### How many devices get a change at once?

- **Options:** All; One by one, with a check after each
- **Chosen:** One by one, and stop at the first failure. (given by the bootcamp)
- **Why:** A mistake then hurts one site, not all of them.
- **Cost:** For a while old and new must work side by side.
- **Decide differently when:** 400 devices: one, then five, then groups.
- **Rule:** Make the first step small enough to fail.

### An emergency was repaired by hand. What now?

- **Options:** Leave it; Bring it into the source on the same day; Forbid hand changes completely
- **Chosen:** Suggested: allow it with a sealed login and an alarm, and put it into NetBox within a day. (you will decide this)
- **Why:** Otherwise the next release silently removes the repair.
- **Cost:** The drift check must run every day.
- **Decide differently when:** It happens often. Then the normal way is too slow: repair that.
- **Rule:** Repair first, but the record must catch up.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Compare generated files with the working ones | The data is complete | Settings that existed only in somebody's head |
| Propose "let guests print" on the file server | The check stops a friendly-sounding hole | An intent that was written but never tested |
| Apply a broken change | The old version comes back alone | A rollback that nobody ever tried |
| Rename one router's file to `.conf`, run the check | A missing router is noticed | A green report about half the network |
| Change one line by hand, run the drift check | Drift is seen | A network that slowly leaves its plan |
| Try to change NetBox with the agent's token | It is refused | "Read-only" that is only a promise |

## Recipe for another business

1. Choose the one place that is right.
2. Generate, never edit the result.
3. Write three sentences that must always be true, and make them checks.
4. Show difference, reason and report on one page.
5. Let a person decide, and change one thing first.
6. Test the way back before you need it.
7. Compare plan and reality daily.

## Say it in 30 seconds

We don't type into routers any more. One database says how the network should look. A program writes the router files from it, and a second program checks rules such as "guests never reach the ATMs". Then a person approves, the change goes to one router at a time, and it goes back by itself if the router gets sick.

_Made by build.py from content/step_07.py. Change the content file, not this page._
