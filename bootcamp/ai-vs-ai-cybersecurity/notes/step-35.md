# Step 35: Revise your weak domains

Let somebody break your lab, find the fault alone, and learn the few AI words that sound alike.

- **What:** You turn the baseline and the "Missed" lines in your step notes into a plan with hours, run **fault drills** in your lab and **scenario drills** on your AI systems, answer 40 questions about AI basics, and measure again.
- **Why:** Reading a page twice gives you the feeling of knowing it. Finding a fault shows whether you do.
- **Valmora asked for:** "Don't reread your notes. Break something and fix it." And proof that the weak scores moved.

## Remember

- Drill first, read only what you missed.
- Lost points = gap times weight.
- Wrong but "sure" is the best line in your log.
- Rare fraud: ask for recall, not accuracy.
- Lineage is the way. Provenance is the origin. Integrity means unchanged.
- Exam: all domains; the 40 questions serve SecAI+ domain 1 (basic AI concepts).

## The picture

```text
 baseline --> rank by lost points
                   |
                   v
   +--> break a copy (drill branch)
   |               |
   |        symptom + clock
   |               |
   |     diagnosis, written down
   |               |
   |        open the answer
   |               |
   +---- log: fault, time, first check
                   |
                   v
         40 new questions: better?
```

## The flow

1. Agent (types only) -> Lab, drill branch: start one hidden fault
2. Agent (types only) -> You, no AI help: only the symptom
3. You, no AI help -> Agent (types only): show the route table
4. Lab, drill branch -> Agent (types only): no route to HQ
5. You, no AI help -> Agent (types only): show OSPF neighbours, then timers
6. Lab, drill branch -> Agent (types only): hello: 10 s and 5 s
7. You, no AI help -> work/drills.md: cause and time
8. You, no AI help -> Agent (types only): done, show the fault
9. Agent (types only) -> Lab, drill branch: repair, delete branch

## Decisions

### Where do your hours go?

- **Options:** To what you enjoy; Equally to all domains; To the domains that cost the most points
- **Chosen:** To the weakest domains. Suggested measure: lost points, which is the gap times the weight. (given by the bootcamp)
- **Why:** Half of the points missing in a domain of 40 percent cost you 20. The same gap in a domain of 10 percent costs 5.
- **Cost:** You work on things you don't like.
- **Decide differently when:** A small domain is near the floor of 60 percent. Then it can fail you alone.
- **Rule:** Ask what each hour can win, not what each hour feels like.

### Read again, or be tested?

- **Options:** Read the steps again; Drills and questions, with reading only for what you missed
- **Chosen:** Drills first. Read only the page behind a mistake. (given by the bootcamp)
- **Why:** A drill shows what you can't do. A page never tells you.
- **Cost:** It is tiring, and you often feel stupid. That is normal.
- **Decide differently when:** The topic is new, such as the empty lines from step 34. Then read first.
- **Rule:** New topic: read, then drill. Known topic: drill, then read.

### How do you keep the fault a secret from yourself?

- **Options:** Approve the command without reading it; Prepare ten faults, let chance choose one
- **Chosen:** Suggested: on one day you read and approve ten small fault scripts. Another day, a script starts one at random and writes its number into a file that you don't open. (you will decide this)
- **Why:** You must read each command before you approve it. In the bootcamp's prompt you would then see the fault.
- **Cost:** An hour of preparation. And you know the ten candidates.
- **Decide differently when:** A colleague can plant the fault for you. That is better.
- **Rule:** A good test hides the answer without switching off a safety rule.

### Your lab or Cisco's simulator?

- **Options:** Only the lab; Only Packet Tracer; The lab for thinking, Packet Tracer for Cisco's commands
- **Chosen:** Both, each for its strength. (given by the bootcamp)
- **Why:** The lab runs FRRouting and Linux. The exam speaks IOS, Cisco's own system. The ideas are the same, but the commands for switches and access lists are not.
- **Cost:** Two tools to learn.
- **Decide differently when:** You don't sit CCNA. Then the lab is enough.
- **Rule:** Learn the idea where it is cheap. Practise the hand movements on what the exam uses.

### Your subnetting times no longer fall. What now?

- **Options:** More of the same; Stop; Find the one kind that is slow
- **Chosen:** Sort your mistakes and drill only that kind, for example masks between /17 and /23. (given by the bootcamp)
- **Why:** Mixed practice hides one slow type behind many fast ones.
- **Cost:** You must log each mistake with its type.
- **Decide differently when:** You are already faster than the exam needs.
- **Rule:** No progress means that you must look closer, not work longer.

## Recipe for another business

1. Rank the weak areas by points lost.
2. Give each one hours and a kind of drill.
3. Break a copy, never the original.
4. Show only the symptom. Start the clock.
5. Write the diagnosis before the answer.
6. Log fault, time and the first thing you should have checked.
7. Measure again with new questions.

## Say it in 30 seconds

I don't learn by reading the same page again. I let somebody break a copy of my system, I hear only the complaint, and I search with a clock running. Afterwards I write down what I should have checked first. After some weeks I measure again with new questions, and the numbers show if it worked.

_Made by build.py from content/step_35.py. Change the content file, not this page._
