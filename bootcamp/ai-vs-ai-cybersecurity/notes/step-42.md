# Extra 6: AI law, risk and responsibility

Before a bank starts an AI, someone must ask: what can it do to people, which law applies, where does the data live, and who answers for it?

- **What:** The bootcamp's steps leave these out, and its book now teaches them: the EU AI Act, the OECD principles, fairness, explainability, data sovereignty, shadow AI and the roles around AI.
- **Why:** An AI can be perfectly secure and still refuse the wrong people a loan. That is also a risk, and it lands on the same desk.
- **Valmora asked for:** one page on which the security chief sees which AI is allowed, under which conditions, and who signs.

## Remember

- Sort by use, not by technology.
- EU: chat transparency since 2 August 2026, credit scoring from 2 December 2027.
- Top fine: 35 million euros or 7% of world turnover.
- Provider builds or names it. Deployer uses it.
- Residency: where. Sovereignty: whose law.
- Fair and explainable are two tests.
- Shadow AI: offer, then block.
- Exam: SecAI+ 4.1 (structures and roles), 4.2 (risks, responsible AI, shadow AI) and 4.3 (compliance), domain 4.

## The picture

```text
 prohibited      unfair social score        nobody signs
     |
 high risk       credit score of a person   board
     |           (from 2 Dec 2027)
 transparency    chat worker                AI committee
     |           (since 2 Aug 2026)
 minimal         spelling help, spam filter department

 for each: owner | data | country | supplier | next check
```

## The flow

1. Loans team -> AI risk desk: we want a scoring model
2. AI risk desk -> Loans team: five questions
3. Loans team -> AI risk desk: also customers in Italy
4. AI risk desk -> Lawyer: does EU law reach us?
5. Lawyer -> AI risk desk: written answer
6. AI risk desk: fairness test, 1,500 old loans
7. AI risk desk -> Loans team: yes, with conditions
8. Loans team -> AI risk desk: one line in the register

## Decisions

### Are we provider or deployer?

- **Options:** The supplier carries everything; Decide it for each AI, and write it down
- **Chosen:** Suggested: the second. Stay deployer where you can: no own name on the product, no big change, no new purpose. (you will decide this)
- **Why:** Under Article 25 these three can turn a user into the provider.
- **Cost:** Less freedom to adapt.
- **Decide differently when:** The model is your product. Then plan for the provider's duties.
- **Rule:** Who changes the purpose takes over the duties.

### May the AI refuse a loan alone?

- **Options:** Yes, it is faster; Only clear approvals; Never decide anything
- **Chosen:** Suggested: clear approvals, yes. Each refusal goes to a person who may overrule it. (you will decide this)
- **Why:** A wrong refusal hurts someone who can't see why. GDPR Article 22 also limits decisions made by machines alone.
- **Cost:** Staff and time.
- **Decide differently when:** The effect is small and easily undone, such as sorting letters.
- **Rule:** The harder a decision hits a person, the closer a person must stand.

### Which fairness do we measure?

- **Options:** Same approval rate for all; Same error rate for people who would pay; We removed gender, so it is fair
- **Chosen:** Suggested: show both numbers, and set the limit on the second. (you will decide this)
- **Why:** Different measures can disagree. Removing a field doesn't help if the address tells the same.
- **Cost:** You need the groups in your test data, which is sensitive too.
- **Decide differently when:** A law fixes the measure.
- **Rule:** Choose the measure before you see the result.

### Where may the data live?

- **Options:** Wherever it is cheap; By class of data; All in Pakistan
- **Chosen:** Suggested: by class. For each class, name the country, the company and the law that can reach it. (you will decide this)
- **Why:** Backups, logs and support staff abroad count too.
- **Cost:** Some good services drop out.
- **Decide differently when:** The regulator already fixes the place.
- **Rule:** Ask three things: where does it lie, who can read it, whose court can demand it?

### What do we do about shadow AI?

- **Options:** Block everything; Look away; Find it, offer an approved tool, then block
- **Chosen:** Suggested: the third, with a week in which staff may report without punishment. (you will decide this)
- **Why:** People use it because it helps.
- **Cost:** Licences, and training for all.
- **Decide differently when:** Customer data is flowing out now. Then block first.
- **Rule:** An approved way must be easier than the secret one.

### No EU customers: which rules do we follow?

- **Options:** None until a law comes; EU classes as a yardstick, NIST for the work
- **Chosen:** Suggested: the second. (you will decide this)
- **Why:** The State Bank expects to issue AI rules by March 2027: explanations, human review, fairness tests. (Not confirmed: only a deputy governor's words in Arab News.)
- **Cost:** Work without a legal duty.
- **Decide differently when:** The State Bank's text is out. Then it leads.
- **Rule:** Prepare for the duty you can already see.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Pick three AI uses from the proxy's log, look for them in the register | The register is complete | Shadow AI |
| Ask for the reason of one refusal from last month | A clerk can explain it in plain words | "The system said no" |
| Count how often staff overrule the AI | People really decide | Zero in a thousand: someone only clicks |
| Ask where last night's backup lies | Residency holds for copies too | A second country in small print |

## Recipe for another business

1. List every AI use, also the secret ones.
2. Ask what it decides, about whom, and where they live.
3. Give it a class, an owner and a signature that fits the harm.
4. Write down data, country, supplier and law.
5. Test errors by group. Keep a person for hard decisions.
6. Give the open law questions to a lawyer, in writing.
7. Set the next check.

## Say it in 30 seconds

We don't ask whether AI is good or bad. We ask what each one can do to a person. An AI that corrects letters needs little. An AI that decides about loans needs tests for fairness, a reason for each refusal and a person who can say no to it. Every AI has one name behind it.

_Made by build.py from content/step_42.py. Change the content file, not this page._
