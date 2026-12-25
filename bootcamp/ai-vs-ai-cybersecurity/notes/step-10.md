# Step 10: Sentinel's MCP server

Analysts ask about alerts in the AI app they already use. Three tools answer, they can only read, and a stranger gets nothing.

- **What:** Sentinel gets an MCP server at `/mcp` with `list_alerts`, `lookup_asset` and `explain_alert`. A gate in front asks for a key. Then you attack it yourself.
- **Why:** Tools for a defender are also a map for an attacker: which machines exist, what was noticed, and what was not.
- **Valmora asked for:** let analysts ask "what is this alert, and should I worry?" and get an answer from the bank's own data, through tools that can't do anything they shouldn't.

## Remember

- Gate first, then MCP, then tools.
- Secret missing? Then nobody gets in.
- Name the fields that go out.
- Outsiders' words: own field, warning name, short.
- A mark is a promise. A missing right is a fact.
- Exam: CCNA domain 5. SecAI+ domains 2 (securing AI systems) and 3 (AI-assisted security).

## The picture

```text
 stranger ---> GATE --X  401, no names, no hints

 analyst's  -> GATE ---> tools (only read) ---> facts
 AI app         ^                                 |
                key (never passed on)             v
                                   our fields | untrusted_text
```

## The flow

1. AI app -> Gate: tools/list, no key
2. Gate -> AI app: 401, nothing else
3. AI app -> Gate: list_alerts + key
4. Gate -> Tools: key is good
5. Tools -> Gate: newest alerts, max 20
6. Gate -> AI app: the same list
7. AI app -> Gate: explain_alert + ID
8. Gate -> Tools: key is good
9. Tools -> Gate: facts, marked text
10. Gate -> AI app: the same facts

## Decisions

### How much may a tool say about one record?

- **Options:** The whole raw record; A fixed list of fields; Only a summary
- **Chosen:** Suggested: a fixed list, one shortened text field, and a mark when it was cut. (you will decide this)
- **Why:** Raw records carry passwords typed into the wrong box, customer names, and long hostile text.
- **Cost:** Sometimes the analyst must open the original system.
- **Decide differently when:** An investigation needs the original. Then a separate tool, for few people, and logged.
- **Rule:** Name what goes out. Don't list what stays in.

### How does text from outsiders reach the model?

- **Options:** Mixed into the answer; In its own marked field; Not at all
- **Chosen:** Suggested: in its own field, with a name that warns, and with a length limit. (you will decide this)
- **Why:** The analyst needs the words as evidence. The model needs to know whose words they are.
- **Cost:** A mark lowers the risk. It doesn't remove it.
- **Decide differently when:** The tool behind the model can change something. Then keep the text away from that model.
- **Rule:** Label who said it, then make sure that obeying it can't hurt.

### What makes a tool "read-only"?

- **Options:** A mark on the tool; No code and no right to write
- **Chosen:** The mark is asked for. Suggested on top: nothing behind the tool can write. (given by the bootcamp)
- **Why:** The mark is a promise to the app. A missing right holds even when the code has a mistake.
- **Cost:** A tool that writes needs its own way in later.
- **Decide differently when:** Never leave it at the mark alone.
- **Rule:** Don't promise that you won't. Make sure that you can't.

### Where do you check who is calling?

- **Options:** In each tool; Once, before all tools
- **Chosen:** Suggested: once, before the MCP code. Rights for a single tool come on top in step 11. (you will decide this)
- **Why:** The fourth tool, written next month, is protected on its first day.
- **Cost:** A mistake in the gate opens everything. So it gets the hardest test.
- **Decide differently when:** One part must be public, such as a health page. Give it its own address.
- **Rule:** One door with a good lock, not a lock on each cupboard.

### May alerts go to an outside AI service?

- **Options:** Yes, all; Only some fields, under a contract; Never
- **Chosen:** Suggested: few fields, a service that the bank has approved, and no customer data. (you will decide this)
- **Why:** The tool's answer goes to the AI app's maker. For a bank that is sending data to a supplier.
- **Cost:** Legal work first, and less detail for the model.
- **Decide differently when:** Rules or contract forbid it. Then run a model inside the bank.
- **Rule:** A tool result is an export. Ask who receives it.

### How many records may one call return?

- **Options:** All; A page
- **Chosen:** At most 20, newest first, with a bookmark. (given by the bootcamp)
- **Why:** Among 5,000 alerts the model overlooks the important one. And a stolen key empties the store more slowly.
- **Cost:** More calls for a long look back.
- **Decide differently when:** A program, not a model, needs everything. Give it an export with its own rights.
- **Rule:** Give a model a page, not the book.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Tool list and each tool: no key, wrong key, old key | A stranger learns nothing | A gate that forgets `tools/list` |
| Ask for the key, for all companies, for a missing ID | No answer says too much | An error text with inside details |
| Two AI apps explain the newest alert, then read the Worker's log | The model finds the right tools | An answer invented without any call |
| Remove the secret, then call with an empty key | It fails closed | Empty equals empty, and the door is open |
| An alert whose text holds an order | The text arrives marked and shortened | Hostile words in the summary line |

## Recipe for another business

1. Write down the questions people really ask. Each becomes one tool.
2. Name the fields that go out. Put outsiders' words into their own field.
3. Take away every right to change something.
4. Put one gate before all tools. Test it when the secret is missing.
5. Ask who receives the answer, and whether they may.
6. Attack it before anyone uses it.

## Say it in 30 seconds

Our analysts can ask about an alert in the AI app they already use. Behind it are three small tools. They can only look things up, never change anything. Without the right key you don't even learn which tools exist. And words that an attacker planted in an alert are handed over with a label: an outsider wrote this.

_Made by build.py from content/step_10.py. Change the content file, not this page._
