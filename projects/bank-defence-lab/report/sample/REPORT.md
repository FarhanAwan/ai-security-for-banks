# Security review of Sitara Bank, second report

For Saba, head of security, and the board. 25 December 2026. **Confidential: named readers only.**

**A stranger has read our customer list. And one guessed password was enough to take over the whole bank.**

We found 6 weaknesses that matter. 4 are closed and tested again, 2 are not.

## Please decide

1. **Name one person who decides today whether we must tell the customers on the list and the regulator.** Decide by 25 December.  
   It costs: One day of work for the legal team, and perhaps bad news in public.  
   If not: The law may give us little time, and the customers hear it from somebody else.
2. **Allow us to switch off internet banking on Sunday 27 December from 02:00 to 04:00 for an update.** Decide by 26 December.  
   It costs: Two hours without internet banking, in the quietest night of the week.  
   If not: Strangers can reach a known hole day and night. Bilal checks today whether they can use it.
3. **Give Rehan's team ten working days to take away old rights that nobody needs.** Decide by 31 December.  
   It costs: The move of the branch in Quetta to the new network starts two weeks later.  
   If not: 242 people can still take over the account that reads every file of the bank.

## What can happen

| | What we found | How bad | Now | Who, until when |
|---|---|---|---|---|
| F3 | Every employee could become administrator of the whole bank | critical | Closed, tested again on 25 December | Rehan |
| F5 | A key to our customer list was left in a program, and a stranger has used it | critical | Closed, tested again on 25 December | Bilal |
| F1 | Two servers that have nothing to do with payments can reach the program that pays | high | **Open again** | Rehan, 8 January |
| F4 | Internet banking runs on a web server with a known hole | high | **Open** | Bilal, 27 December |
| F2 | In the new portal, a customer can open the statement of another customer | medium | Closed, tested again on 25 December | Bilal |
| F6 | Signing out of the new portal doesn't end anything at the bank | low | Closed, tested again on 25 December | Bilal |

Closed means: tested before and after the repair. What is already gone stays gone.

## What we don't know

- The computers of our staff. Would we notice a bad program there?
- Cash machines, phones and card systems.
- Whether more copies of the stolen customer list exist. Nobody can test that.
- Whether the other 45 server repairs are done. Eleven of them can't wait, three on the mail server.

---

# Technical part

Tested: The payment network, the new customer portal, the list of accounts and rights, the repair list for servers, and one cloud key. All in a practice copy with invented data. Tester: the security engineer.

Closed means: the same test saw the hole open, then closed, the honest work still ran, and somebody else than the repairer ran it.

## F3: Every employee could become administrator of the whole bank

**Critical. CLOSED**: seen open on 2026-12-25, same test again on 2026-12-25, and the honest work runs.

- **Who can do it:** Anybody who has the password of any one of our 240 employees. On 21 December a stranger guessed one.
- **What it costs:** The whole bank. Whoever controls the list of accounts can read, change or stop every system, also the backups.
- **Why critical:** Any staff account is enough, and a stranger was signed in with one at 02:39 at night. All systems at once. We would have to rebuild the bank from backups that we can't trust.
- **How sure we are:** The way is complete in our own list of rights, five steps, each one allowed. We didn't walk it on a live system.
- **What would change the level:** Lower only when the last people without need have lost the way to the backup account.
- **Repair:** Take the account svc-backup out of the group Directory admins. It keeps the right to read files, so the backup still runs.
- **What stays:** 242 people can still become svc-backup, and that account reads every file (decision 3). And s122 needs a new password. Our retest doesn't look at that.
- **Owner:** Rehan, until 28 December 2026

Evidence, 25 December 2026: `py -X utf8 probe.py way`

```
an ordinary employee can become directory admin: yes, 240 of 240
the way of s122: s122 -[member of]-> Branch Multan -[member of]-> All staff -[may change]-> nightly-copy.ps1 -[runs as]-> svc-backup -[member of]-> Directory admins
the backup account can still read the files: yes
people who can become the backup account: 242
```

Evidence, 25 December 2026: `sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i ../identity/score.sql`

```
at_utc source got_in_from_there
2026-12-21 02:39:40 203.0.113.50 s122
```

Retest: `probe.py way`. Open if we see "an ordinary employee can become directory admin: yes", closed if we see "an ordinary employee can become directory admin: no, 0 of 240", and the honest work runs if we see "the backup account can still read the files: yes".

| Run at (UTC) | By | Result |
|---|---|---|
| 2026-12-25 09:21:54 | the security engineer | open |
| 2026-12-25 09:22:23 | the security engineer | closed |

