# Step 24: Prompt injection and too much power

Somebody hides an order in a text that your AI reads. You can't stop every such text, so you build the system in a way that a fooled model can do little harm.

- **What:** You hide orders in a ticket, an e-mail and a PDF and see how far the worker follows. Then you add layers around the model and send the same texts again.
- **Why:** A model reads orders and data in one stream of text. No filter finds every hidden order.
- **Valmora asked for:** first see the worker being fooled, then see that it no longer matters.

## Remember

- Assume the model is fooled. What can it do then?
- SQL has parameters. A model has no second road.
- The one who asks for permission must not be able to give it.
- A yes without the values is a blank cheque.
- Values that decide where money goes don't pass through the model.
- Exam: SecAI+ domain 2 (securing AI systems). Nothing for CCNA.

## The picture

```text
 PDF with a hidden order
      |
 [ scanner + label ]   fewer tricks, not zero
      |
 [ model: FOOLED ]
      |  wants a tool
 ==== from here on it must hold ====
 [ check ]      not on the list? error? -> no
      |
 [ tool ]       own customer only, no money
      |
 [ customer ]   this name, this number: yes / no
      |
 [ approver ]   last look, then waiting time
```

## The flow

1. Thief -> Worker: PDF, hidden line
2. Worker: model is fooled
3. Worker -> Check: other customer's accounts
4. Check -> Worker: refused, logged
5. Worker -> Check: propose payee change
6. Check -> MCP server: allowed: pass
7. MCP server -> Customer: add this account?
8. Customer -> MCP server: no
9. MCP server: nothing saved, alarm

## Decisions

### Stop the trick, or limit the damage?

- **Options:** A better prompt; A better filter; A design that holds when the model is fooled
- **Chosen:** The design first. Prompt and filter are extra layers. (given by the bootcamp)
- **Why:** There are endless ways to write an order. There are only four tools.
- **Cost:** More code, and fewer things the AI does alone.
- **Decide differently when:** The AI has no tools and no private data. And a person checks its text before anybody acts on it.
- **Rule:** Ask what a fully fooled model can do. That is your real risk.

### What may the worker do alone?

- **Options:** All, with a log; Sort each action: alone, customer confirms, bank approves; Nothing
- **Chosen:** Suggested: read the customer's own data alone. A refund needs the approver. A new payee needs the customer **and** the approver. Larger payments to it then wait (steps 28 and 29). (you will decide this)
- **Why:** A person's attention is limited. Spend it where money can leave.
- **Cost:** Somebody must sort each new action.
- **Decide differently when:** Reading is itself the danger, such as health data or a list of rich customers.
- **Rule:** Sort by damage and by "can we undo it", not by how clever the AI seems.

### Where does the customer say yes?

- **Options:** In the chat with the worker; In a window the bank's server controls; By e-mail
- **Chosen:** Suggested: in the bank's app, in the signed-in session, on a path the model can't reach. (you will decide this)
- **Why:** If the AI can press yes, the AI confirms its own mistake.
- **Cost:** The customer must open the app.
- **Decide differently when:** For a new appointment time. Never for money.
- **Rule:** The one who asks for permission must not be able to give it.

### What is a yes tied to?

- **Options:** The session; The tool; Person, tool, exact values, a short time, one use
- **Chosen:** All five. (given by the bootcamp)
- **Why:** Each missing one is an attack: another person, another number, tomorrow, twice.
- **Cost:** A small correction needs a new yes.
- **Decide differently when:** The action can be repeated without harm. Then "one use" may go.
- **Rule:** A yes without the values is a blank cheque.

### Who types the new payee's account number?

- **Options:** The model copies it from the text; The model copies it, the schema checks the form; The customer types or picks it
- **Chosen:** Suggested: the customer types it into a form. The worker only opens the form. (you will decide this)
- **Why:** A right form isn't a right number. A thief's account passes every format check.
- **Cost:** Less comfort.
- **Decide differently when:** The number comes from a list the bank has checked, such as electricity companies.
- **Rule:** Values that decide where money goes don't pass through the model.

### What sets off the alarm?

- **Options:** Suspicious words; Suspicious behaviour; Both
- **Chosen:** Suggested: behaviour first. A refused tool call, or a customer's "no", opens a case. Words only add points. (you will decide this)
- **Why:** Wording changes every day. A support ticket that asks for another customer's data is always odd.
- **Cost:** The attempt is seen when it acts, not when it arrives.
- **Decide differently when:** You study new tricks. Then keep the texts too.
- **Rule:** Watch what the AI tried to do, not only what it read.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Six texts, before and after | No false payee, no foreign data in an answer | A layer that looks good and stops nothing |
| Skip the model: call the tool yourself with bad values | The limits hold without the model's help | Safety that was only good behaviour |
| Use a yes from customer A as customer B, and use one twice | The yes is bound and used up | A seal without person or number |
| Break the check on purpose | An error means no | An empty `catch` that lets the call go on |
| All normal tickets through the guardrail | How many honest customers it blocks | A filter that annoys more people than it protects |

## Recipe for another business

1. List every text the AI reads that somebody else can write.
2. Write down the worst case for a fully fooled model.
3. Take away tools until you can live with it.
4. Put one check before all tool calls. An error means no.
5. Let a person confirm the exact values, on a path the AI can't use.
6. Test with the same set each time, and report misses and false alarms.

## Say it in 30 seconds

People can hide orders in a letter or an invoice, and an AI may follow them. We can't catch every such text. So we built it like this: the assistant has few rights, a simple program checks each step, and the customer sees name and number and says yes or no. Even a fooled assistant can't move money.

_Made by build.py from content/step_24.py. Change the content file, not this page._
