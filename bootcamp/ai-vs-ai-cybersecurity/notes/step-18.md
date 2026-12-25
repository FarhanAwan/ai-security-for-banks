# Step 18: Write it up

A test that nobody understands changes nothing. Turn your findings into a report that makes the board decide and the engineer repair.

- **What:** You collect the findings of steps 13 to 17 into one report: a first page for the board, a clear section for each weakness, and a new test for every repair. You also write a letter that tells a stranger about a hole in their system. At the end you record the defence of this milestone.
- **Why:** The client never sees your test. They see the report, and they pay for what it changes.
- **Valmora asked for:** "I must take this to the board and to the regulator. Tell me what matters, what to do first, and what is really repaired."

## Remember

- Severity: the hole. Risk: the business.
- Page one: tested what, matters what, decide what.
- Impact, place, check, repair, evidence, retest, status.
- Closed (tested), open (reason, date), accepted (name).
- Prove the hole, hide the key.
- Someone else's hole: stop, tell the owner or CERT, give time.
- Exam: SecAI+ domain 3 (AI-assisted security). Not on CCNA. PCCD-F Paper S, domains 3 and 4.

## The picture

```text
 finding -> call if urgent -> repair -> same test again
                                             |
                     +-----------------------+-----------+
                     |                       |           |
                  passes                   fails     won't repair
                  CLOSED                   OPEN       ACCEPTED
                  date, file            reason, date  name, end date
```

## The flow

1. You, the tester -> Security lead: call: this can't wait
2. You, the tester -> Engineer: finding, steps, repair
3. Engineer -> You, the tester: "the right is needed"
4. Engineer -> You, the tester: repaired
5. You, the tester: the same test again
6. You, the tester -> Security lead: report, page one first
7. Security lead -> Board: three things to decide
8. Board -> Security lead: yes, yes, and one risk accepted

## Decisions

### What stands first: the highest score, or the greatest damage?

- **Options:** Sorted by CVSS; Sorted by business impact, score beside it
- **Chosen:** Suggested: by business impact. Show the score as well, and one sentence why the order differs. (you will decide this)
- **Why:** The board decides about money and customers, not about numbers.
- **Cost:** Impact is a judgement. Agree on it with the client.
- **Decide differently when:** Attackers already use the hole. Then it goes first anyway.
- **Rule:** Severity belongs to the hole. Risk belongs to the business.

### When does the client hear about a dangerous hole?

- **Options:** In the report; The same day, by phone
- **Chosen:** Suggested: the same day, to the person named before the test. (you will decide this)
- **Why:** A report takes weeks. An attacker doesn't wait for it.
- **Cost:** Work stops, and sometimes it's a false alarm.
- **Decide differently when:** Small findings wait for the report.
- **Rule:** Bad news travels faster than the document.

### How much evidence belongs in a report?

- **Options:** Everything that was recorded; What a repairer needs to see the problem; Only your word
- **Chosen:** Place, time, short steps, cleaned output. No passwords, hashes, tokens or customers. (given by the bootcamp)
- **Why:** Reports are forwarded, printed and lost.
- **Cost:** Cleaning takes time. Black boxes over text can often be removed, so delete the text.
- **Decide differently when:** A court may need the full record. Lock it away separately.
- **Rule:** Prove the hole without handing over the key.

### Who may say "we live with this risk"?

- **Options:** The tester; The engineer; A named person who carries the loss
- **Chosen:** A named person at the bank, with reason and end date. (given by the bootcamp)
- **Why:** An accepted risk without a name is a forgotten one.
- **Cost:** Some people won't sign. Then the money for the repair often appears.
- **Decide differently when:** Law forbids it. Then nobody may accept it.
- **Rule:** Who accepts the risk must also feel the damage.

### When is a finding closed?

- **Options:** The engineer says so; The change is installed; The test that failed now passes
- **Chosen:** After a retest, by someone other than the repairer. (given by the bootcamp)
- **Why:** People test what they meant to repair. You test what was broken.
- **Cost:** A second visit. Put it into the contract from the start.
- **Decide differently when:** No time for it: write "not retested", never "closed".
- **Rule:** "Repaired" is a claim. "Tested again" is a fact.

### How long do you wait before a stranger's hole becomes public?

- **Options:** Not at all; For ever; Until an agreed date
- **Chosen:** Suggested: propose a date, for example 45 days. Move it if the owner is really working on it. (you will decide this)
- **Why:** No date, no hurry. Too early, and customers suffer.
- **Cost:** Patience, and more letters.
- **Decide differently when:** The hole is already under attack: let the CERT decide.
- **Rule:** Give time to repair, not time to forget.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Give page one to someone outside IT for two minutes. What would they do first? | The summary works | Jargon, or no decision |
| An engineer repeats one finding without asking you | Steps are complete | A missing place or version |
| Open every evidence link from a fresh copy of the repository | Evidence is really there | Files that exist only on your laptop |
| Search the report for passwords, hashes and tokens | It leaks nothing | A forgotten screenshot |
| Each finding has a status with date or name | Nothing is left in the air | "In progress" for ever |

## Recipe for another business

1. Ask the owner what would hurt most. Write it down before the test.
2. Call at once if something can't wait.
3. Write each finding as: impact, place, check, repair.
4. Clean the evidence.
5. Test again, then give each finding a status.
6. Write page one last, and end it with a decision.

## Say it in 30 seconds

We tested the bank as an attacker would, with your permission. The report tells you on one page what could hurt you most and what to decide. Your engineers get exact steps. After each repair we test again, so "closed" means that we tried and failed. What stays open has a name and a date beside it.

_Made by build.py from content/step_18.py. Change the content file, not this page._
