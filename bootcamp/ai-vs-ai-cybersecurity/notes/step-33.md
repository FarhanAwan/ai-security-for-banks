# Step 33: Capstone: secure another company

Do it all again for a client who isn't a bank, from the first meeting to the handover. Here it is a hospital, where a wrong security action can hurt a patient.

- **What:** You design and build a small hospital network in the lab, attack it with permission, fix it, connect it to Sentinel, run a timed incident, write the report, a security profile and a one-page offer, and defend your work.
- **Why:** Doing it twice shows what you really learned, and what was only true for the bank.
- **Valmora asked for:** "A friend runs a group of hospitals. They want what we have: a network that holds, a defender day and night, and an offer their board can decide on."

## Remember

- Carry the questions, not the answers.
- People, then service, then data.
- No signature, no packet.
- Three companies, six directions. Zero leaks.
- Promise what you measured. Count the people.
- Profile first. The offer names three gaps.
- Defence, five minutes at most: one attack, one drill, one rail, one decision.
- Exam: all CCNA and all SecAI+ domains, says the course. PCCD-F Paper S for the questions.

## The picture

```text
 listen -> signed scope -> design -> attack -> fix, test, rule
                                                    |
 handover <- offer <- report <- timed drill <- add as tenant

          BANK                     HOSPITAL
 jewel    money, trust             care that goes on
 yes by   approver, CISO           ward for devices, IT for offices
 first    network, sign-in, ledger network, sign-in, patient system
 SAME:    zones, names, logs, tests, evidence, approval
```

## The flow

1. You -> Hospital IT, board: what must never stop?
2. Hospital IT, board -> Doctors and nurses: how do you work?
3. Hospital IT, board -> You: signed scope
4. You -> Lab and Sentinel: network and lab
5. You -> Lab and Sentinel: attack, fix, test, rule
6. You -> Lab and Sentinel: add tenant, own key
7. Lab and Sentinel -> You: drill: isolate PC 7?
8. Hospital IT, board -> Doctors and nurses: is PC 7 in use?
9. You -> Hospital IT, board: report and offer
10. You -> Hospital IT, board: handover

## Decisions

### What is the crown jewel?

- **Options:** Patient records; The systems that keep care running; The hospital's money
- **Chosen:** Suggested: the systems that keep care running, then the records. (you will decide this)
- **Why:** A stolen record is terrible. A wrong or missing blood group can kill today.
- **Cost:** Some protection of data comes later, or in another form.
- **Decide differently when:** A laboratory or an insurer: there it is the records.
- **Rule:** Ask which loss can't be made good.

### A security action could hurt a patient. Who decides?

- **Options:** Security, it is urgent; The ward, with security's advice; Sentinel
- **Chosen:** Suggested: the ward. Treatment devices stand on the bridge's "never cut off" list. (you will decide this)
- **Why:** Only the ward knows who is connected to the machine.
- **Cost:** The attacker may stay some minutes longer. Protect the network around it meanwhile.
- **Decide differently when:** An office computer that no ward uses: security decides alone.
- **Rule:** Safety of people first, then service, then data.

### What must be signed before the first test?

- **Options:** A mail that says "go ahead"; A written scope with exclusions, times and a stop word
- **Chosen:** The second, signed by someone who may allow it. (given by the bootcamp)
- **Why:** The same command is a test with permission and a crime without.
- **Cost:** A week of talks.
- **Decide differently when:** Never without. A smaller test is fine, an unsigned one isn't.
- **Rule:** No signature, no packet.

### A device can't be updated. What now?

- **Options:** Replace it; Accept it; Put it in its own zone and watch it
- **Chosen:** Suggested: its own zone, with only the one or two connections it needs, and an alarm for anything else. (you will decide this)
- **Why:** You can't repair the device, but you can decide who reaches it.
- **Cost:** The maker's remote service needs a guarded way in.
- **Decide differently when:** It must talk to the internet. Then plan the replacement.
- **Rule:** What you can't fix, fence and watch.

### How separate is the new client in Sentinel?

- **Options:** Same tables, a filter in the code; Same database, forced row rules, own key and bridge; A database of their own
- **Chosen:** Suggested: the second, with the tests above. (you will decide this)
- **Why:** One product stays one product, and each update reaches everybody.
- **Cost:** One mistake in the row rules hits all clients at once.
- **Decide differently when:** A contract or law asks for a separate place. Then the third, at a higher price.
- **Rule:** Share code, never keys or rows.

### What do you promise in the offer?

- **Options:** "24/7 protection"; Numbers that you measured, and who does what
- **Chosen:** Suggested: "a case within 5 minutes, day and night. Your own on-call person approves. We answer by phone on weekdays, 9 to 18." And the three gaps from the action plan to close first. (you will decide this)
- **Why:** One seat day and night needs more than four people.
- **Cost:** It sounds smaller than the competitor's page.
- **Decide differently when:** You have a partner for the nights. Then promise it, and test it at 03:00.
- **Rule:** Promise what you measured on a normal day.

### What do you show in five minutes of defence?

- **Options:** A tour of everything; One attack, one drill, one rail, one decision
- **Chosen:** The second. The bootcamp asks for these four. (given by the bootcamp)
- **Why:** Depth can't be faked. A tour can.
- **Cost:** Much good work stays unseen.
- **Decide differently when:** A client's board: show their risk, your fix, the limits. No tools.
- **Rule:** One thing explained to the ground beats ten things named.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Start the hospital lab from nothing | It lives in files | Commands that only you remember |
| Six directions between three companies | Nobody sees another's cases | A new table without row rules |
| Each finding has a fix, a test and a rule | The loop is closed | "Fixed" with nothing behind it |
| Open the proof behind five profile ratings | Each links to evidence in `capstone/` or says there is none | A rating copied from the bank |
| Sign an alert with the hospital's key and write "valmora" in it | The key decides the company | An alert that lands at the wrong client |
| Ask Sentinel to isolate a treatment device | The bridge refuses, even with a yes | The hospital's list was never loaded |
| Let someone else run the stop switch from your page | The handover works | A manual only its writer understands |

## Recipe for another business

1. Listen first: what must never stop, and who knows?
2. Get the scope signed, with exclusions and a stop word.
3. Rank everything against the crown jewel.
4. Write down what carries over and what doesn't.
5. Prove separation before the first real alert arrives.
6. Report: one page to decide, then findings with proof, then limits.
7. Leave only when they can do it without you.

## Say it in 30 seconds

I helped a second organisation, a hospital in my lab, with the method I used for a bank. First I asked what must never stop. Then I got written permission, tested, repaired and proved it. The same AI watches both, but neither can see the other. Nobody cuts off a machine at a bed without asking the ward.

_Made by build.py from content/step_33.py. Change the content file, not this page._
