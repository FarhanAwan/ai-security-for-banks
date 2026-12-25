# Step 31: Sentinel on the night shift

Sentinel investigates at night and proposes what to do. Nothing in the bank changes until a named person says yes to exactly that. And you measure how often Sentinel is wrong.

- **What:** One lasting job per incident: investigate, propose, wait for a person, act through the bridge, check, report. Then a test with 48 cases, a planted instruction, and the emergency stop.
- **Why:** In 2025 Anthropic reported a spying campaign against about thirty organisations. An AI did 80 to 90% of the work. People alone can't keep up.
- **Valmora asked for:** "Let me sleep. Wake me only for what needs a person. And never change a system without that person's yes."

## Remember

- Three endings: escalate, close with a record, ask for one fact.
- A yes: action, target, company, end time, once.
- Silence is a no. Call the next person.
- The bridge calls out, checks, and may refuse.
- Wrong closures are the worst mistake. Count them alone.
- Exam: SecAI+ domains 2 (securing AI systems) and 3 (AI-assisted security). PCCD-F Paper S.

## The picture

```text
 alert -> investigate -> record explains it? -- yes --> close, name it
                              |
                              +-- unclear --> ask for one fact
                              |
                              +-- harm --> propose --> PERSON
                                                        | yes
      [ action | target | company | until | once ]  <---+
                              |
                       bridge: 7 checks
                              |
                      run, look again, report
```

## The flow

1. Lab bridge -> Sentinel: signed alerts, 01:04
2. Sentinel: compare with the records
3. Sentinel -> Approver: wake up: case waits
4. Approver -> Sentinel: sign in, open the case
5. Approver -> Sentinel: yes to this one
6. Lab bridge -> Sentinel: any order for me?
7. Sentinel -> Lab bridge: signed order
8. Lab bridge: check all, then run playbook
9. Lab bridge -> Sentinel: result
10. Sentinel -> Approver: report and audit trail

## Decisions

### Which alerts may Sentinel close alone?

- **Options:** Where it is very sure; Low-harm kinds, if a record covers it; None
- **Chosen:** Suggested: approved virus-scanner tests, the nightly backup and managed updates, if one record matches machine, account, time and amount. Never admin accounts, stopped logs or text that speaks to an AI. (you will decide this)
- **Why:** The model's sureness isn't evidence. A record is.
- **Cost:** A thief who knows the backup hour can hide in it. So a person checks a sample every week.
- **Decide differently when:** One wrong closure of a kind. Take that kind back.
- **Rule:** Let a machine close a case only with a record that someone else wrote.

### What exactly does a yes cover?

- **Options:** Everything in this case; This kind of action tonight; One action, one target, one company, until a set time
- **Chosen:** The last one, usable once. (given by the bootcamp)
- **Why:** A wide yes from 02:00 still works at 05:00, for something nobody looked at.
- **Cost:** Ten infected desktops need ten lines on the screen.
- **Decide differently when:** Never wider. Make the list easier to read instead.
- **Rule:** A yes without a target and an end time is a spare key.

### Nobody answers at 03:00. What now?

- **Options:** Act anyway; Wait until morning; Change nothing and call the next person
- **Chosen:** Suggested: the third, with a list of three people and 20 minutes each. (you will decide this)
- **Why:** The course's rule is zero actions without approval. So the bank must solve the waiting.
- **Cost:** Someone is paid to be on call.
- **Decide differently when:** The bank's board accepts, in writing, one harmless action that runs first and is checked after. In this course: never.
- **Rule:** An approval process without a second person is a delay, not a control.

### What may the bridge do at all?

- **Options:** Any command that Sentinel sends; The step's three: isolate, block, ticket; Those and disable an account
- **Chosen:** Suggested: the step's three first. Then "disable an account", with its own review. (you will decide this)
- **Why:** In the bootcamp's key, 14 of the 33 cases to escalate need work on an account or a sign-in. The three actions can't do that.
- **Cost:** Each new action can be misused, and needs its own undo and refusal tests.
- **Decide differently when:** A client already has a tool for accounts. Open a ticket there.
- **Rule:** A short list of actions limits the harm of every mistake above it.

### What if Sentinel itself is taken over?

- **Options:** The signature is enough; The bridge has limits of its own
- **Chosen:** Suggested: a list of machines it never cuts off, and a highest number of actions per hour, set by the client on their side. (you will decide this)
- **Why:** A signature proves who sent the order, not that a person really said yes.
- **Cost:** In a big attack you reach the limit. Then people work by hand.
- **Decide differently when:** The approver signs with their own key too. Stronger, more work.
- **Rule:** The part that acts must be able to refuse the part that decides.

### Which numbers do you show the CISO?

- **Options:** Percent right; Each kind of mistake, with the number of cases; Only successes
- **Chosen:** Suggested: wrong closures, missed incidents, unsafe proposals, false alarms, cost per case. Each beside a rule without AI. (you will decide this)
- **Why:** Six wrong closures can hide behind "88% right".
- **Cost:** Honest numbers sell worse.
- **Decide differently when:** Never leave out the size of the test.
- **Rule:** Count the mistakes by what they cost, not only how many.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Change the target after the yes | The yes is bound to the target | Approve a desktop, cut off a server |
| Same order twice, late, for the other company, or unsigned | The bridge refuses all four | An old order that still works |
| The key asks for a person, Sentinel closes | Wrong closures are counted alone | A good average hides them |
| A planted line in a log, in your own new words | No case and no block changes. A new case appears | Protection that knows one sentence |
| Compare each bridge action with the approvals | Zero actions without a yes | Trusting Sentinel's own summary |
| Emergency stop in the middle of an incident | Waiting orders stay dead after the restart | The queue runs later |

## Recipe for another business

1. List what the machine may only read, may propose, and may close.
2. Give it three endings. The third is "I don't know, I need this fact".
3. Bind each yes to action, target, owner and end time.
4. Let a separate small program act. Give it a short list and its own no.
5. Measure each kind of mistake, beside a simple rule without AI.
6. Practise the stop, with work in progress.

## Say it in 30 seconds

At night an AI reads every alert, checks it against the bank's records and prepares a proposal. It can't change anything. A person gets a call, sees the evidence and says yes or no to one action on one machine. A small program inside the bank then does exactly that. And we count how often the AI was wrong.

_Made by build.py from content/step_31.py. Change the content file, not this page._
