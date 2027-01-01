# Extra 5: Attacks on models

A trained model is a thing of value that answers strangers. Learn how it can be copied, questioned or secretly changed, how you notice it, and which control helps.

- **What:** This page adds the attacks on the **model itself**: theft, inversion, membership inference, backdoors and more. And the public catalogues where you look them up. The bootcamp's steps skip them; its book now teaches them.
- **Why:** Steps 24 to 27 protect the support worker. But a bank also has models that give a number, such as a credit score.
- **Valmora asked for:** to say from the traces in a log which attack this is, and to suggest a control that fits.

## Remember

- Three things to attack: weights, examples, behaviour.
- Theft: a copy. Inversion: what was in it. Membership: who was in it.
- All answers right, far too many: think of theft.
- Differential privacy protects people, not the model.
- Training on top doesn't wash the bottom.
- ATLAS: attacks. OWASP: weaknesses. MIT: all risks.
- Exam: SecAI+ 2.1 (threat-modeling resources) and 2.6 (evidence of an attack and compensating controls), domain 2.

## The picture

```text
 callers --- theft, inversion, membership, overload
    |
    v
 [ GATE ]  limit, short answer, alert
    |
    v
 ( MODEL ) ---- answer changed on the way ----> sign it
    ^
    |
 [ MODEL STORE ]  maker, hash, tests
    ^         ^          ^
 training   feedback   base model
 poisoning  skewing    backdoor, Trojan
```

## The flow

1. Partner's program -> Score gate: one loan request
2. Score gate -> Credit model: checked fields only
3. Credit model -> Score gate: score 663.4172
4. Score gate -> Partner's program: decision and main reason
5. Partner's program -> Score gate: question 201 of today
6. Score gate -> Partner's program: 429: limit reached
7. Score gate: alert to Sentinel
8. Score gate: key off, log kept

## Decisions

### How much does the model tell a caller?

- **Options:** The exact score; A decision only; A decision and the main reason
- **Chosen:** Suggested: decision and main reason outside, exact score in the log. (you will decide this)
- **Why:** Digits help a copier. A reason helps the customer (Extra 6).
- **Cost:** Partners can't do their own fine sorting.
- **Decide differently when:** The caller is your own risk team.
- **Rule:** Give the answer that the task needs, not the one the model has.

### Where do you set the limit on questions?

- **Options:** One limit for all; Per partner, a little above a busy day; No limit, only a chart
- **Chosen:** Suggested: per partner, with an alert. (you will decide this)
- **Why:** What is normal for a big shop is absurd for a small one.
- **Cost:** Someone must raise limits before a sales day.
- **Decide differently when:** Answers are public anyway.
- **Rule:** A limit without an alert only teaches the thief patience.

### When is differential privacy worth it?

- **Options:** Always; When results about people leave the team; Never, we remove the names
- **Chosen:** Suggested: for published statistics and models trained on sensitive groups. (you will decide this)
- **Why:** Without names, a rare combination still points to one person.
- **Cost:** Less exact, most of all for small groups.
- **Decide differently when:** You must be exact for one customer, such as a balance.
- **Rule:** Noise is for facts about a crowd, never for facts about an account.

### May we build on a free base model?

- **Options:** Yes, our own training cleans it; Only from a named maker, tested, with a fixed version; Never
- **Chosen:** Suggested: the second. Test before and after your own training. (you will decide this)
- **Why:** Some backdoors are made to survive fine-tuning, writes NIST.
- **Cost:** Days of testing, and some risk stays.
- **Decide differently when:** It decides about money alone. Then prefer a small model of your own.
- **Rule:** Training on top doesn't wash the bottom.

### May the model learn from daily feedback by itself?

- **Options:** Yes, at once; Collect, check, then train; Never train again
- **Chosen:** Suggested: the second. Compare new and old before the change. (you will decide this)
- **Why:** Whoever sends feedback could move the model.
- **Cost:** It adapts more slowly.
- **Decide differently when:** The harm is small, such as sorting help pages.
- **Rule:** Learning is a change to production. Give it a release.

### Which catalogue do you open first?

- **Options:** ATLAS; OWASP lists; MIT repository
- **Chosen:** Suggested: attack story: ATLAS. Review of a system: OWASP. Risk workshop: MIT. (you will decide this)
- **Why:** How do they attack, what is weak, what can go wrong: three questions.
- **Cost:** Three sources to keep up with.
- **Decide differently when:** The client already uses one.
- **Rule:** Choose the list by the question, not by its fame.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Ask one time more than the limit | The gate refuses **and** an alert arrives | A limit that nobody hears |
| Look for the exact score in answer, error text and page source | Only the decision leaves | A debug field with four decimals |
| Change one byte in the model file | It isn't loaded | A hash stored beside the file |
| Train with one invented record that stands out, then look for signs of it | How much it remembers about one person | A model that learned customers by heart |
| Send 100 false feedback lines | They wait for a check | A model that trains itself at night |

## Recipe for another business

1. List your models: owner, training data, who may ask, what comes back.
2. For each: can it be copied, questioned about people, changed?
3. Cut the answer to what the task needs.
4. Set a limit per caller, with an alert.
5. Write down origin, hash and tests of data and base model.
6. Name each blind spot, and who accepts it.

## Say it in 30 seconds

Our credit model answers partners all day. If someone asks it thousands of times, they can build a copy, or learn something about our customers. So it gives short answers, each partner has a daily limit, and unusual asking wakes a person.

_Made by build.py from content/step_41.py. Change the content file, not this page._
