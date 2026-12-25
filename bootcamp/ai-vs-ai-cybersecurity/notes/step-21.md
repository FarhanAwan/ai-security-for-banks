# Step 21: Email, cloud and supply chain

Three doors go around the firewall: a mail to a teller, a key left in code, and a package that somebody else wrote. Close each one.

- **What:** You make the bank's mail name hard to fake, sort reported mails, keep secrets out of code, give each cloud key one job, and check other people's software.
- **Why:** A firewall doesn't stop a person who believes a mail, or a stranger who has a valid key.
- **Valmora asked for:** "Our worst day is one good mail to a teller and one leaked key." The bank wants both to be hard, and wants to know what its software is made of.

## Remember

- SPF: who may send. DKIM: who signed. DMARC: does it fit the visible name?
- Pass proves a name, not honesty.
- Judge the wish, then check by another way.
- Seen secret: replace first, clean later.
- One key, one job, one owner, one end date.
- Scan, update, scan again. Keep the parts list.
- Exam: SecAI+ domains 2 (securing AI systems) and 3 (AI-assisted security), PCCD-F Paper S. Not on CCNA.

## The picture

```text
 MAIL
 +-- envelope name ----> SPF:  may this server send?   --+
 |                                                       |  does one pass
 +-- signature name ---> DKIM: is the seal right?      --+--FOR THE VISIBLE
 |                                                       |  NAME?
 +-- From line --------> DMARC compares               ---+
     (people see it)        yes: the name is real
                            no:  put aside, report it
```

## The flow

1. Outside -> Mail server: a mail arrives
2. Mail server -> Outside: SPF: may this server send?
3. Outside -> Mail server: yes, for other.example
4. Mail server -> Outside: DMARC of example.com?
5. Outside -> Mail server: wish: quarantine
6. Mail server -> Triage tool: mail and results
7. Triage tool -> Person: score and reasons
8. Person -> Triage tool: decision: phishing

## Decisions

### What happens to a mail that is only perhaps bad?

- **Options:** Block it; Deliver it with a warning; Hold it for a person
- **Chosen:** Suggested: a person, if the mail asks for money, a code or a login. A warning for weaker signs. (you will decide this)
- **Why:** A lure can cost money. A blocked mail can cost a customer.
- **Cost:** People's time.
- **Decide differently when:** More mails wait than people can read.
- **Rule:** Machines take the clear cases, people take the costly doubt.

### When do you make DMARC strict?

- **Options:** At once; Watch first, then strict
- **Chosen:** Watch first. (given by the bootcamp)
- **Why:** Reports show forgotten senders, such as payroll or the newsletter.
- **Cost:** Forgers get more weeks.
- **Decide differently when:** The domain never sends mail.
- **Rule:** Before you forbid, find out who does it for a good reason.

### A secret was committed. Delete it or replace it?

- **Options:** Delete the line; Clean Git's history; Replace the key first
- **Chosen:** Replace it, then look at what it was used for. (given by the bootcamp)
- **Why:** History, copies and forks still hold the old one.
- **Cost:** Every system that uses it needs the new one.
- **Decide differently when:** It is personal data. That can't be replaced, so clean the history.
- **Rule:** Change the lock, don't hide the key.

### One cloud key for everything, or one per job?

- **Options:** One strong key; One narrow key per job
- **Chosen:** One per job, for example "write into this one storage bucket". (given by the bootcamp)
- **Why:** A leak then costs one bucket, not the account.
- **Cost:** More keys to look after.
- **Decide differently when:** The platform can give short-lived rights without a stored key. Take that.
- **Rule:** Ask what a thief could do with it. Cut until the answer is boring.

### May an AI read reported mail and act on it?

- **Options:** Read and act; Read and suggest; Not read at all
- **Chosen:** Read and suggest. A person approves each change. (given by the bootcamp)
- **Why:** The attacker writes the input, and a sentence in it may be meant for the AI.
- **Cost:** It is slower.
- **Decide differently when:** The action is harmless, such as adding a label.
- **Rule:** Whoever reads strangers' text gets no power of its own.

### Must every scanner finding be fixed today?

- **Options:** All at once; By risk, with dates; When there is time
- **Chosen:** Suggested: by risk. First what is open to the internet, already used by attackers, and has a fix. (you will decide this)
- **Why:** A long red list without an order gets ignored.
- **Cost:** Someone must decide and sign.
- **Decide differently when:** There is no fix. Then remove or shield the part.
- **Rule:** Fix it, or accept it with a name and a date.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Send one genuine and one forged mail | The records work | SPF passes for the wrong name and you believe it |
| Score the labelled mails, and count both kinds of mistake | The limits fit | A tool that blocks everything looks perfect |
| Commit a made-up secret: stopped | The check runs | It is installed on one laptop only |
| Use the narrow key for something else: refused | The rights are really small | The key can do everything, and nobody saw it |
| Scan, update, scan again | The hole is gone | The package is only on the ignore list |
| Repeat each attempt and look for its alert | You see the attack | The door is shut, but nobody hears the knocks |

## Recipe for another business

1. List who sends mail in your name. Then watch, sign, and only then become strict.
2. Teach one habit: check the wish by another way.
3. Search code and history for keys. Replace each one found.
4. For each key write down: job, owner, end date.
5. Keep a parts list, scan it at each change and every night.
6. Write alarm rules: failed name check, first use of a sleeping key.

## Say it in 30 seconds

Anyone can write our bank's name on a mail. We publish a list of our senders and a seal, so others can spot fakes. Unclear mails go to a person. Our keys open one door each and are not in the code. We have a parts list for our software. So one mistake stays small.

_Made by build.py from content/step_21.py. Change the content file, not this page._
