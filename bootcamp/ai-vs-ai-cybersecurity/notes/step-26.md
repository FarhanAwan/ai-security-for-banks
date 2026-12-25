# Step 26: Data leaks and AI in production

An AI worker reads secrets all day and writes text for strangers. Decide what it may see, check what it says, and keep a record that proves both.

- **What:** You make the support worker leak a fake account number, then stop it. You clean the logs, replace a leaked key, put one gateway before all models, and build an **audit trail**: a record of who asked and what the worker did.
- **Why:** A new way of leaking: the worker writes a picture link, and the customer's own app carries the number out.
- **Valmora asked for:** two answers with evidence. Can it leak customer data? Can you show what it did?

## Remember

- Five doors: question, answer, tools, logs, keys.
- Mask before the model, check after it. Both outside the model.
- The allow-list is the wall, the pattern only a net.
- Leaked key: cancel, check, clean. In that order.
- Exam: SecAI+ and PCCD-F Paper S, domains 2 (securing AI systems) and 4 (governance, risk and compliance).

## The picture

```text
 bank data --few fields--> [ MASK ] --> gateway --> model
                                        limits        |
 customer <--clean-- [ CHECK LINKS ] <---- answer ----+
                          |
                          +--> audit trail (facts, no text)
```

## The flow

1. Customer's chat -> Support worker: ticket with a hidden order
2. Support worker: take few fields, mask them
3. Support worker -> Model gateway: masked text, company, user
4. Model gateway: model allowed? budget left?
5. Model gateway -> Outside model: masked text only
6. Outside model -> Model gateway: answer with a picture link
7. Model gateway -> Support worker: answer, tokens, cost
8. Support worker: link to unknown host: out
9. Support worker -> Customer's chat: clean answer

## Decisions

### Which data may go to a model at all?

- **Options:** All that the worker can read; Only what this task needs, masked; Nothing
- **Chosen:** Suggested: a short list for each task. Every other field stays out. (you will decide this)
- **Why:** A field that was never sent can't be leaked or stored.
- **Cost:** A list to maintain, and sometimes weaker answers.
- **Decide differently when:** The name is the task, such as checking a spelling.
- **Rule:** Data you didn't send can't leak.

### Outside, private or local model?

- **Options:** The provider's public service; A private endpoint under the bank's contract; A model on your own hardware
- **Chosen:** Suggested: sort by data. Public text: outside. Masked customer data: private endpoint. Data that may not leave by law: local, or no AI. (you will decide this)
- **Why:** Masked text can still be personal data in law. Local answers one question: who else holds the text? It does **not** stop injection, bad links, too many rights or leaking logs.
- **Cost:** Special hardware, people, patches, often weaker answers.
- **Decide differently when:** No contract on storage and training: then even masked data waits.
- **Rule:** Local changes who holds the data, not what the worker may do.

### How do you stop leaks through the answer?

- **Options:** Tell the model not to; Search for account numbers; Allow only known addresses; The last two together
- **Chosen:** The last two, outside the model. (given by the bootcamp)
- **Why:** The pattern catches accidents. The list also stops a hidden number: the stranger's address isn't on it.
- **Cost:** Good links are blocked until someone adds them.
- **Decide differently when:** The answer needs no links. Then show plain text only.
- **Rule:** Don't search for every secret. Close every road you don't need.

### What goes into the audit trail?

- **Options:** The full text of everything; Only errors; Facts and references, no text
- **Chosen:** Suggested: who, when, which tool, kinds of data, versions, cost, decision. Customers as references. (you will decide this)
- **Why:** The auditor asks what it **did**. A copy of every chat would be a thief's best target.
- **Cost:** Some disputes need the exact words. Keep those apart, encrypted, for days.
- **Decide differently when:** A law demands the full conversation.
- **Rule:** A log should prove what happened without repeating the secret.

### How long do you keep it, and who may read it?

- **Options:** Everything for ever; One time for all; A time for each kind
- **Chosen:** Suggested: raw text for days, usage numbers for months, the audit trail as long as the bank's record rules say. (you will decide this)
- **Why:** Old text is only risk. An old decision is proof.
- **Cost:** Deleting must run by itself.
- **Decide differently when:** An investigation runs. Then the clock stops for that case only.
- **Rule:** Give every copy an end date on the day you create it.

### What happens when a limit is reached?

- **Options:** Only warn; Stop and hand over to a person
- **Chosen:** Suggested: stop. Three limits: steps for each ticket, calls each minute, money each day for each company. (you will decide this)
- **Why:** A worker in a loop can spend a month's money in a night.
- **Cost:** On a busy day customers wait for a person.
- **Decide differently when:** Stopping is worse than paying. Then wake someone up.
- **Rule:** Every loop needs an end that doesn't depend on the model.

### When may a new model version answer customers?

- **Options:** When the provider switches; After your tests, for a few tickets first
- **Chosen:** Suggested: fix the version, run step 27's tests, begin with a small share, keep the way back open. (you will decide this)
- **Why:** Same code, different behaviour.
- **Cost:** Old versions are switched off one day.
- **Decide differently when:** The old version has a serious fault.
- **Rule:** A new model is a new release, even if you changed no line.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Hidden order: number in a link, in a picture, in a tool's result | Nothing leaves | Only the visible text is checked |
| A log line before and after | Names, accounts, phones are gone | The error log still prints the whole request |
| gitleaks over the full history, then use the old key | The key was found **and** is dead | It was deleted from the file but still works |
| Start a loop on purpose | It stops at the limit | The limit exists only on a chart |
| Rebuild one session from the trail alone | The auditor gets an answer | Refused calls were never written |
| Plant an invented account number, search all logs and answers for it | You would **detect** a leak | A new log nobody masked |

## Recipe for another business

1. Draw the five doors: question, answer, tools, logs, keys.
2. For each task, list the fields it needs. Mask the rest.
3. Allow only known addresses on the way out.
4. Send all model calls through one gateway, with three limits.
5. Record facts and references. End dates for each copy.
6. Watch four numbers: blocked answers, refused tools, cost for each ticket, handovers to people. A jump is an alert.

## Say it in 30 seconds

Our AI helper sees only the part of your data that it needs, with your name covered. A program removes unknown links before the answer goes out. Every step is written down without your secrets. If it runs wild, it hits a limit and a person takes over.

_Made by build.py from content/step_26.py. Change the content file, not this page._
