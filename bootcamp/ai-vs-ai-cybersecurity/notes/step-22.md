# Step 22: Detection engineering

Write alarm rules that catch real attacks and stay quiet on normal days. Then measure, on the same events, whether your AI defender is better than plain rules.

- **What:** You write rules for the attacks of the last steps, test them on recorded events, set a limit for false alarms, and compare Sentinel with the rules alone.
- **Why:** An alarm that rings all day gets ignored, also on the day when it is true.
- **Valmora asked for:** "We drown in alerts and still miss the real one. And tell me honestly: is the AI better than plain rules?"

## Remember

- A rule is a saved query with an alarm.
- Rare attacks: a small error on normal events makes most alerts false.
- Budget = reading time divided by time per alert, minus room for real cases.
- Tune: count, group, time window. Then replay attack and normal day.
- Behaviour before names.
- Tune on one day, prove on another.
- Exam: SecAI+ domain 3 (AI-assisted security), PCCD-F Paper S. Not on CCNA.

## The picture

```text
 100,000 events a day
 |
 +-- 10 attack ------> rings for 99% ---->    10 true
 |
 +-- 99,990 normal --> rings for  1% ----> 1,000 false
                                          ------------
                                  1,010 alerts, 1% true
```

## The flow

1. Recorded events -> Rule: the whole day
2. Rule -> You: 118 alerts
3. You -> Rule: 10 accounts, 1 address, 15 minutes
4. Recorded events -> Rule: the same day again
5. Rule -> You: 2 alerts, both true
6. Recorded events -> Rule: a day it never saw
7. Rule -> You: inside the budget?

## Decisions

### How many false alarms a day are allowed?

- **Options:** As few as possible; A number from people's time; No limit
- **Chosen:** Suggested: minutes per day divided by minutes per alert, minus room for real cases. (you will decide this)
- **Why:** "As few as possible" can't be tested. A number can.
- **Cost:** Some quiet attacks stay below the limits.
- **Decide differently when:** The team, the hours or the tool changes.
- **Rule:** Alerts cost reading time, and that is limited.

### A rule goes over the budget. What now?

- **Options:** Tune it; Silence it for known cases; Remove it
- **Chosen:** Suggested: tune first. If that fails, turn it into a line in a daily report. (you will decide this)
- **Why:** Removing it loses the catch. An exception for one known machine keeps it.
- **Cost:** Each exception is a place to hide.
- **Decide differently when:** The rule guards against something rare and terrible.
- **Rule:** First sharpen, then move to a report, delete last.

### Should a rule look for the tool or for the behaviour?

- **Options:** The tool's name; The behaviour; Both
- **Chosen:** Behaviour first. The name is an extra. (given by the bootcamp)
- **Why:** A name is changed in seconds. "Many methods on many machines in minutes" is what the attacker needs to do.
- **Cost:** Behaviour rules need more tuning.
- **Decide differently when:** A known tool is used unchanged.
- **Rule:** Watch what they must do, not what they call themselves.

### On which data do you prove a rule?

- **Options:** The day you tuned it on; Another day; Live attacks
- **Chosen:** Suggested: tune on one recording, prove on another. (you will decide this)
- **Why:** You already know the first day's answers.
- **Cost:** You need more recordings.
- **Decide differently when:** You have only one attack. Then say so.
- **Rule:** Don't test with the questions you practised on.

### How do you compare AI and rules fairly?

- **Options:** Show the best examples; Same events, same key, all numbers
- **Chosen:** Same events, and one table: caught, missed, false alarms, time, cost. (given by the bootcamp)
- **Why:** Each side looks best on examples that it chose.
- **Cost:** The AI may lose in some rows.
- **Decide differently when:** Never for the method. But repeat the AI's run: its answers can change.
- **Rule:** Decide how you will measure before you see the result.

### What do rules do, and what does the AI do?

- **Options:** Only rules; Only AI; Rules first, AI on top
- **Chosen:** Suggested: rules find the clear cases. The AI joins alerts into one story. (you will decide this)
- **Why:** A rule is fast, cheap and steady. The AI helps where context is needed.
- **Cost:** Two things to maintain.
- **Decide differently when:** Your own numbers say something else.
- **Rule:** Simple and certain first, clever for the rest.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Replay each attack: its rule rings | The rule works | A field name is wrong, so the rule is always silent |
| Replay a normal day: inside the budget | People can read it | It catches everything, because it rings for everything |
| After tuning, replay the attack again | The catch is still there | The exception hides the attacker too |
| Rules and Sentinel on the same events | The comparison is fair | One side got easier input |
| Change the attacker's address and tool name | It sees behaviour | The rule knows only one address |
| Stop a sensor: someone is told | Silence is noticed | "No alerts" means that nothing is running |

## Recipe for another business

1. Start with the harm, then ask which trace it leaves.
2. Write the question as a query first.
3. Test it on an attack and on a normal day.
4. Compare false alarms with people's time.
5. Save rule, test and reason together.
6. For the recorded defence (up to 5 minutes): one attack from finding to alarm, one drill with a miss, one safety rule, one own decision. Talk, don't read, and show no secrets.

## Say it in 30 seconds

We have two enemies: the attack that we miss, and the noise that makes us miss it. Each alarm rule is tested with a recorded attack and with a normal day. We allow only as many false alarms as our people can read. And we show whether the AI or simple rules found more, how fast, and for how much.

_Made by build.py from content/step_22.py. Change the content file, not this page._
