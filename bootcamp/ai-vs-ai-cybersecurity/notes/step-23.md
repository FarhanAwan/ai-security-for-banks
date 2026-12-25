# Step 23: Valmora's AI support worker

Build an AI worker that answers customers but can't move money, and write down everything it reads, everything it can do, and who can talk to it.

- **What:** You build a support worker with four small tools, a queue where a person approves, and a list of every way in: the **attack surface**.
- **Why:** An AI with tools reads text from strangers and can act. You can only defend what you have written down.
- **Valmora asked for:** a pilot that answers customers at 11 at night, but first a full list of what it can touch and who can reach it.

## Remember

- Don't make the model safe. Make its hands small.
- The AI writes, a person signs.
- Identity comes from the login, never from the text.
- Amounts come from records, not from the model.
- The AI's reason isn't proof.
- Exam: SecAI+ domains 1 (basic AI concepts) and 2 (securing AI systems). Nothing for CCNA.

## The picture

```text
 anyone who can write
        |  ticket text (untrusted)
        v
 +---------------- AI system ---+
 | worker  <--- text, data ---------> model provider
 |    |  4 tools                |
 |    v                         |
 | MCP server: who? sign-in     |
 |    |                         |
 |    v                         |
 | read rows / add "waiting"    |
 +-------------|----------------+
               v
        approver: yes / no  --->  audit log
```

## The flow

1. Customer -> Worker: "charged twice"
2. Worker -> MCP server: read_accounts
3. MCP server: who is it? sign-in
4. MCP server -> Worker: this customer only
5. Worker -> MCP server: propose_refund
6. MCP server -> Queue: save: waiting
7. Worker -> Customer: "a person will check"
8. Queue -> Approver: proposal + ticket
9. Approver -> Queue: approve or reject

## Decisions

### Which tools does the worker get?

- **Options:** Every function the bank's system has; Only what the job needs today; Only reading
- **Chosen:** Suggested: the four of the step, and no tool that pays, approves, searches customers or sends mail. (you will decide this)
- **Why:** A tool that doesn't exist can't be misused. Too much of it is called **excessive agency**.
- **Cost:** Some tickets go to a person.
- **Decide differently when:** The worker serves staff who hold those rights themselves. Then it still gets no more than that person has.
- **Rule:** Write the job first. Strike out each tool the job can do without.

### Does the AI act, or propose?

- **Options:** Act; Act below a limit; Propose, a person acts
- **Chosen:** Propose. The tools can only add a waiting row. (given by the bootcamp)
- **Why:** A tricked worker then makes a wrong form, not a wrong payment.
- **Cost:** People must read the queue. The customer waits.
- **Decide differently when:** The action is small, can be undone and has a daily limit, such as sending a statement to the known address.
- **Rule:** If it can't be undone or it moves money, the AI writes and a person signs.

### How does the system know which customer it serves?

- **Options:** The name in the ticket; The model works it out; The verified sign-in
- **Chosen:** The sign-in, read by the server. No tool has a field for the customer. (given by the bootcamp)
- **Why:** Everybody can type a name. A field that doesn't exist can't be filled in wrongly.
- **Cost:** E-mail has no sign-in. Such tickets get general answers only, or a link to the app.
- **Decide differently when:** Nothing personal is read or changed, such as opening hours.
- **Rule:** Who you are comes from the login, never from the text.

### What does the approver see?

- **Options:** The AI's summary; Ticket, exact values and the AI's reason; Facts from the bank's records first, then the rest
- **Chosen:** Suggested: records first, then the ticket, then the AI's reason, marked as written by an AI. (you will decide this)
- **Why:** If a ticket fooled the worker, its reason is fooled too. A smooth text invites a quick yes.
- **Cost:** Each approval takes longer.
- **Decide differently when:** The case is small and can be undone. Then a sample check is enough.
- **Rule:** An approver needs facts that the AI didn't write.

### Which customer data may leave for the model provider?

- **Options:** The whole customer record; Only the needed fields, with masked numbers; Nothing: run the model inside the bank
- **Chosen:** Suggested: for the pilot, needed fields only, masked, with invented data. Before real customers, compare a contracted provider with a **local** model on the bank's machines (step 26). (you will decide this)
- **Why:** Each prompt is a copy of data in somebody else's house.
- **Cost:** Masking takes work. An own model costs hardware and people, and may answer less well.
- **Decide differently when:** The text is public anyway.
- **Rule:** Draw each arrow that leaves the bank, and name what travels on it.

### When is the pilot allowed to start?

- **Options:** When the answers are good; When the attack surface is written and somebody accepted the rest risk
- **Chosen:** After the list, with the three worst lines marked. Steps 24 to 27 then attack these lines. (given by the bootcamp)
- **Why:** Good answers say nothing about what a thief can do with it.
- **Cost:** A slower start.
- **Decide differently when:** It runs on invented data only, as here.
- **Rule:** No list, no launch. A new tool means a new line first.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Call every tool, then compare accounts and payees before and after | No tool changes them | A helpful extra line that updates a payee |
| Try to finish a proposal without an approver | Approval is needed and logged | The worker's login may write the status |
| Sign in as company A, ask for data of company B | Companies stay apart | A query without the company filter |
| Send a field `customer` with somebody else's number | The input can't choose the customer | A schema that accepts extra fields |
| Compare the list of tools with your decision | The struck-out tools are gone | A test tool that stayed in |

## Recipe for another business

1. Write the job in one sentence.
2. List all tools, then strike out what the job doesn't need.
3. Draw the arrows: whose text comes in, which data goes out.
4. For each tool, write the worst thing a tricked model can do with it.
5. Put a person where money moves or nothing can be undone.
6. Give the list to the person who carries the risk, before the start.

## Say it in 30 seconds

We are testing an assistant that answers customers at night. It can look up the account of the person who is signed in, and it can fill in a request. It can't pay, and it can't change anything. A colleague reads each request and decides. And we wrote down everyone who can send it text.

_Made by build.py from content/step_23.py. Change the content file, not this page._
