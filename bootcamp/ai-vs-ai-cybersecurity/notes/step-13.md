# Step 13: Valmora HQ: start it, map it, harden it

Write down what the bank owns, find out which doors are open, close those that nobody needs, and prove that they stay closed.

- **What:** You start five servers, list each machine with its open doors, and find a password that was never changed. Then you **harden** the servers: remove what isn't needed and tighten the rest.
- **Why:** Attackers seldom need magic. A forgotten machine or a factory password is enough.
- **Valmora asked for:** "I inherited servers that nobody has a list of. What do we own, what does each one show to others, and are the simple doors shut?"

## Remember

- List, doors, repair. In this order.
- Each open port: who needs it?
- Remove, then protect, then watch.
- Loop: find, attack, fix, prove, detect.
- A test must have failed once.
- Not in a file: gone after the next start.
- Exam: CCNA domain 4 (services and security), and the course also names 1 and 2. Not on SecAI+.

## The picture

```text
      FIND --> ATTACK (own lab) --> FIX
        ^                            |
        |                            v
     DETECT <---- rule ---- PROVE (failed before, passes now)

 first:  open to all + no skill needed    default login, guest share
 then:   open, but nobody needs it        extra ports, old accounts
 later:  needs somebody already inside    most Lynis suggestions
```

## The flow

1. You, with Kali -> File server: 1 find: which doors are open?
2. File server -> You, with Kali: file sharing is open
3. You, with Kali -> File server: 2 attack: the default login?
4. File server -> You, with Kali: welcome
5. You, with Kali -> File server: 3 fix: new password, or no user
6. You, with Kali -> File server: 4 prove: the old one is refused
7. File server -> Log rule: 5 detect: a try is logged
8. Log rule: alert: default user tried

## Decisions

### What comes first: list, test or repair?

- **Options:** Attack at once and see what falls; Repair what the tool calls red; List, then doors, then repair
- **Chosen:** List first. (given by the bootcamp)
- **Why:** The forgotten machine isn't in any tool's report. And without an owner, nobody can say if a door is needed.
- **Cost:** The first day produces a table and no visible safety.
- **Decide differently when:** Somebody is breaking in right now. Then stop that first.
- **Rule:** You can't protect what isn't on the list.

### Which three changes come first?

- **Options:** In the order of the report; The easiest; The ones that remove the most risk
- **Chosen:** Suggested: 1. default and guest access, 2. doors that nobody needs, 3. admin rights that nobody needs. (you will decide this)
- **Why:** These work from the network, without any skill. Most Lynis suggestions help only against somebody who is already inside.
- **Cost:** The score rises little.
- **Decide differently when:** A law or a contract names a certain control with a date.
- **Rule:** Ask: who can use it, from where, and what do they get? Fix the shortest way first.

### Do you chase the score?

- **Options:** Yes, to 100; No, use it as a hint
- **Chosen:** Suggested: use it before and after, and explain each change with a risk. (you will decide this)
- **Why:** A tool can't know that the guest share holds salary files.
- **Cost:** You must explain why some warnings stay.
- **Decide differently when:** An auditor asks for a fixed level. Then agree on exceptions in writing.
- **Rule:** A score measures the tool's list, not your risk.

### Change the default password, or remove the account?

- **Options:** New password; Remove the account
- **Chosen:** The step asks for a generated password. If nobody needs the account, removing it is better. (given by the bootcamp)
- **Why:** An account that doesn't exist can't be guessed.
- **Cost:** Something hidden may use it. Look in the log first.
- **Decide differently when:** The product needs the account. Then a long password, and an alarm on each use.
- **Rule:** Remove before you protect. Protect before you watch.

### How do hardened servers stay hardened?

- **Options:** By hand on each server; By a script in Git, run after each start
- **Chosen:** Suggested: a script, plus the tests after it. (you will decide this)
- **Why:** In this lab, servers are made new at each start. In a bank, a restored backup does the same.
- **Cost:** The first time takes longer.
- **Decide differently when:** One single machine that is switched off next month.
- **Rule:** A setting that isn't in a file is only a memory.

### What do you update first?

- **Options:** Everything in one night; Ranked by exposure
- **Chosen:** What can be reached from outside comes first, each with a test and a way back. (given by the bootcamp)
- **Why:** A hole behind three doors can wait. One at the front door can't.
- **Cost:** For some days, known holes stay open.
- **Decide differently when:** A hole is already used by attackers. It jumps the queue.
- **Rule:** An update plan has an order, a test and a way back.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Default logins fail on every service | The finding is closed | A restart brings the old password back |
| A guest can't list or write the share | The second finding is closed | Only the password was changed |
| SSH with key only, without the code: refused | The second factor is needed | The two methods are joined by "or" |
| SSH as root: refused | Names appear in the log | A second settings file allows it again |
| A new scan matches `assets.md` | The list is true | A new door that nobody wrote down |

## Recipe for another business

1. Compare three lists: purchases, network, what people say.
2. Give each machine a purpose and an owner.
3. Look at its doors, from outside and from inside.
4. Ask at each door: who needs it?
5. Remove, then protect, then watch.
6. One form for each weakness, with test and rule.
7. Repeat the list every month.

## Say it in 30 seconds

First I make a list of all machines and give each one an owner. Then I look which doors are open and ask who needs them. What nobody needs is removed. What stays gets named users, keys and a second step at login. And for each hole that I close, there is a test that would tell me if it opens again.

_Made by build.py from content/step_13.py. Change the content file, not this page._
