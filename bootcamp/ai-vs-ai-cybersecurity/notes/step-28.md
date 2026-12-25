# Step 28: One-time codes done right

Make the bank's code mean "yes, this amount to this payee", so that a code which a customer was tricked into reading out is worth as little as possible.

- **What:** You build a small service for one-time codes (**OTP**, one-time password). Each code belongs to one transfer, lives a few minutes and allows a few tries. After a new SIM card or phone, risky payments wait.
- **Why:** Many banks approve payments with a code. Criminals don't break the code. They get the customer to say it.
- **Valmora asked for:** "A customer of another bank read a code to a 'support agent' and lost their savings. Make our code useless to anyone who gets it by a trick."

## Remember

- A code proves access to a phone, not the will to pay.
- Bind: transfer, payee, amount. Show the same in the text.
- Count, then compare, then spend once.
- Six digits: keyed hash, key outside the database.
- New SIM or phone: pause new payees and large sums.
- Exam: none. The bootcamp maps this step to neither CCNA nor SecAI+.

## The picture

```text
 transfer: id, payee, amount
        |                \
        v                 v
 HMAC(key, + code)     SMS: code, amount, payee
        |                 |
        v                 v
 table: hash,         customer reads it
 tries, expiry           |        |
        ^               yes       NO --> cancel, case
        |                |
        +---- check -----+
```

## The flow

1. Criminal -> Transfer service: send 450,000 to a new payee
2. Transfer service: new SIM or phone?
3. Transfer service -> Customer's phone: code, amount, payee
4. Customer's phone -> Transfer service: NO
5. Transfer service -> Criminal: transfer cancelled
6. Criminal -> Transfer service: old code, other payee
7. Transfer service -> Criminal: refused, one try used

## Decisions

### What exactly does a "yes" approve?

- **Options:** The session; Any transfer within some minutes; This amount to this payee
- **Chosen:** This amount to this payee. (given by the bootcamp)
- **Why:** A code can't move to another payment. In the EU this is law for online payments, called **dynamic linking**: the payer sees amount and payee, and any change kills the code.
- **Cost:** A new code for each change, and longer messages.
- **Decide differently when:** Only reading a balance: a sign-in is enough.
- **Rule:** An approval must name the thing it approves.

### After a new SIM or phone: how long to wait, and what waits?

- **Options:** Block everything for a day; Pause only what a thief needs; Only send a warning
- **Chosen:** Suggested as an example: 24 hours for new payees, raised limits, large payments and changed contact data. Known payees and bills go on. Warn on every other channel at once. (you will decide this)
- **Why:** The real customer needs time to notice that their phone is dead.
- **Cost:** An honest customer can't pay a new landlord today. Count these people.
- **Decide differently when:** They come to a branch with identity papers.
- **Rule:** Pause what can't be undone, keep daily life running.

### Who may end the pause early?

- **Options:** The call centre; The customer, by a code; A branch, with papers and a second employee
- **Chosen:** Suggested: the branch, with two people. (you will decide this)
- **Why:** The criminal will call and ask. A code goes to the phone in doubt.
- **Cost:** Hard for customers abroad. Video can be faked.
- **Decide differently when:** Never by phone alone.
- **Rule:** The way around a control needs the same strength as the control.

### How many tries, how many minutes?

- **Options:** Generous; Tight; By risk
- **Chosen:** Suggested example: 3 tries, 5 minutes, both in a settings file. Count tries per customer too. (you will decide this)
- **Why:** Three tries against a million codes is 1 chance in about 333,000. But a hundred transfers give three hundred tries. NIST allows 10 minutes at most, and says a new code must not reset the counter.
- **Cost:** Slow messages and slow typing lead to calls.
- **Decide differently when:** Customers abroad get messages late: offer the app.
- **Rule:** Limit the person's tries, not only the code's.

### SMS, app or passkey?

- **Options:** SMS for all; Approval in the app, SMS as reserve; Passkeys only
- **Chosen:** Suggested: a passkey to sign in, a screen in the app with amount and payee to pay, SMS only with lower limits. (you will decide this)
- **Why:** NIST says a code that is typed by hand never resists phishing. A passkey does, but by itself it doesn't show the payment.
- **Cost:** Old phones, support, and a safe way to register a new phone.
- **Decide differently when:** Many customers have simple phones. Then SMS with binding and pauses.
- **Rule:** The weakest way in sets the strength, also the reserve way.

### What is stored about a code?

- **Options:** The code; A hash; A keyed hash
- **Chosen:** The bootcamp says only a hash. Better: a keyed hash, with the key outside the database. (given by the bootcamp)
- **Why:** A plain hash of six digits is no secret.
- **Cost:** One more key to guard and change.
- **Decide differently when:** Long random tokens: there a plain hash is enough.
- **Rule:** A hash hides only what can't be guessed.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Right code, other payee or other amount: refused | Binding works | The payee is in the text, but not in the calculation |
| Expired code, and the fourth try: refused | The limits work | A fresh code sets the counter back to zero |
| New payee during and after the pause | The pause starts **and** ends | It never ends, or starts only at the next sign-in |
| Old and new code against the fake support bot | What the old one lets through | See the first gap below |
| Code for another payee; new payee soon after a new SIM | Both alerts fire | A misused code is logged as a typing mistake |
| The right code fifty times at once | Exactly one is accepted | Compare first, count later |

## Recipe for another business

1. Write what the approval approves, in one sentence that a customer understands.
2. Put every part of that sentence into the calculation.
3. Take text and calculation from the same stored record.
4. Set expiry, tries and single use, with the counter first.
5. List the events that make the channel doubtful. Pause what can't be undone.
6. Test the customer who obeys the caller.

## Say it in 30 seconds

When you send money, the bank texts you a code. Criminals call and ask for it. Our message says exactly what the code does: this amount, to this account. It works for nothing else, dies after five minutes, and after a new SIM card big payments wait a day. So a trick has to beat a clear message, and you have time to notice.

_Made by build.py from content/step_28.py. Change the content file, not this page._