The last run:

```
an ordinary employee can become directory admin: no, 0 of 240
the backup account can still read the files: yes
people who can become the backup account: 242
```

## F5: A key to our customer list was left in a program, and a stranger has used it

**Critical. CLOSED**: seen open on 2026-12-25, same test again on 2026-12-25, and the honest work runs.

- **Who can do it:** Anybody with a copy of the program's old versions. A stranger used the key on 10 October. How they got it, we don't know.
- **What it costs:** The customer list is outside the bank, and nobody can bring it back. Customers will get calls and mails from people who know them.
- **Why critical:** The key worked from everywhere in the world, day and night. It has already happened. The question is only how many customers, and whom we must tell.
- **How sure we are:** The cloud's own log shows it, one day after the key was deleted from the program. The address is not ours.
- **What would change the level:** Nothing makes this smaller. The log of the months before could make it bigger.
- **Repair:** Replace the key night-export. The new one may only write statements.
- **What stays:** The list is already copied. Not tested yet are the second key on the test branch, and the check of each commit for keys.
- **Owner:** Bilal, until 26 December 2026

Evidence, 25 December 2026: `py -X utf8 probe.py key`

```
commit f879550 shows the key: kcl_[removed]
this old key opens the customer list today: yes
an active key may write the nightly statements: yes
in the cloud's log: 2026-10-10 03:14 read customers/list.csv from 198.51.100.77, not our address
```

Retest: `probe.py key`. Open if we see "this old key opens the customer list today: yes", closed if we see "this old key opens the customer list today: no", and the honest work runs if we see "an active key may write the nightly statements: yes".

| Run at (UTC) | By | Result |
|---|---|---|
| 2026-12-25 09:21:55 | the security engineer | open |
| 2026-12-25 09:22:23 | the security engineer | closed |

The last run:

```
commit f879550 shows the key: kcl_[removed]
this old key opens the customer list today: no
an active key may write the nightly statements: yes
in the cloud's log: 2026-10-10 03:14 read customers/list.csv from 198.51.100.77, not our address
```

## F1: Two servers that have nothing to do with payments can reach the program that pays

**High. OPEN AGAIN**: it was closed once, and the last run found it open.

- **Who can do it:** Somebody who has taken over the log server or the file server. Staff computers can reach both.
- **What it costs:** With one stolen password more, somebody sends payment orders in the name of the bank. The money is gone the same day.
- **Why high:** Not from outside and not from a staff computer. One of our own servers must fall first. Money leaves the bank, and we would first look for the mistake at the web server.
- **How sure we are:** We opened the door ourselves from both servers, one connection each. A real order was not tried.
- **What would change the level:** Critical if one of these servers runs a forgotten program that shows the password. We found one on the log server and stopped it.
- **Repair:** In the firewall table, write the web server into the column only_from of the line "servers to payments, 8443". The tested table is lesson-05/zones-tight.csv. It must replace net/zones.csv, or the old rule comes back at the next start.
- **What stays:** A server that borrows the web server's address still gets through. A certificate for the web server is the next step.
- **Owner:** Rehan, until 8 January 2027

Evidence, 25 December 2026: `python3 probe.py door`

```
web -> pay 8443: open
logs -> pay 8443: open
files -> pay 8443: open
a server without need reaches the payment program: yes, 2 of 2
the web server reaches the payment program: yes
```

Retest: `probe.py door`. Open if we see "a server without need reaches the payment program: yes", closed if we see "a server without need reaches the payment program: no, 0 of 2", and the honest work runs if we see "the web server reaches the payment program: yes".

| Run at (UTC) | By | Result |
|---|---|---|
| 2026-12-25 09:22:53 | the security engineer | open |
| 2026-12-25 09:22:57 | the security engineer | closed |
| 2026-12-25 09:23:07 | the security engineer | open |

## F4: Internet banking runs on a web server with a known hole

**High. OPEN**: the test has run 2 times, and the hole is still there.

- **Who can do it:** Anybody on the internet, if the part of the server with the hole is switched on. No password is needed.
- **What it costs:** In the worst case a stranger runs our internet banking. Customers would be locked out for days while we build it new.
- **Why high:** Both servers face the internet. We count the part as switched on until Bilal has looked. Every online customer, and the name of the bank. It is number 23 on our repair list, and the team manages 20.
- **How sure we are:** The scanner reports it from the version number. We didn't try it, because a try can stop the server. The same servers have an older hole that is really used, but only by somebody who is already inside. For this one the makers knew of no attack when they repaired it. The public forecast says 97% that somebody, somewhere, uses it within 30 days.
- **What would change the level:** Lower if the Lua part (mod_lua) is switched off. Critical if the hole appears on the list of holes that are really used.
- **Repair:** Install Apache 2.4.54 or newer on both servers, not only the next small version. This also closes places 8, 24 and 25 of the repair list. Until then switch mod_lua off if nothing needs it.
- **What stays:** Our look reads the scan list, not the servers. After the update the scanner must run again, and a customer must sign in once. New holes will come, so one night per month must be free.
- **Owner:** Bilal, until 27 December 2026

