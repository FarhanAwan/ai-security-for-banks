# Step 16: Web application attacks

Four old mistakes open most doors in a web portal. Learn why each one works, repair it in the code, and prove the repair.

- **What:** You find injection, broken access control and cross-site scripting in practice apps. Then you fix the code, add a web firewall as a second layer, and write a test for each hole. This page adds a fourth mistake: weak logins and sessions.
- **Why:** The portal is where a bank meets strangers. A quiet scanner proves little. A test proves more.
- **Valmora asked for:** "Can someone fool our new portal into showing another customer's account?" The board wants to hear it from you, before it hears it from a customer.

## Remember

- Everything from the browser is a wish, not a fact.
- Injection: parameters. Access: owner in the query. XSS: encode on output. Session: short, new at login.
- A web firewall buys time. It doesn't know who owns record 4712.
- Best test: customer A asks for B's record.
- Log each refusal, or you never see the search.
- Exam: SecAI+ domain 3 (AI-assisted security) and PCCD-F Paper S, domains 2 and 3. Not in CCNA.

## The picture

```text
 browser ---> web firewall ---> PORTAL CODE ---> SQL Server
              patterns only     who? (session)    few rights
                                whose? (owner)
                                text stays text
                                     |
                                refusals -> log -> alarm
```

## The flow

1. Browser -> Web firewall: statement 4712, with cookie
2. Web firewall -> Portal: looks normal, pass
3. Portal -> SQL Server: id 4712, customer 88
4. SQL Server -> Portal: no row
5. Portal -> Web firewall: 404 not found
6. Web firewall -> Browser: 404 not found

## Decisions

### Repair the code, or add a firewall rule?

- **Options:** Code only; Firewall rule only; A rule today, the code this week, and keep both
- **Chosen:** Suggested: the rule buys time, the code closes the hole. The ticket stays open until the code is fixed. (you will decide this)
- **Why:** A rule knows patterns. The next attacker writes it differently.
- **Cost:** A rule can block honest customers.
- **Decide differently when:** Bought software that you can't change. Then the rule stays, with an owner and an end date.
- **Rule:** A bandage is fine, if the operation has a date.

### How do you stop injection?

- **Options:** Escape dangerous signs; Block words such as SELECT; Parameters
- **Chosen:** Parameters, everywhere. (given by the bootcamp)
- **Why:** Escaping must be right in each place, forever. Parameters keep command and data apart by design.
- **Cost:** Old dynamic SQL must be rewritten, also inside stored procedures that glue text.
- **Decide differently when:** A table or column name can't be a parameter. Choose it from a fixed list in the code.
- **Rule:** Don't clean the text. Never let it become a command.

### Where is it decided whether a customer may see a record?

- **Options:** Hide the link; Check on the server, for each request
- **Chosen:** On the server, with the customer from the session. (given by the bootcamp)
- **Why:** Anyone can send a request without your page.
- **Cost:** Every query needs it, and one forgotten query is enough.
- **Decide differently when:** Many queries: use one place, such as row-level security.
- **Rule:** A login says who you are. Ask again for each record what you may do.

### XSS: clean the text when it comes in, or encode it when it goes out?

- **Options:** Filter the input; Encode the output, plus a Content-Security-Policy
- **Chosen:** Encode on output, for the place where it appears. (given by the bootcamp)
- **Why:** The same text can land in a page, an address or a script. Each needs different care.
- **Cost:** Pages with scripts written inside them must be changed.
- **Decide differently when:** Users may format their text. Then use a tested cleaning library as well.
- **Rule:** Protect the text where it is used, not where it is typed.

### What may the portal's database login do?

- **Options:** Everything, it is only our own app; Only what the portal needs
- **Chosen:** Suggested: only the needed procedures or tables. Never the owner of the database. (you will decide this)
- **Why:** If one query is forgotten, the damage stays small.
- **Cost:** Each new feature needs a new right.
- **Decide differently when:** Changes to tables need more rights. Use a second login, only for releases.
- **Rule:** Plan for the day when one check is missing.

### How long is a login worth something?

- **Options:** Until the customer logs out; A short time, and more proof for money
- **Chosen:** Suggested: a new session at login, a short idle limit, a second step for a new payee. (you will decide this)
- **Why:** A stolen cookie works without a password.
- **Cost:** Customers must sign in more often.
- **Decide differently when:** Pages without personal data can stay open longer.
- **Rule:** The more a click can cost, the fresher the proof must be.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| Customer A asks for B's record | Ownership is checked on the server | Only the link was hidden |
| Search for a name with a quote | Values are parameters | SQL is still glued together |
| Store text with angle brackets, read the page | Output is encoded | Only the input was filtered |
| Log in: the session value is new. Log out: the old one is refused | A session begins and ends | The cookie is deleted in the browser only |
| Turn the web firewall off, run all tests | The code is the real protection | Only the firewall made the scanner quiet |

## Recipe for another business

1. List every place where outside text enters.
2. Ask where it is used: a query, a page, a file name, a prompt.
3. Keep command and data apart there.
4. Check the owner on the server, for each record.
5. Give the app few rights.
6. Write the test, see it fail, repair, see it pass.
7. Log the refusals and set an alarm.

## Say it in 30 seconds

Our portal never believes what the browser says. It knows from its own session who you are, and for each record it asks the database: is this yours? What you type stays text, in the database and on the page. A web firewall stands in front, but the portal is safe without it. And we have a test for each of these promises.

_Made by build.py from content/step_16.py. Change the content file, not this page._
