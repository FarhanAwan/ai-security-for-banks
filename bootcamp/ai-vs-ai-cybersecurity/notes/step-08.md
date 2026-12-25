# Step 08: Troubleshoot the whole network

Something is broken and the clock runs. Find the cause with a written method, one question at a time, and explain it so that others can follow.

- **What:** You write your method on one page and practise it. Then your agent hides five faults, and you find and repair them within one hour, without its help. At the end you record a short video, the defence of this milestone.
- **Why:** With a good guide, anyone can build a network. Employers pay the person who can say why it stopped.
- **Valmora asked for:** "Can you repair it alone at 2 a.m.?" Five faults, one hour, and an explanation for each that the bank's own team understands.

## Remember

- Who has it, who doesn't, since when?
- Gateway answers: go up or outward. It doesn't: go down.
- Expectation first, then Enter.
- One change, one test. Undo what didn't help.
- Neighbour missing: greeting. ExStart: MTU.
- CCNA holders may skip steps 1 to 7, if they set up the lab and pass this step.
- Exam: CCNA domains 1 to 5. Not on SecAI+.

## The picture

```text
 desktop ---- gateway ---- line ---- HQ router ---- rule ---- DNS server
                 |
          ping works?
          /          \
       no: here     yes: there
  cable, VLAN,      route, neighbour, MTU,
  address           access list, service
```

## The flow

1. Branch 2 desktop -> You: names don't work, nothing opens
2. You -> Branch 2 desktop: ping the gateway
3. Branch 2 desktop -> You: 3 of 3 answered
4. You -> Branch 2 router: way to the DNS server?
5. Branch 2 router -> You: network not in table
6. You -> Branch 2 router: OSPF neighbours?
7. Branch 2 router -> You: ExStart, not Full
8. You -> Branch 2 router: MTU here, and on the HQ side?
9. Branch 2 router -> You: 1400 here, 9500 there
10. You -> Branch 2 router: set the old MTU
11. Branch 2 router -> Head office router: OSPF: Full
12. Branch 2 desktop -> You: names work again

## Decisions

### Where do you start?

- **Options:** Always at the cable; It depends on the symptom; With the last change
- **Chosen:** You decide before asking the AI. Suggested: "nothing works" from below. "One user, one server" along the path. "One site is slow" on its line: is it full, does it lose packets? (given by the bootcamp)
- **Why:** The symptom already says which half is innocent.
- **Cost:** You need a minute to ask who else has it.
- **Decide differently when:** A change was made minutes ago. Look there first, but prove it.
- **Rule:** Ask what still works. It clears more than what doesn't.

### Bring the service back first, or find the cause first?

- **Options:** Service first; Cause first; Save evidence, then service, then cause
- **Chosen:** Suggested: the third. Two minutes for outputs and logs, then the quickest safe way back. (you will decide this)
- **Why:** A restart can delete the only trace.
- **Cost:** Two more minutes of outage.
- **Decide differently when:** People or money are in danger: service at once.
- **Rule:** Take the photo before you clean the room.

### How many changes at the same time?

- **Options:** All that might help; One
- **Chosen:** Suggested: one. Test. If it didn't help, take it back before the next. (you will decide this)
- **Why:** After three changes you don't know which one helped, or which one did new damage.
- **Cost:** It feels slow.
- **Decide differently when:** Two settings must match on two ends. That counts as one change.
- **Rule:** One change, one test, one line in the log.

### May you compare with the saved files first?

- **Options:** Yes, it is the quickest way; Not in the timed hour; Never
- **Chosen:** Suggested: not in the hour, always at work. After step 7, comparing the routers with Git shows many hidden faults in seconds. (you will decide this)
- **Why:** The hour trains your head. At 2 a.m. the bank wants the quick way.
- **Cost:** The exercise is harder than real life.
- **Decide differently when:** You stand still for 15 minutes. Use it and write that down.
- **Rule:** Practise without the tool, so that you notice when the tool is wrong.

### What may the AI do during a real fault?

- **Options:** Nothing; Read and suggest; Repair alone
- **Chosen:** Suggested: read, and name the evidence for each idea. A person makes each change. (you will decide this)
- **Why:** It reads long outputs quickly. It can also be wrong in a very convincing way.
- **Cost:** You must understand enough to say no.
- **Decide differently when:** A known fault with a tested repair. Let it prepare that one.
- **Rule:** An idea from the AI is a question for the network.

### When is a fault closed?

- **Options:** The user is happy; The first symptom is gone, all tests pass, and the repair is saved
- **Chosen:** The second. (given by the bootcamp)
- **Why:** A repair can break something else. And in this lab, some repairs are gone after a restart.
- **Cost:** Ten minutes, when you want to sleep.
- **Decide differently when:** At night, a tested stopgap is fine, with a note for the morning.
- **Rule:** Fixed means proven, saved and written down.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| All five faults repaired within the hour | Your method is quick enough | Trying commands at random. If you need longer, write the true time |
| `tests/zones.sh`: each allowed and forbidden way | Your repairs opened nothing | "Allow all" as a quick fix |
| OSPF neighbours, services, VPN | The rest still works | A second fault behind the first |
| Restart the lab, test again | The repairs were saved | A setting that lived only in memory |
| Compare routers with `network/generated/` | No leftover from the search | A forgotten test rule |

## Recipe for another business

1. Who has it, who doesn't, since when?
2. Write what you expect, then test the middle.
3. Compare a sick one with a healthy one.
4. Save the evidence before you change anything.
5. One change, one test.
6. Prove it with the first symptom, then run all tests.
7. Symptom, cause, repair, proof: four lines.

## Say it in 30 seconds

When the network breaks, I don't try things. I ask what still works and test in the middle, so half of the possible places are cleared at once. I write down what I expect, change one thing, and prove the repair with the first complaint. The next person can read how I found it.

_Made by build.py from content/step_08.py. Change the content file, not this page._
