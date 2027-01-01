# Step 29: Account takeover and money mules

Notice that strangers sign in as your customers, stop the money before it leaves, and find the accounts that were waiting for it.

- **What:** You give each sign-in a risk score, let risky transfers wait for a person, and write a query that finds the receiving accounts. Then you replay a made-up attack night from the course's file.
- **Why:** Each single sign-in and each single payment looks normal. Only the group looks wrong.
- **Valmora asked for:** "Notice a takeover in minutes, hold the money before it leaves, and find the mule accounts."

## Remember

- Count per account, not per address.
- Weak signs, points, reasons.
- Hold before the point of no return. Silence means no.
- Mules: group by receiver, count different payers.
- First normal days, then the attack, then a new attack.
- Exam: SecAI+ domain 3 (AI-assisted security). Not on CCNA.

## The picture

```text
 many tries --> account --> success, new device
                               |
                        score: 40 + 40 = 80
                               |
 new receiver --> transfer --> HOLD --> person --> release
                               |                  or block
                        receivers of all
                        stolen accounts = mules
```

## The flow

1. Attacker -> Bank app: wrong passwords
2. Bank app -> Risk rules: each sign-in
3. Attacker -> Bank app: 02:19 success
4. Bank app -> Risk rules: new device
5. Risk rules -> Bank app: hold money out
6. Attacker -> Bank app: 03:11 transfer
7. Bank app -> Risk rules: may it go?
8. Risk rules -> Approver: case + reasons
9. Approver -> Risk rules: block

## Decisions

### How long does a new payee wait, and what goes to review?

- **Options:** Every new payee waits a day; By risk; Only a warning
- **Chosen:** Suggested: by risk. A small first payment goes at once, as a daily sum over **all** new receivers. More waits, perhaps a day. New device plus new receiver goes to review. After a new SIM, everything waits (step 28). (you will decide this)
- **Why:** A limit per payment invites many small ones. A limit on the sum doesn't.
- **Cost:** Honest people wait. Write down the daily number you accept.
- **Decide differently when:** Known billers, such as electricity, never wait.
- **Rule:** Say how many honest people a rule may stop, before you switch it on.

### Do you lock an account after many wrong passwords?

- **Options:** Lock it; Slow down and watch the money
- **Chosen:** Suggested: slow down, ask for more proof, hold money out. (you will decide this)
- **Why:** In the file all 250 attacked accounts pass five failures. With a lock, the attacker shuts out 250 customers for free.
- **Cost:** The attacker may go on guessing, slowly.
- **Decide differently when:** Staff and administrator accounts: lock, and call.
- **Rule:** A lock is also a weapon for the person who knocks.

### What if nobody decides about a held payment?

- **Options:** It goes out; It is cancelled; It waits for ever
- **Chosen:** Suggested: cancelled after a fixed time. The money stays and the customer is told. The bootcamp's book adds another way: before the time is over, a second person is called. (you will decide this)
- **Why:** If silence means yes, an attacker needs only a busy night.
- **Cost:** People at night, or angry calls in the morning.
- **Decide differently when:** Salary files: call a named person instead.
- **Rule:** Decide what silence means, and let it mean the harmless thing.

### What does the customer hear?

- **Options:** Nothing; "Technical error"; The truth, in short
- **Chosen:** Suggested: "We are checking this payment for your safety. Your money is still in your account." Call only the number already on file, and not if its SIM is new: then a branch. (you will decide this)
- **Why:** The thief can type a new number into the app, or hold the old one (step 28).
- **Cost:** A thief learns that you noticed. Don't say which rule.
- **Decide differently when:** A suspected mule: ask the compliance team first. In many countries you must not warn them.
- **Rule:** Tell the state of the money, not the rule.

### Freeze a suspected mule account?

- **Options:** Automatically; Pause outgoing money, then a person; Only report it
- **Chosen:** Suggested: pause what goes out, let a person decide the same day, tell the sending bank and compliance. (you will decide this)
- **Why:** Every minute counts, but the owner may be a victim, or a landlord.
- **Cost:** A wrong pause hurts a person who did nothing.
- **Decide differently when:** The account is at another bank. Then you need an agreed contact there, day and night.
- **Rule:** Act fast on the money, slowly on the person.

### One rule, or points with reasons?

- **Options:** One strict rule; Points with reasons; A model without reasons
- **Chosen:** Points with reasons. (given by the bootcamp)
- **Why:** The reviewer must be able to say why, and you must be able to tune.
- **Cost:** Points are guesses until you test them.
- **Decide differently when:** Known fraud accounts: one rule, one match, stop.
- **Rule:** No score without its reasons.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Score `logins-normal.jsonl` first | What honest people cost you | You tune on the attack and annoy everyone |
| Normal transfer passes, risky one waits, a blocked one never leaves | All three ways work | "Blocked" is a label, but the payment job doesn't read it |
| Replay the night: time of the first case, transfers held, mules named | The whole chain | The hold depends on the 15-minute sweep |
| A second and third receiver, without a "payee added" event | The wait looks at the receiver | It looks only at the event |
| A new night made by Raider, your lab attacker | The rules are not learned by heart | They fit one file only |
| Alert rules: many failures plus success, and many payers to one receiver | Mapped to ATT&CK T1110, T1078 and T1657 | Two alerts that nobody connects |

## Recipe for another business

1. Name the moment after which nothing can be taken back. Put the hold before it.
2. List weak signs. Give points and reasons.
3. Run them on normal days first and count who is disturbed.
4. Turn the query around: group by who receives.
5. Decide what each level does and what silence means.
6. Tune, then test on data that you didn't tune on.

## Say it in 30 seconds

Thieves try thousands of keys, each from another place, so no single try looks bad. We count per customer instead. A new phone after many wrong passwords means: look around, but no money leaves until a person has called the customer. And we search for accounts that suddenly get money from many strangers.

_Made by build.py from content/step_29.py. Change the content file, not this page._
