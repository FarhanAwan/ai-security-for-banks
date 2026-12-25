# Step 12: A worker that wakes

Until now you had to ask Sentinel. From this step an alert wakes it, it files each one once, and it says so when it can't think.

- **What:** You put alerts on a queue, file each one once as a **case** (a record that somebody must look at), group what belongs together every 15 minutes, and let a model explain each case.
- **Why:** Attacks come at night, and fast. A helper that waits for a question sleeps through them.
- **Valmora asked for:** something that reads every alert all night, files what matters, and wakes a person only when it should.

## Remember

- Wake, file once, look across, explain.
- At least once + unique key = harmless repeats.
- No new row, no model call.
- Model down, budget empty, strange answer: tell a person.
- Three retries are four tries.
- Rules live in code. The model can be swapped.
- Exam: SecAI+ domain 3 (AI-assisted security). Not on CCNA.

## The picture

```text
 alert -> front door -> QUEUE -> consumer -> new row? --no--> stop
                          |                     |
                    failed too often           yes
                          v                     v
                  dead-letter queue      WatchDesk: slot? budget?
                          |                |             |
                          v               yes            no
                       PERSON <--fails-- MODEL        wait / PERSON

 every 15 minutes: SWEEP looks across all cases of one company
```

## The flow

1. Front door -> Consumer: queue: alert + envelope
2. Consumer: company checked, case 41 filed
3. Consumer -> WatchDesk: new case 41
4. Front door -> Consumer: queue: the same alert again
5. Consumer: key exists: stop here
6. WatchDesk: slot free? budget left?
7. WatchDesk: asks the AI model
8. WatchDesk: model: no answer
9. WatchDesk -> On call: case 41: not explained, look

## Decisions

### What wakes the worker?

- **Options:** A person who asks; A clock; The event itself, plus a clock
- **Chosen:** The alert, through a queue. A clock adds the sweep. (given by the bootcamp)
- **Why:** The event is fast. The clock sees what spreads over many events, and it runs when nothing arrives.
- **Cost:** Two ways to file, so both must follow the same "once" rule.
- **Decide differently when:** A daily report. A clock alone is enough.
- **Rule:** Events for speed, a clock for patterns and for silence.

### What makes two alerts "the same"?

- **Options:** The number that the sender gives; A hash of the content; The model compares them
- **Chosen:** Suggested: a hash of company, tool and content, made in code. (you will decide this)
- **Why:** The practice file has no alert numbers, only a line number, and a repeated alert has a new one.
- **Cost:** Two real events with exactly the same text count as one. (The practice day has such a pair, for Northwind Test.)
- **Decide differently when:** The sender has a reliable number, such as a payment reference. Use that.
- **Rule:** Decide what "same" means before you promise "once".

### When is the model asked?

- **Options:** For every alert; Once for each new case, inside a limit
- **Chosen:** Once for each new case, with slots and a budget. (given by the bootcamp)
- **Why:** Otherwise an attacker decides your bill: 5,000 repeats, 5,000 calls.
- **Cost:** On a very bad day some cases wait or stay unexplained.
- **Decide differently when:** Few events of high value, such as large payments. Then ask for each one.
- **Rule:** Before the expensive step, remove what is repeated and set a daily limit.

### What happens when the model is down?

- **Options:** Close the case as harmless; Wait quietly; Keep it open and tell a person
- **Chosen:** Tell a person, with the raw alert. (given by the bootcamp)
- **Why:** Silence looks like "all quiet". An attacker may even be the reason for the failure.
- **Cost:** Somebody may be woken for nothing. So wake by severity, and send one message for many cases.
- **Decide differently when:** The task can wait, such as a weekly summary.
- **Rule:** "I don't know" is an answer. Silence is a fault.

### Which model runs Sentinel?

- **Options:** The strongest; The cheapest; The cheapest one that passes your test
- **Chosen:** Suggested: score two or three models on the practice day, then choose. (you will decide this)
- **Why:** You get right answers and cost per thousand alerts side by side.
- **Cost:** An afternoon, and the same test again at each change.
- **Decide differently when:** Alert text may not leave the bank. Then first ask which models may run inside.
- **Rule:** Choose a model with your own test, and keep its name in one line.

### What may it do alone?

- **Options:** Block the attacker; Read, explain and file
- **Chosen:** Read, explain, file. (given by the bootcamp)
- **Why:** Approvals and the safe way back into the lab don't exist yet.
- **Cost:** At night, nothing is stopped automatically.
- **Decide differently when:** From step 31, with a person's yes for each action.
- **Rule:** Give power only after the control for it is built and tested.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Send one alert five times: one case | "Once" holds | Check first, insert later: two consumers both see "not there" |
| Play the practice day twice: nothing new | The key depends on content | The line number or the time of arrival is in the key |
| Stop an investigation halfway: it finishes | Steps are saved | It starts again and writes a second summary |
| The other company sees nothing (step 11's tests) | The queue and the desk respect the wall | The consumer trusts the envelope blindly |
| Give the model a wrong key: a person is told | It fails closed | A caught error marks the case as done |

## Recipe for another business

1. What is one event, and when are two the same?
2. Put a queue between the sender and the work.
3. Let a unique key in the database say "once".
4. Write which patterns need several events. Give them a clock.
5. Ask the model last, inside a limit.
6. Write the ending for: model down, budget empty, message broken.
7. Name the person who is told, and test that it rings.

## Say it in 30 seconds

An alert now wakes Sentinel, day or night. It files each one once, even if it arrives ten times. Every quarter of an hour it looks for patterns. An AI explains each case in plain words, with a daily limit. And if the AI doesn't answer, a person is told. It never assumes that silence means safety.

_Made by build.py from content/step_12.py. Change the content file, not this page._
