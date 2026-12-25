# Step 30: The inside job

Build the bank so that no single person, not even the head of security, can move a limit, use emergency rights or silence an alarm without a second person knowing.

- **What:** You add three controls: two people for each powerful change, emergency access that rings a bell, and alerts on what administrators do. Then a made-up staff account tries to get around them. Milestone 6 ends with your recorded defence.
- **Why:** A person with real access is already past the firewall, the password and the code.
- **Valmora asked for:** "I trust my team. But trust is not a control. Every powerful action needs two people, and emergencies must leave a trail."

## Remember

- Insider: dishonest, careless, fake or stolen login.
- Maker is never checker. Count people, not accounts.
- Break-glass: reason, clock, bell, other reviewer.
- Switching off an alarm is an alarm.
- The log belongs to someone else.
- Exam: SecAI+ domain 4 (AI governance, risk and compliance). Not on CCNA.

## The picture

```text
 maker --> request --> checker (another person) --> change
              |                                        |
              |        emergency: reason, clock, bell  |
              v                                        v
        admin log, add only  <---- compare ---->  limits now
              |
              +--> copy with another owner --> review
```

## The flow

1. Staff account -> Change service: prepare: new limit
2. Staff account -> Change service: approve it
3. Change service -> Staff account: no: same person
4. Change service -> Sentinel: event 1
5. Staff account -> Change service: break-glass, no reason
6. Change service -> Staff account: no: reason missing
7. Staff account -> Change service: switch the alert off
8. Change service -> Sentinel: events 2 and 3
9. Sentinel -> Person on duty: one urgent case
10. Person on duty -> Sentinel: pause the login

## Decisions

### Who may use emergency access, for how long, and who looks at it afterwards?

- **Options:** All administrators, any time; Named people on duty, short, with review; Nobody
- **Chosen:** Suggested example: two named people per shift, 60 minutes, a reason with a ticket number, an alarm at once. The review comes on the next working day from a person outside their reporting line. (you will decide this)
- **Why:** If the user is also the reviewer, the review is a diary. And who depends on the boss won't write "this was wrong".
- **Cost:** A real emergency may need longer. Then a second person extends it.
- **Decide differently when:** The CISO used it: internal audit reviews.
- **Rule:** Let people act first in an emergency, never let them be their own judge.

### Which actions need two people?

- **Options:** All; Only large payments; What moves money, changes a control or can't be undone
- **Chosen:** Suggested: the third. For payments, count the day's sum per maker and receiver, not each payment. (you will decide this)
- **Why:** If everything needs a second click, people click without reading.
- **Cost:** A customer who wants a higher limit waits until a checker is free. Say how long at the counter.
- **Decide differently when:** A tiny branch: the checker sits at head office.
- **Rule:** Spend the second pair of eyes where one pair can do real harm.

### Who counts as "another person"?

- **Options:** Another role; Another login; Another human being, not the maker's assistant or boss of the day
- **Chosen:** Suggested: another human, by personnel number. Handing over rights during holidays may not join both halves in one hand. (you will decide this)
- **Why:** The course says: whatever their roles. Two logins of one person fool a check on logins.
- **Cost:** Sign-in and personnel data must fit together.
- **Decide differently when:** The maker is an AI worker (step 23): then the checker is always a person.
- **Rule:** Count people, not accounts.

### What if two agree to cheat?

- **Options:** Accept it; Three people; Change the pairs and look at patterns
- **Chosen:** Suggested: the system picks the checker, looks for pairs that always approve each other, and people in key posts take real leave. (you will decide this)
- **Why:** The US Federal Reserve advises two weeks away in a row for sensitive posts, because most frauds need the person there every day.
- **Cost:** Somebody else must know the job.
- **Decide differently when:** The very largest payments: a third person.
- **Rule:** Two people stop one thief. Rotation finds two.

### Where does the log live?

- **Options:** In the same database; A copy with another owner
- **Chosen:** Suggested: both. The copy leaves at once. (you will decide this)
- **Why:** Who runs the database can also change its rules.
- **Cost:** A second system, and personal data in it: set a date for deletion.
- **Decide differently when:** Never skip it for the administrators' own actions.
- **Rule:** The watched person must not hold the pen.

### How do you watch staff and stay fair?

- **Options:** Secretly; Only suspicious teams; The same rules for all, announced
- **Chosen:** The same rules for all, by structure. My addition: watch powerful actions, not chats or breaks. Tell people what is logged, why and how long. (given by the bootcamp)
- **Why:** Honest staff are protected too: the log shows that it wasn't them.
- **Cost:** Talks with staff and lawyers before you start.
- **Decide differently when:** A real suspicion: personnel and legal decide, not the security team alone.
- **Rule:** Watch the action, respect the person.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| The CISO approves their own change: refused | Rank doesn't help | An "admin may do all" line in the code |
| The same person with a second role or login | People are counted | The check compares login names |
| Break-glass: without reason, with reason, after its end | Door, alarm and clock | It ends on the screen, but the old token still works |
| Switch the alert off | Refused, and reported | The alarm dies in silence |
| A day of admin actions: which became cases? | Risky ones raised, routine ones grouped | 50 cases a day that nobody reads |
| A limit changed directly in the database | The comparison finds it | Maker and checker exist only in the app |

## Recipe for another business

1. List the ten actions that could ruin you.
2. For each: can one person do it from start to end, with any mix of roles?
3. Cut it in two and let the database enforce it.
4. Build the emergency door, with a bell and a clock.
5. Send the log to another owner. Compare state and approvals every day.
6. Tell the staff, then switch it on.

## Say it in 30 seconds

We trust our people, but the system shouldn't have to. One person prepares a big change, another one approves it. In an emergency you can act alone for an hour, and a bell rings. Every such action goes into a book that the people in it can't change. This also protects honest staff: if a login is stolen, it can't do much, and the book shows what happened.

_Made by build.py from content/step_30.py. Change the content file, not this page._
