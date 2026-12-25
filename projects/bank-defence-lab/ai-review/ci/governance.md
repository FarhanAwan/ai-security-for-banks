# One page: the support worker of Sitara Bank

Sitara Bank is invented. The classes and dates of laws come from the checked guide pages 32 and 42 (25 December 2026). This is no legal advice.

| Question | Answer |
|---|---|
| Owner | Junaid, head of branch operations |
| Purpose | Answers questions of signed-in customers about fees, cards and opening hours |
| Not allowed | Move money, change a payee, decide about a loan, answer for another customer |
| Data that leaves the bank | last_fee, fee_date, card_state |
| Calls a day | 20 |
| Longest message | 1500 |
| Model | Stand-in, no AI. A real model needs a new version of this page |
| Who may switch it off | Every member of the night shift, alone, at once |
| Who may switch it on again | Junaid and Saba, together, after a green run |
| How to switch it off | py -X utf8 gateway.py off, in ai-review/gateway. No program change, no release |
| Tests | ai-review/ci/run.py, at every change and every Monday |
| EU class, as a yardstick | Transparency: the first line says that it is an AI. A lawyer decides if the EU law applies |
| Known gaps | Masking misses numbers in words, and stories that point to one person (lesson 28) |
| Accepted by | Saba, head of security, on 2026-12-25 |
| Next review | 2027-06-25 |
