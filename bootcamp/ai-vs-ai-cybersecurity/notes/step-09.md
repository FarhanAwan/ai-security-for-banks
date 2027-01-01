# Step 09: TypeScript, Zod and your first Worker

Sentinel, the bank's AI defender, starts with a door guard: a small program that checks every alert before anything else may read it.

- **What:** You write rules for three alert formats, turn each good alert into one common shape, and put that behind a web address, `/ingest`. Bad alerts are refused with a reason, and counted.
- **Why:** Attackers write part of every log. Whoever can crash or confuse the reader of the logs can work unseen.
- **Valmora asked for:** check every piece of security data at the door. The last tool crashed on an emoji in a log line, and nobody noticed for a week.

## Remember

- Types check code. Schemas check data.
- Size, JSON, schema, common shape. In this order.
- Refuse, record, go on. Never guess, never stop.
- An order inside a log is evidence.
- Suricata 1 is bad. Syslog 0 is bad. In Wazuh, big is bad: numbers in their samples, a word in Wazuh 5 by their book. Accept both.
- Exam: CCNA domain 5. The practice questions are tagged for PCCD-F Paper S, domains 2, 3 and 4.

## The picture

```text
 stranger's text --> sensor --> /ingest
                                  |
               too big? --------> refused + reason --> count --> bell
                                  |                      ^
               wrong form? -------|----------------------+
                                  v
                            one Alert shape
                            (text = untrusted)
```

## The flow

1. Sender -> Worker /ingest: POST a Suricata alert
2. Worker /ingest -> Zod schema: size is fine: check it
3. Zod schema -> Worker /ingest: clean alert
4. Worker /ingest -> Sender: 200, common shape
5. Sender -> Worker /ingest: POST a broken alert
6. Worker /ingest -> Zod schema: check it
7. Zod schema -> Worker /ingest: refused: 2 reasons
8. Worker /ingest -> Sender: 400 and the reason

## Decisions

### What happens to a message that you can't read?

- **Options:** Drop it; Keep it apart; Show each one to a person
- **Chosen:** Suggested: keep it apart with source, time, size and reason, and warn a person when the number jumps. (you will decide this)
- **Why:** Dropping helps an attacker who sends broken alerts on purpose. Showing each one buries the team.
- **Cost:** The store needs a size limit, an end date and few readers.
- **Decide differently when:** One source is worth a call each time, such as core banking.
- **Rule:** What you refuse is information too. Count it.

### A field holds an order to your AI. Refuse the alert?

- **Options:** Refuse it; Keep it as plain data; Clean the text
- **Chosen:** Suggested: keep it, short, marked as untrusted, and add a warning flag. (you will decide this)
- **Why:** A filter for "bad sentences" misses the next wording. And a refused alert may hide a real attack behind one sentence.
- **Cost:** The hostile text is still in the system. Each later reader must treat it as data.
- **Decide differently when:** The field has a fixed form, such as an address or a number. Then the order fails the form.
- **Rule:** Judge form at the door, and meaning later.

### How strict are you with unknown fields?

- **Options:** Refuse the alert; Leave the fields out; Pass them on
- **Chosen:** Suggested: leave them out, and count how often it happens. (you will decide this)
- **Why:** A tool update must not blind you. Passing the field on opens an unchecked way in.
- **Cost:** A useful new field stays invisible until someone adds it.
- **Decide differently when:** You own both sides. Then refuse, and find mistakes sooner.
- **Rule:** Take only what you asked for. A surprise may not stop you, nor pass you.

### Where do you set limits on size?

- **Options:** In the field rules; Before reading; Both
- **Chosen:** Suggested: both. (you will decide this)
- **Why:** One saves memory, the other protects the model and the screens.
- **Cost:** Two numbers to look after.
- **Decide differently when:** The platform already sets a limit as low as yours. Cloudflare's own is 100 MB on the free plan, so here it isn't.
- **Rule:** Limit the parcel before you open it.

### One shape for all sources, or each its own?

- **Options:** Each its own shape; One common shape
- **Chosen:** One common shape, with the tag `source` inside. (given by the bootcamp)
- **Why:** Later rules are written once.
- **Cost:** Some detail is lost on the way. Keep the original as evidence (step 11).
- **Decide differently when:** An investigation needs every field. Then read the original.
- **Rule:** Many formats outside, one inside, and the original in the archive.

### Who may send alerts to your door?

- **Options:** Anyone with the address; Senders with a key; Senders who sign each message
- **Chosen:** Suggested: a key as soon as anything is stored. Signed alerts come with the lab bridge in step 14. (you will decide this)
- **Why:** The step puts `/ingest` on the internet without sign-in. A stranger can send perfect false alerts.
- **Cost:** Keys must be given out and changed.
- **Decide differently when:** This step only: nothing is stored, and all data is made up.
- **Rule:** Checking the letter is not checking the sender.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Real samples of all three formats pass | The rules fit the world | Rules so strict that nothing gets in |
| Twelve or more hostile inputs are refused, each with a reason | The door holds | One field without a limit |
| Send a bad sample to the deployed Worker | It works outside too | A setting that exists only on your laptop |
| A good alert with an emoji passes | The old failure is gone | "Only plain letters" as a rule |
| A good alert right after a bad one passes | One bad input stops nobody | An error that ends the whole batch |

## Recipe for another business

1. List who can write into each field. Think of the stranger.
2. Limit the size before you read.
3. Write the rules: needed fields, types, lengths, allowed values.
4. Turn all sources into one shape. Check which way each scale counts.
5. Record each refusal, and set an alarm on the rate.
6. Test with one real sample and twelve bad ones.

## Say it in 30 seconds

Attackers can write into a bank's logs, for example with a fake user name. So our defender checks every alert at the door. Good ones get one common form. Bad ones are refused, with a reason, and counted. If many bad ones come at once, a person is told, because that can be an attack too.

_Made by build.py from content/step_09.py. Change the content file, not this page._