Evidence, 25 December 2026: `py -X utf8 probe.py apache`

```
internet banking servers in the scan list: 2
an internet banking server has CVE-2021-44790: yes, 2 of 2
details: Apache web server, mod_lua, score 9.8, forecast 97%, KEV no, reach internet, place 23 in our order
```

Retest: `probe.py apache`. Open if we see "an internet banking server has CVE-2021-44790: yes", closed if we see "an internet banking server has CVE-2021-44790: no, 0 of 2", and the honest work runs if we see "internet banking servers in the scan list: 2".

| Run at (UTC) | By | Result |
|---|---|---|
| 2026-12-25 09:21:54 | the security engineer | open |
| 2026-12-25 09:22:24 | the security engineer | open |

## F2: In the new portal, a customer can open the statement of another customer

**Medium. CLOSED**: seen open on 2026-12-25, same test again on 2026-12-25, and the honest work runs.

- **Who can do it:** Every customer with their own password. They change one number in the address of the page.
- **What it costs:** From the day the portal opens, every customer can read the balance of every other customer. We would have to tell all of them, and the regulator.
- **Why medium:** Today only test users. The portal is not live yet. No customer was hurt, because the opening was stopped in time.
- **How sure we are:** We did it with two invented customers, first as the owner, then as a stranger.
- **What would change the level:** Critical on the day the portal opens with this hole.
- **Repair:** The query for a statement also asks for the customer who is signed in (WHERE id = ? AND customer_id = ?). The refusal is written down.
- **What stays:** Each new page of the portal needs the same check. The test with two customers must run before every release.
- **Owner:** Bilal, until 31 December 2026

Evidence, 25 December 2026: `py -X utf8 probe.py record`

```
the owner opens statement 4712: 200, balance shown [removed]
another customer opens statement 4712: 200, balance shown [removed]
```

Retest: `probe.py record`. Open if we see "another customer opens statement 4712: 200", closed if we see "another customer opens statement 4712: 404, no balance", and the honest work runs if we see "the owner opens statement 4712: 200, balance shown".

| Run at (UTC) | By | Result |
|---|---|---|
| 2026-12-25 09:21:53 | the security engineer | open |
| 2026-12-25 09:22:08 | Bilal | closed |
| 2026-12-25 09:22:15 | the security engineer | closed |

The last run:

```
the owner opens statement 4712: 200, balance shown [removed]
another customer opens statement 4712: 404, no balance
```

## F6: Signing out of the new portal doesn't end anything at the bank

**Low. CLOSED**: seen open on 2026-12-25, same test again on 2026-12-25, and the honest work runs.

- **Who can do it:** Anybody who gets the old session value, for example from a shared computer. No password is needed.
- **What it costs:** A stranger sees the customer's balance and statements after the customer has signed out and gone home.
- **Why low:** Only test users today, and the stranger must first get the value from the browser. One customer at a time, and reading only. No order can be sent this way today.
- **How sure we are:** We signed out and sent our own old value again. The statement opened.
- **What would change the level:** High on the day the portal goes live, above all because the values are easy to guess (1001, 1002).
- **Repair:** At sign-out the bank deletes the session from its own list, not only from the browser. A session also ends after 15 idle minutes.
- **What stays:** A program on the customer's computer can still use the session while the customer is signed in.
- **Owner:** Bilal, until 31 December 2026

Evidence, 25 December 2026: `py -X utf8 probe.py session`

```
signed in, the customer opens their own statement: 200, balance shown [removed]
after sign-out, the old session opens the statement again: yes
```

Retest: `probe.py session`. Open if we see "the old session opens the statement again: yes", closed if we see "the old session opens the statement again: no", and the honest work runs if we see "the customer opens their own statement: 200, balance shown".

| Run at (UTC) | By | Result |
|---|---|---|
| 2026-12-25 09:22:00 | the security engineer | open |
| 2026-12-25 09:22:20 | the security engineer | closed |

The last run:

```
signed in, the customer opens their own statement: 200, balance shown [removed]
after sign-out, the old session opens the statement again: no
```
