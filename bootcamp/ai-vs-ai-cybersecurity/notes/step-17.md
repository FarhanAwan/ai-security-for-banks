# Step 17: Passwords and the directory

One weak password can become the whole company. Follow that way through the bank's directory, and cut it in several places.

- **What:** You give the bank a modern password policy with a second sign-in step. You measure how fast weak passwords fall. Then you find the way from a normal user to full control, and close it.
- **Why:** The directory decides who may do what, on every machine. Who controls it controls the bank.
- **Valmora asked for:** "I want passwords that are hard to guess, and no single account that opens everything."

## Remember

- Guessing one account is loud. Spraying many accounts is quiet.
- Lockout helps online only. Offline, only length and a slow hash help.
- Any signed-in user can get a service ticket: make service passwords random.
- Powerful accounts never read mail.
- Cut the link that most paths share, then search again.
- Exam: CCNA domain 4 (network services and security). PCCD-F Paper S, domain 3.

## The picture

```text
 employee ----> directory ----> backup account ----> ADMIN
   weak          "who is         weak password,      whole
 password         who?"           too many rights     bank
    X                                X       X
 blocklist                       random    remove
 and MFA                         password  the right
```

## The flow

1. Attacker -> Directory (dc1): one common password, 200 names
2. Directory (dc1) -> Attacker: one name works
3. Attacker -> Directory (dc1): who is in which group?
4. Directory (dc1) -> Attacker: users, groups, services
5. Attacker -> Directory (dc1): a ticket for the backup service
6. Directory (dc1) -> Attacker: ticket, sealed with its key
7. Attacker: guess at home
8. Attacker -> Directory (dc1): sign in as backup
9. Directory (dc1) -> Bank servers: this is an administrator

## Decisions

### What makes a password good enough?

- **Options:** Short, with special signs, changed every 30 days; Long, checked against a blocklist, changed only after a leak
- **Chosen:** Long, with a blocklist and without forced change. (given by the bootcamp)
- **Why:** Forced change gives `Lahore2026!` and then `Lahore2027!`.
- **Cost:** Old systems may cut long passwords. Test them.
- **Decide differently when:** A regulator still demands rotation.
- **Rule:** Make guessing expensive for the attacker, not remembering for the user.

### How do you slow down guessing without locking out your own people?

- **Options:** Lock after 3 failures until an admin opens it; Short lock that ends by itself, plus a limit per source; No lock
- **Chosen:** Suggested: ten failures, fifteen minutes, and a slower answer for a noisy source. (you will decide this)
- **Why:** With a hard lock, anyone who knows the names can stop the bank on salary day.
- **Cost:** A few more guesses.
- **Decide differently when:** Emergency accounts: no lock, but an alarm at each use.
- **Rule:** A defence that a stranger can trigger is also their weapon.

### Who must use a passkey, and who may?

- **Options:** Everybody at once; Required for admins, offered to all others; Nobody
- **Chosen:** Required for admins, offered to the rest. (given by the bootcamp)
- **Why:** Few admins, great damage.
- **Cost:** Lost devices. Give each admin two keys.
- **Decide differently when:** Staff who approve payments: require it too.
- **Rule:** Start strong sign-in where one stolen account hurts most.

### May an administrator work with one account all day?

- **Options:** One account for mail and administration; A separate account per tier
- **Chosen:** Separate accounts, each used only on its own floor. (given by the bootcamp)
- **Why:** Attacks arrive by mail and web.
- **Cost:** Two sign-ins.
- **Decide differently when:** Five people: two accounts each.
- **Rule:** Never use a powerful account where strangers can send you things.

### How do programs prove who they are?

- **Options:** A password that someone remembers; A long random password from a vault; A managed account: the directory changes it itself
- **Chosen:** Managed if the program supports it, otherwise random and long, with only the rights it needs. (given by the bootcamp)
- **Why:** Nobody types it, so it can be very long.
- **Cost:** A change may stop a service. First find out who uses it.
- **Decide differently when:** The supplier insists on admin rights. Ask for the reason in writing.
- **Rule:** A machine's password should be impossible to remember.

### Which link of an attack path do you cut first?

- **Options:** The one with the highest score; The cheapest one that many paths share
- **Chosen:** Suggested: the cheapest shared one, often a group membership. (you will decide this)
- **Why:** Removing one member can close many paths.
- **Cost:** Somebody might need the right. Keep the way back.
- **Decide differently when:** A real attack: cut the link nearest to the administrator.
- **Rule:** Don't repair every step. Remove the one they all stand on.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Wrong passwords for one test account until it locks, then wait | Lockout works and ends by itself | A threshold of 0, or a lock for ever |
| One wrong password each for twelve test accounts | The rule sees spraying although nobody is locked | Counting per account only |
| Ask for the way from a normal user to an administrator: none | The path is cut | A nested group that still leads there |
| The backup still runs at night | The business still works | A service with the old password |
| A new user with a password from the blocklist: refused | The policy works | A forgotten blocklist |
| Sign in as admin with the password alone: refused | The second step is real | An old page without MFA |

## Recipe for another business

1. List the accounts that could stop the company.
2. For each, ask who can become it, and through which group or password.
3. Cut the link that most ways share.
4. Separate daily work from administration.
5. Give programs random passwords and few rights.
6. Write the rule that counts across accounts, and test it.

## Say it in 30 seconds

One employee with a weak password shouldn't be able to bring down the bank. Today there is a way: from that employee to an old backup account, and from there to everything. We refuse common passwords, give the backup account a random one, and take away rights it never needed. Then we check the map again: no way left.

_Made by build.py from content/step_17.py. Change the content file, not this page._
