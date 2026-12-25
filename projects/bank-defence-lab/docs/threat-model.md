# Threat model: The way to the payment system

<!-- written by threat/threat.py from threat-model.yml. Change that file, not this one. -->

**The attacker's goal:** A false payment order is paid.  
**Owner:** Saba, head of security. **Date:** 2026-12-25. **It describes:** the practice bank in net/, as scanned on 25 December 2026.

Everything here is invented: bank, people and passwords. The way was tested only inside the sealed practice bank.

## Permission and scope

| | |
|---|---|
| System | the practice bank in BankLab (a copy with invented data, never the live bank) |
| Goal | find what runs in the server and payment zones and compare it with bank.yml |
| Approved by | Saba, head of security |
| Tester | the new security engineer |
| Valid | 2026-12-25 to 2027-12-31 |
| Scans start from | staff1, logs |
| Allowed targets | 10.66.20.0/24, 10.66.30.0/24 |
| Excluded | 10.66.50.0/24 (guests bring their own phones, and those don't belong to the bank); 10.66.255.0/24 (a fault on the lines between the routers would stop all branches) |
| Never | flooding, guessing passwords, changing or copying data |
| If something breaks | call Rehan (network), then stop everything with "python3 bank.py down" |

## What is worth something

- **payment orders**: a false one costs money at once
- **the account web-orders**: the payment program believes everybody who has it
- **the log server**: whoever owns it can delete the traces

## The data flow

A thick arrow crosses a border between two zones.

```mermaid
flowchart LR
  staff1 ==>|"a member of staff enters a payment (80)"| web
  web ==>|"the web server sends the payment order (8443)"| pay
  admin1 ==>|"the database admin repairs data (1433)"| pay
  cam1 ==>|"a camera sends its messages (514)"| logs
```

## Six questions (STRIDE)

| | Where | Question | Answer | Why |
|---|---|---|---|---|
| Spoofing | web to pay | Can somebody else say "I am the web server"? | **gap** | every machine in the server zone reaches port 8443 |
| Tampering | web to pay | Can somebody change the amount on the way? | **gap** | the practice bank sends orders without encryption or signature |
| Repudiation | pay | Can somebody say later "I never sent this order"? | **gap** | the payment program notes an address and no person |
| Information disclosure | logs | Does something here give away a secret? | **gap** | the forgotten page shows the password of web-orders |
| Denial of service | pay | What happens to customers if this machine stops? | **gap** | there is one payment machine and no second one |
| Elevation of privilege | staff1 to web | Can a member of staff get the rights of the web server? | **ok** | staff reach only ports 80 and 445, but the page itself is not tested yet (lesson 9) |

## The way, step by step

Numbers from MITRE ATT&CK 20.2, checked on 2026-12-25.

### 1. A member of staff opens a false attachment. Somebody outside now controls the laptop.

[T1566 Phishing](https://attack.mitre.org/techniques/T1566/) (Initial Access), from `outsider` to `staff1`. Damage 1, ease 3.

- **Stops it (planned):** mail protection and a second way to ask "did you send this?". Planned: lesson 11.
- **Shows it (planned):** the laptop opens connections that it never opened before. Planned: lesson 13.

### 2. The laptop knocks at the doors of the servers to see what answers.

[T1046 Network Service Discovery](https://attack.mitre.org/techniques/T1046/) (Discovery), from `staff1` to `logs`. Damage 1, ease 3.

- **Stops it (works):** the firewall shows staff only ports 80 and 445 of the server zone and nothing of the payment zone. Proof: scan.py staff1, sample/staff1.xml.
- **Shows it (tested):** one sender knocks at 20 or more closed doors. Proof: signs.py, ALARM for the scan and quiet for a normal visit. It only watches while we run it.

### 3. On the log server a forgotten test page answers. Its settings file shows the password of web-orders.

[T1552.001 Credentials In Files](https://attack.mitre.org/techniques/T1552/001/) (Credential Access), from `staff1` to `logs`. Damage 3, ease 3.

- **Stops it (tested):** stop the page. Proof: forgotten.py repair, then doors: staff1 to logs 80 is refused.
- **Stops it (planned):** change the password of web-orders because it was readable for years. Planned: the first repair below, today.
- **Shows it (tested):** the inventory reports a door that nobody listed. Proof: inventory.py, NOT LISTED logs 80/tcp. Nobody runs it every week yet.

### 4. The old program behind the page has a weakness. The attacker takes over the log server. (On paper only. We attack nothing.)

[T1210 Exploitation of Remote Services](https://attack.mitre.org/techniques/T1210/) (Lateral Movement), from `staff1` to `logs`. Damage 3, ease 2.

- **Stops it (tested):** a program that doesn't run can't be attacked. Proof: forgotten.py repair.
- **Stops it (planned):** a repair order that starts with what can be reached. Planned: lesson 8.
- **Shows it (planned):** the log server starts a program or a connection that it never needed. Planned: lesson 13.

### 5. The attacker talks from the log server to the payment program and signs in as web-orders.

[T1078 Valid Accounts](https://attack.mitre.org/techniques/T1078/) (Privilege Escalation), from `logs` to `pay`. Damage 3, ease 3.

- **Stops it (tested):** the firewall lets only the web server through and not the whole server zone. Proof: forgotten.py repair, then doors: logs to pay 8443 is silent.
- **Stops it (planned):** the web server proves who it is with a certificate, because a neighbour in the same zone can take its address. Planned: no lesson yet. We tried it: with the address of the web server the log server got through.
- **Shows it (tested):** a packet to the payment program from any other server is written down as "not-the-web-server". Proof: forgotten.py repair, the counter of the new rule.

### 6. A false payment order goes out, and it is paid.

[T1657 Financial Theft](https://attack.mitre.org/techniques/T1657/) (Impact), from `logs` to `pay`. Damage 3, ease 2.

- **Stops it (planned):** a second person approves every order above a limit. Planned: lessons 15 and 17.
- **Shows it (planned):** an order without a matching entry on the web server. Planned: lesson 16.

### 7. The attacker deletes the log files on the log server, so nobody can say what happened.

[T1685.006 Clear Linux or Mac System Logs](https://attack.mitre.org/techniques/T1685/006/) (Defense Impairment), from `logs` to `logs`. Damage 2, ease 3.

- **Stops it (planned):** a second copy of the logs in a zone that the servers can only write to. Planned: lesson 13.
- **Shows it (planned):** an alarm when the log server is silent or a log gets shorter. Planned: lesson 13.

## Overview

| Step | Damage x ease | Stop | Sign |
|---|---|---|---|
| 1. T1566 | 3 | planned | planned |
| 2. T1046 | 3 | works | tested |
| 3. T1552.001 | 9 | tested | tested |
| 4. T1210 | 6 | tested | planned |
| 5. T1078 | 9 | tested | tested |
| 6. T1657 | 6 | planned | planned |
| 7. T1685.006 | 6 | planned | planned |

## The first three repairs

| Step | What | Who | Until | Why |
|---|---|---|---|---|
| 3 | Stop the old page and change the password of web-orders | Rehan | today | it cuts steps 3 and 4, and the old password may already be copied |
| 5 | Change the line "servers, payments, 8443" so that it names only the web server | Rehan | this week | the reason in zones.csv speaks of the web server and the rule opens the door for all servers |
| 7 | Send a second copy of the logs to another zone | Saba decides | next month | without it nobody can prove anything about the other steps |
