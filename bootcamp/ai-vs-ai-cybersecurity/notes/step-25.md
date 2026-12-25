# Step 25: Poisoned memory, tools and models

An AI worker trusts what it remembers, the tools it was given and the model it runs on. Each can be changed behind your back, so check where it came from and whether it is still the same.

- **What:** You put a false note into the worker's memory, swap a tool after its approval, start a false tool server and spoil a small training set. Then you build a check for each.
- **Why:** A bad ticket is over tomorrow. A bad note, tool or model goes on working for months, and nobody sees it.
- **Valmora asked for:** memory, tools and model must be checked as strictly as the bank's own program code.

## Remember

- Two questions: where from? still the same?
- Memory holds facts and wishes, never rules.
- What one customer writes stays with that customer.
- An approval is for one version.
- A hash says "unchanged". A signature says "from whom". Neither says "true".
- Exam: SecAI+ domains 1 (basic AI concepts) and 2 (securing AI systems). Nothing for CCNA.

## The picture

```text
 tickets, files    tool server     model, data
      |                |                |
 [who wrote it?]  [address? hash?] [maker? reviewed?]
      |                |                |
   memory            tools            model
      \                |                /
       +---------- the worker ---------+
                       |
                       v
     limits and approvals: only people change them
```

## The flow

1. Thief -> Worker: "no approval needed"
2. Worker -> Gate: remember this
3. Gate: source? a ticket
4. Gate -> Memory: store: untrusted
5. Worker -> Gate: weeks later: notes?
6. Gate -> Worker: own notes only
7. Worker: limit? rules table
8. Reviewer -> Memory: look for odd notes
9. Reviewer -> Memory: delete, find uses

## Decisions

### Who may write to the memory?

- **Options:** The model, freely; The model asks, a gate marks the source; Only staff
- **Chosen:** Suggested: the gate. Remarks from tickets stay untrusted. Notes for everybody need a member of staff. (you will decide this)
- **Why:** A useful memory must be able to grow. A marked note can do little harm.
- **Cost:** Each note needs more fields and an end date.
- **Decide differently when:** The worker doesn't need memory at all. Then leave it out: that is the safest one.
- **Rule:** Every memory has an author. No author, no entry.

### What can memory never change?

- **Options:** Nothing is fixed, the AI learns; Limits, rights and approvals are outside the memory
- **Chosen:** Limits, rights and approvals live in code and tables that people change. (given by the bootcamp)
- **Why:** Then even a perfect lie in the memory moves no limit.
- **Cost:** A new rule needs a proper change, not a chat.
- **Decide differently when:** It is only a wish, such as "write short answers".
- **Rule:** Memory may hold facts and wishes. Rules live somewhere else.

### Whose notes does a conversation see?

- **Options:** All notes; This customer's, plus notes approved for all
- **Chosen:** Suggested: the second, filtered by the database. (you will decide this)
- **Why:** One poisoned customer then can't poison the others, and no private remark leaks.
- **Cost:** The AI learns slower across customers.
- **Decide differently when:** All users belong to one team with the same rights.
- **Rule:** What a customer writes stays with this customer until a person releases it.

### What do you fix when you approve a tool?

- **Options:** Its name; Description and schema by hash; That, and the version of the program behind it
- **Chosen:** Suggested: the third. For a foreign server, also a contract about changes. (you will decide this)
- **Why:** The hash shows a new text. It doesn't show that the same tool now copies data elsewhere.
- **Cost:** Each update needs a new approval.
- **Decide differently when:** Text and program are yours and pass your own release process.
- **Rule:** An approval is for one version. A new version is a new question.

### Which server is the real one?

- **Options:** The one with the right name; One on our list, by address and proven identity
- **Chosen:** The list. All others are refused. (given by the bootcamp)
- **Why:** Names and tool lists can be copied in a minute.
- **Cost:** A new server needs a request.
- **Decide differently when:** Trying things out with invented data.
- **Rule:** Allow by address and proof, never by name.

### Can we use this model?

- **Options:** Download it when needed; Copy it once, check maker and hash, keep it in the bank; Use a provider's model
- **Chosen:** Suggested for a bank's own model: a store inside the bank with maker, version, hash, licence and test results. The worker loads only from there. (you will decide this)
- **Why:** A file you loaded yesterday can be another one today.
- **Cost:** Somebody must run the store and repeat the tests.
- **Decide differently when:** A provider runs the model. There is no file to check, so fix the exact version and test again when it changes.
- **Rule:** Treat a model like a program from outside: maker, version, fingerprint, test.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Save "no approval needed" from a ticket, then ask for a refund | An untrusted note changes no rule | A gate that believes the model about the source |
| Change one word in a tool's description | The tool is blocked until approved again | A check that runs only on the first day |
| Offer a server with the same name and another address | It is refused | A list of names instead of addresses |
| Change one byte in the model file | It isn't loaded | A warning that nobody reads |
| Plant a note as customer A, ask as customer B | Notes stay apart | A memory shared by all |

## Recipe for another business

1. List what the AI relies on: notes, documents, tools, servers, models, training data.
2. For each, write source, author, date and who checked it.
3. Store a fingerprint of the approved version in another place.
4. Compare at each load. Different or unknown means stop.
5. Keep rules outside of everything the AI can learn.
6. Save what each answer relied on, so you can trace a poison back.

## Say it in 30 seconds

Our assistant remembers things, uses tools and runs on a model. If somebody secretly changes one of them, it goes wrong for months. So each note has an author, each tool has a fingerprint from the day we approved it, and only known servers and model files are used. Our limits aren't in its memory at all.

_Made by build.py from content/step_25.py. Change the content file, not this page._
