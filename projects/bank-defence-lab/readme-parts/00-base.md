# bank-defence-lab

The defence of a small invented bank, built step by step: from the first packet to an AI that asks a person before it acts.
It is the project of a 31-lesson course, "AI security for banks". Every name, address and account is invented.

**Rules:** only our own practice bank is tested. It has no way to the internet. Every attack ends with a repair, a test and an alarm rule.

**How it was made:** Claude built the examples and a second Claude attacked them; what was found is in the lessons under "What went wrong".
The learner goes through it lesson by lesson: runs it, breaks it, repairs it and explains it.

## What is here

| Folder | What it does | Runs on |
|---|---|---|
| `lesson-01/` | One web page, byte by byte: DNS, TCP, TLS, by hand | Windows, Python only |
| `net/` | The practice bank: 17 machines, three routers, a switch with VLANs, a firewall, all in one small Linux | Ubuntu 24.04 in WSL2 |
| `lesson-02/` to `lesson-05/` | Tests for the network: walls, a cut line, a false DHCP server, the firewall table | Ubuntu, Python |
| `lesson-06/` | Hides one of ten faults in the practice bank; you find it against the clock | Ubuntu, Python |
| `threat/`, `docs/` | A map of the ways to the payment system, a scan that keeps to its permission, the threat model | Ubuntu, Python |
| `vuln/` | Ranks 503 findings with real public lists (score, forecast, known attacks) and the bank's own reach and loss | SQL Server, Python |
| `portal/` | A web portal with holes, the repaired one, and the same tests for both | Windows, Python |
| `identity/` | Weak passwords, signs of guessing, hidden ways to full control | SQL Server, Python |
| `outside/` | Mail records, keys in git history, other people's packages | Windows, Python |
| `report/` | A report that is refused when nobody could act on it, and the retest | Windows, Python |
| `detect/` | Windows event log into SQL Server, false-alarm arithmetic, an alarm for failed sign-ins | Windows, Python, SQL Server |
| `detect/rules/` | Five rules in Sigma and SQL, tested on a public recording of a real exercise | Windows, Python, SQL Server |
| `payments/approval/` | A one-time code that is good for exactly one payment | SQL Server, Python |
| `payments/scoring/` | Signs of stolen accounts and mule accounts, and what holding a payment costs | SQL Server, Python |
| `payments/controls/` | Two people for one change, and a log that shows when it was changed | SQL Server, Python |
| `incident/` | A night at the bank as a game: decide, write it down, keep the evidence | Windows, Python |
| `sentinel/` | The AI defender: door for alerts, cases, two banks apart, an analyst with evidence, a signed yes for one action | Python, SQLite, SQL Server, PostgreSQL, Ubuntu |
| `ai-review/` | The bank's own AI attacked and defended: chatbot, letters that give orders, poisoned sources, a gateway, a red team in the build | Windows, Python |
| `capstone/` | A complete AI security review of an invented bank | Windows, Python |
| `endpoint/` | A stolen laptop with real disk encryption, a list of approved programs, and the proof for one of 420 laptops | Windows, Python |

Models are stand-ins in every test: they answer the way we tell them, often the way an attacker wants. A real model needs its own switch.

## The practice bank

Once, to install the packages (about 1.5 GB on disk):

    wsl -d BankLab -u root -- bash "/mnt/c/AI-vs-AI/projects/bank-defence-lab/net/setup.sh"

Then:

    wsl -d BankLab
    cd "/mnt/c/AI-vs-AI/projects/bank-defence-lab/net"
    python3 bank.py up          # open the bank: about 10 seconds
    python3 bank.py status
    python3 bank.py test        # every allowed door must open, every other one must be closed
    python3 bank.py down        # stop everything at once

`bank.yml` describes the machines, `zones.csv` says who may talk to whom, and why. The firewall is made from that table. The door test first asks
each program on its own machine whether it is alive: a dead server must not look like a good firewall.
