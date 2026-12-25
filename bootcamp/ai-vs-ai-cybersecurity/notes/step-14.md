# Step 14: See everything, then think like an attacker

Bring all logs to one place, let Sentinel read them through a line that only goes out, and decide on paper which attack to stop first.

- **What:** You connect every machine to one log system, follow a scan from the attacker to a Sentinel case, write a small program that carries alerts out of the lab, and draw how the bank could be robbed.
- **Why:** Each machine sees one small piece. An attack shows itself only when the pieces lie side by side.
- **Valmora asked for:** one place where everything is seen, a worker that reads it all night, and a ranked list of what to repair first.

## Remember

- Agent, syslog, sensor: three ways into one SIEM.
- Send logs away at once. Silence is an alarm too.
- Label and AI are opinions. The raw event decides.
- The bridge asks and sends. It never listens.
- Sign the exact bytes. The checker can't sign.
- Tree: goal, ways, stops / sees / nothing.
- Exam: CCNA domain 4, SecAI+ domains 1 and 3.

## The picture

```text
 attacker:  Recon ---> Get in ---> Stay in ---> Steal
 defender:  Prevent -------> Detect -------> Respond

              STEAL MONEY FROM ACCOUNTS
             /            |             \
     stolen login    tricked staff    insider pays
      T1110           T1566            T1078
     stops: code     stops: ?         stops: 2 people
     sees: logins    sees: mail log   sees: nothing!
```

## The flow

1. Kali -> Suricata: scan crosses the router
2. Suricata: a rule matches
3. Suricata -> Wazuh: agent ships the line
4. Wazuh: finding, perhaps a wrong label
5. Lab bridge -> Wazuh: anything new?
6. Wazuh -> Lab bridge: finding 9f2
7. Lab bridge -> Sentinel: signed, over HTTPS
8. Sentinel -> Lab bridge: accepted
9. Sentinel: case filed and explained

## Decisions

### Where do the logs live?

- **Options:** On each machine; In one central place, sent at once
- **Chosen:** Central, in a network of its own. (given by the bootcamp)
- **Why:** The attacker can delete only what is on their machine. And patterns need all pieces.
- **Cost:** Storage, and one system that knows everything. Protect it like the vault.
- **Decide differently when:** One single computer. Even then, keep a copy elsewhere.
- **Rule:** A log that the attacker can delete is not evidence.

### Which sources come first?

- **Options:** Everything; What your worst attacks would touch
- **Chosen:** Suggested: logins, admin actions, changes to logs, traffic at the edge. (you will decide this)
- **Why:** Take each branch of your attack tree and ask: which log would show it? No answer means a missing source.
- **Cost:** Some traces are missing at first. List them.
- **Decide differently when:** A law names what you must keep, and for how long.
- **Rule:** Collect to answer a question, not to fill a disk.

### In which direction does the lab talk to the cloud?

- **Options:** The cloud calls in; The lab calls out
- **Chosen:** Out only. (given by the bootcamp)
- **Why:** What doesn't listen can't be knocked at. The client opens no door in the firewall.
- **Cost:** The cloud must wait until the bridge asks.
- **Decide differently when:** Answers must come in milliseconds. Then a guarded way in may be right.
- **Rule:** Let the protected side start every conversation.

### One shared secret, or a key pair, for the signature?

- **Options:** Shared secret (HMAC); Key pair (Ed25519)
- **Chosen:** Suggested: a key pair, one for each client's bridge. (you will decide this)
- **Why:** If the cloud leaks, the thief finds only the public half and can't pretend to be the bridge.
- **Cost:** Two languages must agree on it. So test both with the same examples.
- **Decide differently when:** Both ends belong to one team and one server.
- **Rule:** The one who only checks should not be able to sign.

### Do you trust the label, the AI or the raw event?

- **Options:** The SIEM's label; The AI's explanation; The raw event
- **Chosen:** The raw event decides. Correct the rule and note Sentinel's mistake. (given by the bootcamp)
- **Why:** Label and explanation are opinions about the event. Both can be wrong.
- **Cost:** You must learn to read raw lines.
- **Decide differently when:** For a first sorting of hundreds, labels are fine.
- **Rule:** Go back to the first record before you act.

### Which three risks do you stop first?

- **Options:** The loudest in the news; The most frequent alerts; Big damage and easy for the attacker
- **Chosen:** Suggested: score damage and ease from 1 to 3, multiply, then look which fix cuts the most branches. (you will decide this)
- **Why:** One fix, such as a second login step, can close several trees at once.
- **Cost:** The numbers are estimates. Write down why.
- **Decide differently when:** A hole is being used right now.
- **Rule:** Cut the branch that carries the most leaves.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Scan from Kali: a case in under five minutes | The whole chain works | Each part works, but one waits for the next |
| Delete a log: an alert | Someone notices covered tracks | The folder is watched, but `.log` names are ignored |
| Try to connect to the bridge from Kali: refused | No way in | A test port that somebody forgot |
| Go signs, TypeScript checks, same examples | Both agree on each byte | A letter outside ASCII is written differently |
| Stop one agent: somebody is told | Silence is seen | A dead source looks like a quiet day |

## Recipe for another business

1. Name three things that must never happen.
2. Draw all ways to each one.
3. Give each end a name from ATT&CK.
4. Write beside it: what stops it, which log shows it?
5. Collect these logs centrally, with the same clock.
6. Attack yourself in the lab. Did the alert come, and with the right name?
7. Rank by damage and ease. Repair three.

## Say it in 30 seconds

Every machine keeps a diary. I bring all diaries to one place, because an attack shows only when you read them together, and because an attacker can't delete a copy that is already gone. A small program sends the alarms out to our AI worker, and nothing can come in that way. Then I draw how a thief would rob the bank and repair the three easiest and worst ways first.

_Made by build.py from content/step_14.py. Change the content file, not this page._
