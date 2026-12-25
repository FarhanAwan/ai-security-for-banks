# Step 11: Companies, people and records

Several banks use one Sentinel. Each sees only its own cases, each person may do only their job, and a record that the Worker can't change shows who did what.

- **What:** Real sign-in replaces the test key. People belong to a company and have a role: analyst, approver or **CISO** (the head of security). Cases, evidence and an audit log live in Neon, behind row-level security.
- **Why:** A security provider holds the weak spots of all its customers in one place. One leak between two of them ends the business.
- **Valmora asked for:** proof, on every change, that no other company can ever see this bank's cases.

## Remember

- Token: who and which company. D1: which role, today.
- Two steps by one person are one step.
- Foreign and missing: the same words.
- Audit: add, never edit. Refusals too.
- No record, no action.
- Exam: SecAI+ domain 2 (securing AI systems). Nothing from CCNA.

## The picture

```text
 token --> person + company --> role (D1) --> may I?
                                              |    |
                                             no   yes
                                              |    |
                                              |    v
                                              |  company set, rows filtered
                                              v    v
                                          audit log: + + + (never -)
```

## The flow

1. Analyst's app -> Worker: get_case(ID) + token
2. Worker -> Neon: company = Northwind, find this ID
3. Neon -> Worker: 0 rows
4. Worker -> Neon: audit: not_found
5. Worker -> Analyst's app: no such case
6. Analyst's app -> Worker: approve + token
7. Worker -> Neon: audit: refused
8. Worker -> Analyst's app: your role can't do this

## Decisions

### May the boss approve their own request?

- **Options:** Yes, they carry the responsibility; No, never; Only in an emergency
- **Chosen:** Suggested: no. For emergencies a second named person, and a review the next day. (you will decide this)
- **Why:** An attacker who takes over the CISO's account would otherwise own the whole chain.
- **Cost:** At night two people must be reachable.
- **Decide differently when:** The company has one security person. Then use an outside approver, such as the provider.
- **Rule:** Two steps by one person are one step.

### How do the provider's own staff see customers' cases?

- **Options:** One role that sees all; A membership in each customer, one at a time; Not at all
- **Chosen:** Suggested: a named membership for each customer, with an end date, written in that customer's audit log. (you will decide this)
- **Why:** A role that sees everything is the one account every attacker wants. It also breaks the promise in the contract.
- **Cost:** Staff must switch companies, and compare across customers with other means.
- **Decide differently when:** You need numbers over all customers. Build a report without case texts.
- **Rule:** Don't build the key that opens every door. Someone will find it.

### What do you answer when someone asks for a record that isn't theirs?

- **Options:** "Access denied"; "Not found" for both
- **Chosen:** The same answer, word for word, for foreign and missing. (given by the bootcamp)
- **Why:** "Denied" confirms that it exists. For a bank's incident, that alone is news.
- **Cost:** Honest users with a wrong link are puzzled. The audit log helps support.
- **Decide differently when:** The record is known to be in their own company. Then say which right is missing.
- **Rule:** A refusal can also tell a secret.

### Who must not be able to change the record of what happened?

- **Options:** Users; Users and the program; Also the administrators
- **Chosen:** Users and the program. Suggested on top: a daily copy where Sentinel's administrators can't write. (given by the bootcamp)
- **Why:** The rights stop the Worker. The table's owner can still change a row.
- **Cost:** A second store, and rules for personal data: how long, who reads it.
- **Decide differently when:** Your database offers protected ledger tables. Use them.
- **Rule:** The one who acts must not hold the eraser.

### What if the audit row can't be saved?

- **Options:** Go on and log it later; Stop the call
- **Chosen:** Suggested: stop. No record, no data and no action. (you will decide this)
- **Why:** Otherwise an attacker breaks the log first and works unseen after that.
- **Cost:** If the log is down, Sentinel's tools are down. Alerts must then reach people by another way.
- **Decide differently when:** Stopping endangers more than a missing record, such as an emergency switch-off. Then act, and record on paper.
- **Rule:** If it can't be recorded, it doesn't happen.

### Shared tables, or one database for each bank?

- **Options:** Shared tables with row rules; One database each
- **Chosen:** Shared tables, forced row rules, and a test suite on each change. (given by the bootcamp)
- **Why:** One place to repair and one rule to prove.
- **Cost:** One wrong migration touches everyone.
- **Decide differently when:** A bank's contract or regulator asks for its own database, its own key or its own country.
- **Rule:** Share by default. Separate when someone can name the reason.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Each person of one company tries to read, count, search, guess and comment on the other's cases | The companies are apart | A count that includes foreign rows |
| Analyst approves, approver changes policy: both refused, both recorded | Roles hold, refusals leave a trace | An audit row lost in a rollback |
| As the Worker's login: change, delete and empty the audit log | The record is safe from the program | Rights given "to all tables" |
| A CISO approves their own proposal: refused | Two people are really two | A check of the role only |
| Each person **can** read their own three cases | The suite tests something | Everything is empty, so nothing leaks |

## Recipe for another business

1. Write the role table on paper: actions across, roles down.
2. Mark the actions that need two different people.
3. Take the company from the sign-in only. Let the database check it again.
4. Give foreign and missing the same answer. Use random IDs.
5. Record allowed, refused and failed. Take away the right to edit.
6. Attack as each person, on every change.

## Say it in 30 seconds

Several banks share one system. Each person signs in, and from that moment the system knows their bank and their job. They see only their own bank's cases. If they ask for another one, it answers as if it didn't exist. Nobody can approve their own request. Everything is written into a record that our program can add to, but never change.

_Made by build.py from content/step_11.py. Change the content file, not this page._
