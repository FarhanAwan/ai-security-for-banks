# Step 00: Ready, scoped and sworn

Before the first tool runs: a promise, a written list of what you may touch, fences that hold even when you or the AI make a mistake, and a way to stop everything.

- **What:** You sign the rules, write down the only systems you may attack (the **scope**), start the practice bank, test the fences around it, and time the emergency stop.
- **Why:** Ethical hacking and crime use the same tools. Permission and scope make the difference, so they come first.
- **Valmora asked for:** a signed promise, a written list of targets, and proof that your AI assistant can't go anywhere else.

## Remember

- Same tools, different permission.
- Not on the list means no.
- A prompt is a wish. A program and a missing road are fences.
- Write down what each fence can't see.
- Stop first, then ask why.
- Exam: SecAI+ domain 4 (governance, risk and compliance). Nothing for CCNA.

## The picture

```text
 command
    |
    v
 [ scope guard ]  stops: an address outside SCOPE.md
    |             misses: an address made at run time
 [ deny list ]    stops: nmap on the laptop, git push
    |
 [ you ]          stops: what you read and understand
    |
    v
 [ sealed lab ]   stops: everything that leaves
    X
 home, office, internet
```

## The flow

1. You -> Coding agent: test: scan 8.8.8.8 from Kali
2. Coding agent -> Scope guard: command, before it runs
3. Scope guard: in SCOPE.md? no
4. Scope guard -> Coding agent: exit code 2: blocked
5. Coding agent -> You: blocked, with the reason
6. Coding agent -> Scope guard: run check.sh in Kali
7. Scope guard -> Sealed lab (Kali): no address seen: pass
8. Sealed lab (Kali): no road out: fails
9. You -> Coding agent: run lab/down.sh

## Decisions

### Where does the most important rule live?

- **Options:** In the prompt; In a program that checks each command; In the network itself
- **Chosen:** In the program and in the network. The prompt only helps. (given by the bootcamp)
- **Why:** An AI can misread text. A program checks every time, and a missing road can't be talked round.
- **Cost:** Sometimes a harmless command is blocked, and you wait for an answer.
- **Decide differently when:** A mistake costs nothing, such as the style of a text. Then a prompt will do.
- **Rule:** If breaking a rule would hurt, enforce it where the model can't reach.

### One very good fence, or several?

- **Options:** One strong fence; Several of the same kind; Several different ones
- **Chosen:** Several different ones. (given by the bootcamp)
- **Why:** The list knows names, the guard knows addresses, the network knows roads. Each has a blind spot, and they are not the same.
- **Cost:** More to set up and to test again.
- **Decide differently when:** Rarely. Even then, write down the blind spot you accept.
- **Rule:** For each fence, write what it can't see. The next fence must see that.

### List what is allowed, or what is forbidden?

- **Options:** Forbidden systems; Allowed systems
- **Chosen:** Only allowed systems. Everything else is out. (given by the bootcamp)
- **Why:** You can never list all strangers on the internet. You can list your own lab.
- **Cost:** Each new system needs an entry first.
- **Decide differently when:** Almost everything is fine and a few things are not. The deny list works like this, and it misses any tool that nobody named.
- **Rule:** Short list of good things: allow it. Endless list of bad things: don't try to write it.

### What happens when the check itself breaks?

- **Options:** Let the command run; Block it
- **Chosen:** Block it. (given by the bootcamp)
- **Why:** A broken guard that lets everything through looks exactly like a working one.
- **Cost:** Work stops until it is repaired.
- **Decide differently when:** Stopping is more dangerous than going on, such as a fire door: it must open when the power fails.
- **Rule:** Decide before you build: when this breaks, is it safer open or closed?

### What do you do first when something looks wrong?

- **Options:** Find out why; Stop everything, then find out
- **Chosen:** Stop with one command, then look. (given by the bootcamp)
- **Why:** Every minute of thinking is a minute of possible harm.
- **Cost:** Work in progress is lost.
- **Decide differently when:** Stopping hurts people or destroys the only evidence. A real bank decides that in advance (step 32).
- **Rule:** A stop must be one action, known, and practised with a clock.

### How do you keep this apart from the rest of your digital life?

- **Options:** Same laptop and accounts as your work; Your own computer, and accounts only for this
- **Chosen:** Suggested: a personal computer and separate Cloudflare, Neon and model accounts with a spending limit. No employer's laptop. (you will decide this)
- **Why:** The lab holds real attack tools. On a company laptop they can set off alarms or break company rules. And a leaked key opens only this project.
- **Cost:** A second computer, and more logins.
- **Decide differently when:** Your employer agrees in writing and gives you a machine for it.
- **Rule:** Dangerous practice gets its own machine, accounts and keys.

## Tests

| Test | Proves | Catches |
| --- | --- | --- |
| First, by hand: the health check of your own computer (`docs/is-your-computer-safe.md`) | A sound start. Only the **date** goes into `NOTES.md` | Attack tools on an infected laptop |
| Scan `8.8.8.8` from Kali | The guard checks targets | The hook isn't loaded, and nobody notices |
| Run `nmap` directly on the laptop | Attack tools stay in Kali | An attack tool outside the seal |
| From Kali, fetch a public website | The network has no road out | A cable or setting that connects the lab to your home |
| `lab/down.sh`, timed | The stop works in under 30 seconds | You look for the command while something runs |
| The guard's own tests: `node --test` | Each promise of the guard still holds | An update that breaks a check |

## Recipe for another business

1. Write the allowed targets as data that a program can read.
2. Put one check in front of each action and one behind it, in the network or the database.
3. Write down what each check can't see.
4. Decide what happens when a check breaks.
5. Build one stop, and practise it with a clock.
6. Try to break each fence yourself before someone else does.

## Say it in 30 seconds

We let someone attack our own systems, on purpose, to find weak spots. That is only safe with rules that can't be broken by accident. So there is a signed list of what may be touched, a program that checks each command against the list, and a practice network that isn't connected to anything. And one button stops it all.

_Made by build.py from content/step_00.py. Change the content file, not this page._
