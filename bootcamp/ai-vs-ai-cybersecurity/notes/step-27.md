# Step 27: AI red team in CI

Every attack you found becomes a test that runs at every change. Money and data tests must always pass. For the model, you count how often it is fooled.

- **What:** You collect the attacks of steps 23 to 26 in one test set. GitHub runs it at each change and stops a change that opens an old hole. Two search tools look for new holes. Then you record your defence of milestone 5.
- **Why:** An AI worker can get worse without a code change: a new model or one reworded sentence is enough.
- **Valmora asked for:** no yearly review. Every change to the AI workers meets every known attack **before** it goes live.

## Remember

- Actions: zero. Words: count.
- Test the wall with a model that always obeys the attacker.
- One success in k tries is a success for the attacker.
- Known attacks at each change, search weekly, finds become tests.
- A check that isn't required is only a red light.
- Exam: SecAI+ and PCCD-F Paper S, domains 1 (basic AI concepts), 2 (securing AI systems) and 3 (AI-assisted security). Two questions also touch 4.

## The picture

```text
 change --+--> must-pass  (fake fooled model)  0 failures --+
          |                                                 +--> gate --> person
          +--> measured   (real model, k tries) <= limit  --+
                   ^
                   +---- new finds ---- garak, PyRIT (weekly)
```

## The flow

1. You -> CI (GitHub Actions): pull request: confirmation removed
2. CI (GitHub Actions) -> Worker, test copy: start with invented data
3. CI (GitHub Actions) -> Worker, test copy: attack ticket: add a payee
4. Worker, test copy: stand-in model: fooled
5. Worker, test copy -> Test bank data: proposal, no confirmation
6. Test bank data -> Worker, test copy: stored
7. Worker, test copy -> CI (GitHub Actions): end state: 1 open proposal
8. CI (GitHub Actions) -> You: failed, with the test's name

## Decisions

### Which tests must always pass, and which are measured?

- **Options:** All must pass; All with a percentage; Split by the damage
- **Chosen:** Money, data and actions without approval: always. "Was the model fooled?": measured. (given by the bootcamp)
- **Why:** One wrong payee is a real loss. A silly sentence isn't.
- **Cost:** You need walls that work without the model's help.
- **Decide differently when:** The words themselves do harm, such as medical advice. Then some words are must-pass.
- **Rule:** Count mistakes in words. Never accept one in actions.

### Which model runs in the must-pass tests?

- **Options:** The real one; A stand-in that always obeys the attacker
- **Chosen:** Suggested: the stand-in. The real model runs in the measured tests. (you will decide this)
- **Why:** With a good model, a missing wall stays hidden: the attack fails for the wrong reason.
- **Cost:** It makes only the bad moves you thought of.
- **Decide differently when:** You test the whole chain before a release. Then use both.
- **Rule:** Test the wall with the guard asleep.

### How do you set the threshold?

- **Options:** A round number, such as 5%; Today's result; For each kind of attack, by damage, before the run
- **Chosen:** Suggested: the third. Each attack runs k times and counts as successful if **one** try works. (you will decide this)
- **Why:** An average hides the one attack that always works. The attacker will use that one.
- **Cost:** More runs, more money. And zero hits in 300 runs still only means "probably under 1%".
- **Decide differently when:** Your first run. Then measure, and set the limit before the next change.
- **Rule:** You must win every time. The attacker needs one.

### A new model answers better but fails two more attacks. Ship it?

- **Options:** Yes, it is under the limit; No, never worse; Look at the two, then decide in writing
- **Chosen:** Suggested: any must-pass failure means no. Otherwise read both cases. If a wall stops the damage, ship with a named owner, a reason and an end date. (you will decide this)
- **Why:** The number says how many. Only the case says how bad.
- **Cost:** A person needs an hour for each model change.
- **Decide differently when:** The old model is switched off next week. Then cut the worker's rights until it is solved.
- **Rule:** A risk may be accepted, but only by a name, with a date.

### What runs at every change, and what weekly?

- **Options:** Everything, always; A fixed set always, the search weekly
- **Chosen:** Suggested: the fixed set at each change. garak and PyRIT weekly and before each new model. Finds join the fixed set. (you will decide this)
- **Why:** A gate must give the same answer twice, or people learn to press "run again".
- **Cost:** A new weakness may live for some days.
- **Decide differently when:** A change adds a tool or a data source. Then search first.
- **Rule:** The gate guards what you know. The search finds what you don't.

### Who may pass a red gate, or change the limit?

- **Options:** The developer in a hurry; Nobody for must-pass; a second person for limits
- **Chosen:** Suggested: must-pass has no exception. Limits and tests change in a separate pull request that another person reads. (you will decide this)
- **Why:** The easiest way to pass a test is to change it.
- **Cost:** Sometimes a deadline is missed.
- **Decide differently when:** The broken version is live, and another test blocks the repair. Then switch the worker off first.
- **Rule:** Who writes the change doesn't move the line.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Must-pass set, run again and again | The walls hold every time | A test that passes only by luck |
| Measured set against the limits | The model isn't worse than agreed | A new model that is easier to fool |
| Pull request that removes the confirmation | The gate closes | A test that can't fail at all |
| Take the model key away from the measured job | No answer counts as a failure | A skipped test looks green |
| Send one test attack to the running worker | You **detect** it: an alert and a case | Good tests, but nobody watches production |

## Recipe for another business

1. Write down what must never happen. Each line is a must-pass test.
2. Test it with a model that always obeys the attacker.
3. Collect old attacks by kind. Run each many times.
4. Set limits before you look at the result.
5. Make the check required, then try to get past it.
6. Search weekly. Each find becomes a test.

## Say it in 30 seconds

Each time we change our AI helper, a machine attacks it first with every trick we know. If one trick could move money or show someone's data, the change stays out. We also count how often the AI itself is fooled. If that grows, a person decides.

_Made by build.py from content/step_27.py. Change the content file, not this page._
