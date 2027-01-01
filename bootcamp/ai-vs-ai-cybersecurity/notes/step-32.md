# Step 32: Incident response and governance

Lead a bad day from first alarm to last report: stop the harm, keep the evidence, bring the bank back, tell the right people on time. Then prove it to an auditor.

- **What:** A plan for the bad day, a switch that turns off online banking, a timed drill, draft notices, a review without blame, each protection linked to a standard and to proof, and a security profile: today, target, gaps.
- **Why:** On the day nobody has time to decide who decides.
- **Valmora asked for:** "The rival bank needed three days to say what happened. I want to know in an hour, tell the regulator on time, and show any auditor our controls work."

## Remember

- Contain, eradicate, recover, learn. Evidence and messages run beside it.
- Disconnect, don't switch off. Unless it encrypts and can't be disconnected.
- Restore what the others stand on, from a checked copy.
- Notice: known, unknown, next message.
- No proof? Say so, with owner and date.
- Profile: today, target, gap, plan.
- Exam: SecAI+ domains 3 (AI-assisted security) and 4 (governance, risk and compliance). PCCD-F Paper S.

## The picture

```text
 02:10     02:15      02:25        03:00        later
 ALARM --> lead ----> app OFF ---> evidence --> clean --> restore --> open
            |         branches ON  hash, log    way in    checked     same
            |                                   closed    copy        people
            +--> phone tree --> first notice ----------> final report
                                "we know / we don't"
```

## The flow

1. IT and Sentinel -> Incident lead: 02:10 money leaves by the app
2. Incident lead -> IT and Sentinel: I lead. Note every step
3. Incident lead -> CISO, legal, business: close the app? yes
4. Incident lead -> IT and Sentinel: switch on, server isolated
5. IT and Sentinel -> Incident lead: memory, disk, hashes
6. CISO, legal, business -> Regulator, customers: first notice
7. Incident lead -> IT and Sentinel: remove the way in
8. IT and Sentinel -> Incident lead: restored and checked
9. Incident lead -> CISO, legal, business: open the app again?
10. CISO, legal, business -> Regulator, customers: final report

## Decisions

### Who may turn off online banking, and when?

- **Options:** Only the chief executive; The incident lead alone; The lead with one business owner, or alone after 10 minutes
- **Chosen:** Suggested: the third, if money leaves or an attacker holds the server. (you will decide this)
- **Why:** At night one chief may not answer. One technician shouldn't carry the cost of a closed bank alone.
- **Cost:** Sometimes you close for nothing. Work out the price per hour before, and write it into the plan.
- **Decide differently when:** A small firm has one decision maker. Then name a deputy.
- **Rule:** Decide who decides while nothing is burning.

### Cut the attacker off now, or watch and collect first?

- **Options:** Cut at once; Watch first; It depends on the harm
- **Chosen:** Suggested: cut at once while money or data is being lost. In a hospital, ask the ward first (step 33). Otherwise take up to an hour to learn how far they are. (you will decide this)
- **Why:** If you cut one machine and miss two, they know that you know. NIST also warns: waiting can let them get further.
- **Cost:** Cutting early may hide the full size.
- **Decide differently when:** Police ask you to wait. That is a decision for lawyers and the chief.
- **Rule:** Harm first, then evidence, then comfort.

### Disconnect the machine or switch it off?

- **Options:** Power off; Disconnect, keep power; Reinstall
- **Chosen:** Suggested: disconnect. (you will decide this)
- **Why:** Memory holds running programs, keys and connections. Power off destroys it.
- **Cost:** The malware goes on working on that machine.
- **Decide differently when:** It is encrypting files and you can't disconnect it. Then switch it off, as CISA, the US cyber agency, says.
- **Rule:** First take what disappears by itself.

### In which order does the bank come back?

- **Options:** The easiest first; Who shouts loudest; By need, agreed before
- **Chosen:** Suggested: network, sign-in and names, core accounts, payments and ATMs, branches, app, the rest. (you will decide this)
- **Why:** The app is useless without accounts, and accounts without sign-in. Dependencies come before importance.
- **Cost:** The list needs a yearly talk with each department.
- **Decide differently when:** Salary day or a holiday changes the order.
- **Rule:** Restore what the others stand on.

### Which backup do you trust?

- **Options:** The newest; One from before the break-in, checked; Pay the ransom
- **Chosen:** Suggested: the second, from a copy that the attacker couldn't reach. (you will decide this)
- **Why:** **Ransomware** encrypts files and asks for money. Many kinds look for your backups first. And the newest one may hold the attacker's tools.
- **Cost:** You lose the time between. Transactions must be entered again.
- **Decide differently when:** No clean copy exists. Then rebuild the system and bring back only data.
- **Rule:** A backup you have never restored is a hope.

### When do you tell the regulator and the customers?

- **Options:** When you know everything; Early, with facts marked as known or open
- **Chosen:** Suggested: early. For a bank in Pakistan plan for 48 hours: to the State Bank after a breach with lost money or stolen data, or an outage of more than two hours (framework of 2017), and to customers whose data leaked (circular of 2018). The national CERT Rules of 2023 say one hour, to the national CERT and the sector's CERT. Ask a lawyer if that binds your bank. (you will decide this)
- **Why:** Silence looks like hiding. And customers can protect themselves.
- **Cost:** You will correct yourself once or twice.
- **Decide differently when:** A lawyer names a newer rule.
- **Rule:** Say what you know, what you don't, and when you write again.

### Where does the AI belong in your governance?

- **Options:** In an AI policy nobody reads; In the same risk list as everything else
- **Chosen:** Suggested: the same list: owner, limits, error rate, stop switch, supplier. (you will decide this)
- **Why:** "The AI did it" is no answer for a regulator. A person owns the result.
- **Cost:** The owner must understand its limits.
- **Decide differently when:** A client sells AI itself. Then look at ISO/IEC 42001, a standard for managing AI.
- **Rule:** Every machine that decides has a person who answers for it.

### How do you set a target that you can defend?

- **Options:** 5 everywhere; What the risk needs, with a reason
- **Chosen:** Suggested: the second. Fill in the targets yourself, before you ask the agent. It may challenge them, not change them. (you will decide this)
- **Why:** The step says a target isn't always 5: fit it to the risk, the regulator's rules and what the bank can pay for.
- **Cost:** One line of reason per outcome.
- **Decide differently when:** The regulator names the level.
- **Rule:** A target without a reason is a wish.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Press the switch, with a session already open | The app is off, also for the thief | Only new connections are blocked |
| A branch works while the switch is on | You closed one door, not the bank | A hidden dependency |
| Pick five answers for the auditor and open the proof | The link shows what the answer says | "Yes" with a policy behind it |
| Open the proof behind five profile ratings | Each rests on a file or says "no evidence", in all six functions | A rating from memory |
| Restore one server on an empty network, with a clock | Your promise about hours is true | A backup without its key |
| Hash the evidence again | Nothing changed | Somebody opened the original |

## Recipe for another business

1. One page: who leads, who writes, who decides, phone numbers on paper.
2. One switch per customer service, tested twice a year.
3. A list of what comes back first, with hours.
4. One backup copy out of reach, one restore each quarter.
5. Draft notices, with gaps for the facts.
6. After each drill: three changes with name and date.

## Say it in 30 seconds

One named person leads. We close only the service under attack, so branches keep working. We save the traces before we repair. We bring things back in an agreed order, from a copy the attacker couldn't reach. We tell the regulator and customers early. For every protection we show proof, and we know our gaps.

_Made by build.py from content/step_32.py. Change the content file, not this page._
