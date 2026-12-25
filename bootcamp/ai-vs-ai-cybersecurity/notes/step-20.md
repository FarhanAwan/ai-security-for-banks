# Step 20: Endpoints

The computers that people click on: keep them healthy, give them few rights, write down what they do, test your own alarm with harmless actions, and know who may cut one off.

- **What:** You make the staff desktops report what runs on them. You allow only known programs. Then you do something harmless that looks suspicious, and time how long the alarm takes.
- **Why:** On the network you see that a computer talks. Only the computer itself can tell you which program is talking.
- **Valmora asked for:** "A teller clicked a link last month. Nothing happened, as far as anyone knows." Next time Farah, the security chief, wants to know within minutes.

## Remember

- Patch, few rights, approved programs, watch.
- Behaviour beats fingerprint.
- The record must leave the computer at once. Silence is an alarm.
- An atomic test checks the alarm, not the lock.
- Isolate: network off, power on, reports open.
- Exam: SecAI+ domain 3 (AI-assisted security), by the step's own map. Not on CCNA.

## The picture

```text
 [ desktop ]                      [ Wazuh ]        [ analyst ]
  program starts from /tmp
     |                                                 |
  auditd: who, what, when --> agent --> rule --> case--+
     |                                                 |
     |<------------- isolate: only 1517 stays ---------+
     |
  still on, memory kept, nobody else to talk to
```

## The flow

1. Staff desktop -> auditd + agent: a script in /tmp starts
2. auditd + agent: who, what, when
3. auditd + agent -> Wazuh: record, port 1517
4. Wazuh: rule fits: a finding
5. Wazuh -> Analyst: a case, with evidence
6. Analyst: normal for this person?
7. Analyst -> Wazuh: isolate hq-staff1
8. Wazuh -> auditd + agent: only the security team
9. auditd + agent -> Staff desktop: cut off, still on

## Decisions

### Allowlisting: only watch, or refuse at once?

- **Options:** Watch everywhere; Refuse everywhere; Refuse where little changes, watch elsewhere
- **Chosen:** Suggested: refuse on cash machines and teller desktops, where the list is short. In the offices watch for a month, then refuse. (you will decide this)
- **Why:** A rule that stops the salary program on day one gets switched off for ever.
- **Cost:** During that month a bad program still runs in the offices.
- **Decide differently when:** An attack is running. Then refuse now.
- **Rule:** Refuse where the list is short. Watch where it is long.

### Who may isolate a computer?

- **Options:** The AI alone; Only the security chief; It depends on the computer
- **Chosen:** Suggested: for a staff desktop, one approver on duty (step 11). A server or cash machine needs the named manager on call. Sentinel only proposes. (you will decide this)
- **Why:** One desktop too many costs an hour of work. The wrong server stops the bank.
- **Cost:** Someone must be reachable at three in the morning.
- **Decide differently when:** The harm spreads in seconds. Then allow the machine to act for desktops, with a limit on how many.
- **Rule:** Sort by what breaks if you are wrong, and write it down before the night.

### Isolate or switch off?

- **Options:** Pull the power; Cut the network, leave it on
- **Chosen:** Suggested: cut the network and keep the line to the security team. (you will decide this)
- **Why:** Memory shows what was running. Without power it is gone.
- **Cost:** The bad program still runs, alone.
- **Decide differently when:** It is encrypting files and you can't cut its network. Then pull the power.
- **Rule:** Cut the talk, keep the witness.

### Which patches come first?

- **Options:** In order of arrival; Highest score first; What is attacked now, on computers that strangers can reach
- **Chosen:** Suggested: the last one. First a small test group, then all. (you will decide this)
- **Why:** Few holes are really used. CISA, the US cyber agency, keeps a public list of them.
- **Cost:** Someone must know each computer and its versions.
- **Decide differently when:** The maker gives no more updates. Then isolate or replace.
- **Rule:** Close the door that someone is already pushing.

### May staff be administrators of their own laptop?

- **Options:** Yes, it saves calls; No; No, but for an hour on request
- **Chosen:** Suggested: no, with rights for a limited time on request. (you will decide this)
- **Why:** What the user may do, a bad program may do. An administrator can also stop the agent.
- **Cost:** More calls to the help desk.
- **Decide differently when:** Developers need more. Give them a separate machine.
- **Rule:** Rights are for a task and a time, not for a person.

### A test wasn't caught. What now?

- **Options:** Leave it out of the report; Record the gap, write a rule, repeat
- **Chosen:** Record it, write the rule, run the same test again. (given by the bootcamp)
- **Why:** A gap you know is work. A gap you hide is a risk.
- **Cost:** The report looks worse at first.
- **Decide differently when:** The technique is impossible on your computers. Then note the reason.
- **Rule:** A missed test is a finding, not a shame.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| One harmless test starts, and a case appears within minutes | The whole chain works | An agent that is installed but not registered with Wazuh |
| A normal hour of work: no alarm | People can live with it | A rule that everybody learns to ignore |
| An approved program starts, an unapproved one doesn't (or is logged) | The mode from your decision is on | Allowlisting in watch mode that everybody believes is on |
| Stop the agent: an alarm for silence | Switching it off doesn't help | A dead agent that looks like a quiet day |
| Isolate `hq-staff1`: its neighbour and the servers don't answer, reports still arrive | The cut is complete, and you still see | A cut only at the router |
| Lift the isolation, work again | There is a way back | Fear of ever using it |

## Recipe for another business

1. List the computers. What isn't listed isn't protected.
2. Update, and take away administrator rights.
3. Send records off the computer at once.
4. Learn what normal looks like.
5. Test your alarm with harmless actions, each with a number.
6. Write down who may isolate what.
7. Practise the cut and the way back.

## Say it in 30 seconds

Attackers often begin at a normal desk. So each desk computer gets updates, has few rights, starts only known programs, and reports what it does. We test the alarm ourselves with harmless actions. And it is written down who may cut a computer off, at any hour, and how it gets back.

_Made by build.py from content/step_20.py. Change the content file, not this page._
