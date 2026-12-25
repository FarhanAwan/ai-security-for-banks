# Step 04: Wireless and network access

A wall socket and a Wi-Fi signal are doors. In this step the network asks "who are you?" before it opens them.

- **What:** Staff computers must sign in before the switch lets them onto the network. Cash machines can't sign in, so their sockets accept one known device. For the branches you write a Wi-Fi design and check it yourself.
- **Why:** Most firewalls look at traffic after a device is inside. This is the question before that: may it come in at all?
- **Valmora asked for:** a network that asks who you are, and branch Wi-Fi where a guest can never reach a teller.

## Remember

- Device asks, switch holds the door, RADIUS decides.
- Test the no.
- Protect: silent. Restrict: log. Shutdown: port off.
- Personal: one password. Enterprise: one sign-in each.
- Can't sign in? Tight zone.
- Exam: the step says CCNA domain 2. Cisco's v2.0 list puts port security in domain 4 and Wi-Fi principles in domain 1.

## The picture

```text
 desktop --- EAPOL ---> SWITCH --- RADIUS ---> server
 (supplicant)       (authenticator)          (decides)
                         |
              yes ------ + ------ no
               |                   |
           staff VLAN         blocked, or
                              quarantine: help desk only

 cash machine -> port with one MAC -> tight zone
```

## The flow

1. Staff desktop -> Switch: EAPOL-Start: I am here
2. Switch -> Staff desktop: who are you?
3. Staff desktop -> Switch: staff01
4. Switch -> RADIUS server: RADIUS Access-Request
5. RADIUS server -> Switch: Access-Challenge
6. RADIUS server -> Switch: Access-Accept, VLAN 10
7. Switch: open the port
8. RADIUS server -> Switch: or: Access-Reject
9. Switch: stay shut, or quarantine

## Decisions

### What happens to a device that fails the sign-in?

- **Options:** Blocked; A quarantine network
- **Chosen:** Suggested: staff ports go to a quarantine that reaches only the help desk page. Cash machine ports are blocked. (you will decide this)
- **Why:** A teller with an expired password can get help. A stranger gets one harmless page.
- **Cost:** One more network to guard.
- **Decide differently when:** Nobody can work the help desk, or the room is public. Then block.
- **Rule:** A refusal may lead to help, never to anything of value.

### One password for all, or a sign-in for each person?

- **Options:** One shared Wi-Fi password; Each person signs in
- **Chosen:** Staff: WPA3-Enterprise. Guests: WPA3-Personal, in their own network. (given by the bootcamp)
- **Why:** When someone leaves, you close one account. With a shared password you change every device, so nobody does it.
- **Cost:** A server, accounts and certificates.
- **Decide differently when:** A shop with three people. Change the password when one leaves.
- **Rule:** A secret that everyone knows proves nothing about anyone.

### Where does the yes or no come from?

- **Options:** A list in each switch; One central server
- **Chosen:** One RADIUS server for switches and Wi-Fi. (given by the bootcamp)
- **Why:** One change counts everywhere, and all sign-ins stand in one log.
- **Cost:** If the server is down, nobody new gets in.
- **Decide differently when:** One switch, five people.
- **Rule:** Enforce at every door, decide in one place.

### What if the RADIUS server doesn't answer?

- **Options:** Let everybody in; Let nobody in; A small emergency network
- **Chosen:** Suggested: two servers. If both are silent, devices that are already in stay, and new ones wait. (you will decide this)
- **Why:** "Let everybody in" means: stop the server and you are inside.
- **Cost:** A second server, and angry calls on a bad morning.
- **Decide differently when:** Waiting hurts people, as in a hospital. Then a small network with only the vital system.
- **Rule:** Plan the day the judge is absent, or an attacker plans it for you.

### How do you protect a socket whose device can't sign in?

- **Options:** Nothing; Port security; Port security and a tight zone
- **Chosen:** One MAC per port, shut on a stranger. Suggested: also let this VLAN reach only the machines' own server. (given by the bootcamp)
- **Why:** Port security stops the careless plug-in. A copied MAC passes, so the zone must limit the damage.
- **Cost:** A stranger can put a cash machine out of service on purpose.
- **Decide differently when:** The device can hold a certificate. Then use 802.1X.
- **Rule:** If a device can't prove who it is, limit what its place can do.

### Does branch Wi-Fi need head office to work?

- **Options:** All traffic through the controller (local mode); Traffic stays in the branch (FlexConnect mode)
- **Chosen:** Suggested: FlexConnect. (you will decide this)
- **Why:** If the line to head office fails, the radio still serves the branch.
- **Cost:** The branch switch must carry the right VLANs too. New sign-ins still need a RADIUS server they can reach.
- **Decide differently when:** One building with everything inside.
- **Rule:** For each central part, ask what a branch can still do without it.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Sign in with a right and a wrong password | The server decides, and says no too | Everybody gets a yes |
| Plug in without signing in, then try a staff server | The port really is shut | A "rejected" in the log, while traffic flows |
| A second MAC on a cash machine port | The port closes | Limits written, but never switched on |
| Compare each Wi-Fi name with its VLAN, AI closed | Guests land with guests | One wrong number that puts guests beside tellers |
| Find the refused sign-in and the closed port in a log | An alarm is possible | The events exist only on the switch |

## Recipe for another business

1. Walk through the building and list every socket and radio.
2. For each device: can it sign in, with what?
3. Give people their own sign-in, and things a tight zone.
4. Decide what a refusal leads to, and what happens without the server.
5. Test the no, not only the yes.
6. Send refusals to a log that someone reads.

## Say it in 30 seconds

Today, whoever finds a free socket is inside the bank. We change that. The network asks each computer who it is, and a central list says yes or no. Cash machines can't answer, so their socket knows only one device. Guests get their own Wi-Fi that leads to the internet and nowhere else.

_Made by build.py from content/step_04.py. Change the content file, not this page._
