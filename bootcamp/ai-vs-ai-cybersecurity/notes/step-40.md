# Extra 4: Services and management, the missing half

One change night in the bank: an admin at home logs in safely, changes forty routers, moves a website to a new server, and in the morning the log can tell who did what.

- **What:** What CCNA tests, the bootcamp's steps leave out and its book now teaches: the DNS records, TACACS+ and RADIUS, SFTP and SCP, the two kinds and two modes of IPsec, reading syslog messages, and Ansible.
- **Why:** Each is easy alone. A change night needs all of them, in the right order.
- **Valmora asked for:** "On Saturday the website moves and all branch routers get a new log server. On Monday the auditor wants to see who typed what."

## Remember

- A, AAAA: address. CNAME: alias. MX: mail, smallest first. NS: who answers. PTR: the way back.
- TACACS+: TCP 49, each command. RADIUS: UDP 1812 and 1813, one answer.
- Tunnel mode hides the addresses, transport mode doesn't.
- Priority = facility x 8 + severity. 0 is worst.
- Playbook: state, one device first, second run `changed=0`.
- Exam: CCNA 4.1, 4.2, 4.4, 4.5, 5.5, 5.6, and infrastructure as code from 5.3.

## The picture

```text
 one packet, two modes            ( ) = encrypted

 before      [ IP: pc -> server ][ TCP ][ data ]
 transport   [ IP: pc -> server ][ ESP ]( TCP, data )
 tunnel      [ IP: gateway -> gateway ][ ESP ]( IP: pc -> server, TCP, data )

 one message

 <189>  =  23 x 8  +  5
           local7     notice
```

## The flow

1. Laptop at home -> Head office: IKE: certificate and login
2. Head office -> Laptop at home: tunnel up, inside address
3. Laptop at home -> Head office: SSH: start the playbook
4. Head office -> Branch router: SSH as netops2
5. Branch router -> TACACS+ and log servers: TACACS+: who is it, what may they?
6. TACACS+ and log servers -> Branch router: pass, may change logging
7. Head office -> Branch router: copy of old config, new line
8. Branch router -> TACACS+ and log servers: syslog: level 5, netops2
9. Branch router -> Head office: changed: 1, failed: 0
10. Head office: last: change A and AAAA

## Decisions

### TACACS+ or RADIUS for managing devices?

- **Options:** RADIUS for all; TACACS+ for all; TACACS+ for admins, RADIUS for users and Wi-Fi
- **Chosen:** Suggested: the third. (you will decide this)
- **Why:** Users need one yes at the door. Admins need a yes for each dangerous command.
- **Cost:** Two services to run.
- **Decide differently when:** A small network with three admins. RADIUS is enough.
- **Rule:** At the door ask who. At the drawers ask what.

### What if the TACACS+ server is dead?

- **Options:** Nobody gets in; Everybody gets in; One local emergency user
- **Chosen:** Suggested: two servers, and one sealed user per router. (you will decide this)
- **Why:** You need the router most when the network is broken.
- **Cost:** Forty secrets to keep and change.
- **Decide differently when:** You can reach the device's console by another way.
- **Rule:** Try the spare key before you need it.

### What may an admin reach from home?

- **Options:** The whole bank; Only the admin desktop
- **Chosen:** Suggested: only the admin desktop, with a second sign-in step. (you will decide this)
- **Why:** A tunnel also brings in whatever sits on the laptop.
- **Cost:** One more hop.
- **Decide differently when:** Never widen it for comfort.
- **Rule:** A tunnel makes the line safe, not the visitor.

### When does the DNS record change?

- **Options:** First; Last, with a short TTL set the day before
- **Chosen:** Suggested: last. Keep the old server running until the old TTL has passed. (you will decide this)
- **Why:** The old answer lives on in other people's memory.
- **Cost:** Two servers for some days.
- **Decide differently when:** Both servers can work side by side.
- **Rule:** Shorten the memory before you change the fact.

### By hand, or with Ansible?

- **Options:** By hand; A script with commands; A playbook with the wanted state
- **Chosen:** Suggested: the playbook, from Git, after a review (step 7). (you will decide this)
- **Why:** It can run twice without harm, and the file shows what was done.
- **Cost:** A mistake reaches all forty too. So one first.
- **Decide differently when:** One device, once.
- **Rule:** Describe the goal, not the keystrokes.

### Which log messages wake someone?

- **Options:** Everything up to level 3; Chosen events, whatever their level
- **Chosen:** Suggested: both. A configuration change outside the change night is only level 5, but it wakes someone. (you will decide this)
- **Why:** Severity describes the device's health. An attacker makes healthy changes.
- **Cost:** Someone must keep the list.
- **Decide differently when:** You have no change times yet. Define them first.
- **Rule:** The number says how sick the device is, not how dangerous the event is.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Stop the TACACS+ server and log in as the emergency user | The spare key works | A lockout on the worst day |
| Try a forbidden command as a junior admin | Rights are checked, refusals logged | Everybody has full rights |
| Run the playbook twice: the second says "changed: 0" | It describes a state | Abbreviated commands |
| Look up A, AAAA and PTR on two DNS servers | All records moved | The forgotten AAAA |
| Record the line: only ESP or UDP 4500 | The traffic is in the tunnel | A route that goes round it |

## Recipe for another business

1. Write the wanted state in a file.
2. Rehearse it, then change one device.
3. Named logins, checked by a server, with one spare key.
4. Copy files only through SSH, and check the fingerprint.
5. Change names last.
6. Read the log as the auditor will.

## Say it in 30 seconds

On a change night nobody types into forty routers any more. An admin comes in through an encrypted line, a central server checks who they are and what they may do, and a tool makes the same small change everywhere, one router first. Everything is written down with a name. At the end we move the website's sign to the new address.

_Made by build.py from content/step_40.py. Change the content file, not this page._
