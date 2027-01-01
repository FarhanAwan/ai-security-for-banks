# Step 01: How networks work, and Cisco IOS

Watch one web page travel through a small bank's network, packet by packet. Then set up the routers so that only named people can manage them, over an encrypted line.

- **What:** You record real network traffic and find out what each part is for. Then you give four routers a name, a warning text, named users and SSH, and you save it.
- **Why:** Attacks and defences both show in packets. If you can read them, you can check what an AI says about them.
- **Valmora asked for:** "When a customer opens our app, what actually crosses the wire?" The answer must come from a recording, not from memory.

## Remember

- MAC: next stop. IP: final goal. Port: which program.
- SYN, SYN-ACK, ACK, then data.
- At a router the outer envelope is new, the IP stays (without NAT).
- Running is memory, startup is disk. Test, then save.
- Hide the login first, then lock it, then put names on it.
- Exam: CCNA domains 1 (infrastructure and connectivity) and 4 (services and security).

## The picture

```text
 desktop ---------------> ROUTER ---------------> web server

 [ MAC to: router   ]            [ MAC to: web server ]  new
 [ IP to: 10.66.2.10  ]          [ IP to: 10.66.2.10  ]  same
 [ port to: 443     ]            [ port to: 443       ]  same
 [ content          ]            [ content            ]  same
```

## The flow

1. Staff desktop -> Router: ARP to all: who is 10.66.1.1?
2. Router -> Staff desktop: I am, MAC ends in :01
3. Staff desktop -> Router: DNS: where is web.valmora.lab?
4. Router -> Staff desktop: 10.66.2.10
5. Staff desktop -> Router: TCP SYN for 10.66.2.10
6. Router -> Web server: same IP packet, new envelope
7. Web server -> Router: SYN-ACK
8. Router -> Staff desktop: SYN-ACK, new envelope
9. Staff desktop -> Router: ACK, then ClientHello
10. Router -> Web server: from now on: unreadable

## Decisions

### What does the login text say, and what does it hide?

- **Options:** A friendly welcome with the bank's name and the device; A short warning without details; Nothing
- **Chosen:** Suggested: "Authorised use only. Activity is recorded." (you will decide this)
- **Why:** Model, version, site or an admin's name help an attacker. A clear warning removes the excuse "I didn't know".
- **Cost:** On the wrong router, you notice it only after login.
- **Decide differently when:** The bank's lawyers want a fixed text. Use theirs.
- **Rule:** Say what is forbidden, not what you are.

### How do admins reach a device?

- **Options:** Telnet; SSH; A website open to the internet
- **Chosen:** SSH only. (given by the bootcamp)
- **Why:** Telnet shows the password to anyone who records the traffic.
- **Cost:** Keys must be made and kept.
- **Decide differently when:** An old device knows only Telnet. Keep it on a closed network and replace it soon.
- **Rule:** What you use to control a system needs better protection than the system's normal traffic.

### One shared admin login, or one for each person?

- **Options:** One shared login; One for each person
- **Chosen:** One for each person, with a generated password. (given by the bootcamp)
- **Why:** The record shows a name. When someone leaves, you close one login.
- **Cost:** More users on each device. With 40 branches, keep them in one place (step 4).
- **Decide differently when:** One sealed emergency account is fine, if each use sets off an alarm.
- **Rule:** A shared login has no owner, so nobody did it.

### From where may someone manage the routers?

- **Options:** From anywhere; From inside the bank; From one management network
- **Chosen:** Suggested: from one place inside, here the admin desktop. (you will decide this)
- **Why:** In the FortiGate case, the open login page was the way in.
- **Cost:** Work from home needs an extra, safe way into the bank first.
- **Decide differently when:** A cloud service manages the device. Then add a second sign-in step.
- **Rule:** First hide the door, then lock it.

### When do you believe what the AI says about a capture?

- **Options:** When it sounds right; When it names the field and you find it
- **Chosen:** Each claim needs its field. You check at least five yourself. (given by the bootcamp)
- **Why:** A wrong explanation can read well too.
- **Cost:** Time.
- **Decide differently when:** The answer changes nothing and can be undone.
- **Rule:** No evidence, no claim.

### When do you save a change?

- **Options:** At once; After testing
- **Chosen:** Suggested: change, test from a **second** login, then save. (you will decide this)
- **Why:** If you lock yourself out, a restart brings back the old, working set-up. A saved mistake stays.
- **Cost:** Forget to save, and a power cut takes the change away.
- **Decide differently when:** A tool applies reviewed files (step 7).
- **Rule:** Keep the way back open until you know that the new way works.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Log in by SSH as a named user, on all four routers | The safe way works | You block Telnet and yourself too |
| Try Telnet: refused | The unsafe way is closed | SSH was added, but Telnet still answers |
| Compare the configuration before and after `lab/up.sh --restart br1-rtr` | It was saved (addresses and SSH aren't) | A change that lives only in memory |
| Branch 3 from blank, AI closed: lab-form commands, then the tests | You know the commands and their proof | Only the agent knows them |
| `lab/down.sh`, `lab/up.sh --servers`, both scripts, log in again | Your restore script is complete | Users or SSH that existed only in the old container |

## Recipe for another business

1. Say the question first: who talks to whom, by which door?
2. Record a short piece of traffic. It may hold personal data, so ask first.
3. Follow it from the outside in: MAC, IP, port, content.
4. Ask for the field behind each claim.
5. For each device: named users, encrypted login, one place to manage from.
6. Test, save, restart, test again.

## Say it in 30 seconds

When you open the bank's app, your message is packed into several envelopes. One says which device is next, one says which computer it is for, one says which program should get it. Routers read them and pass it on. I can record that and show you each step. And I make sure that only named people, over an encrypted line, can change those routers.

_Made by build.py from content/step_01.py. Change the content file, not this page._
