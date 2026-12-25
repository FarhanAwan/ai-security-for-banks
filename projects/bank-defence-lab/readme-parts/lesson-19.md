## Lesson 19: a front door for alerts (`sentinel/door/`)

The first part of Sentinel, the bank's own small AI defender. An attacker writes part of every log, so nothing may read an alert before the door has checked it.

    wsl -d BankLab -u root -- bash "/mnt/c/AI-vs-AI/projects/bank-defence-lab/sentinel/door/record.sh"     # real attack traffic in the sealed bank, read by Suricata
    py -X utf8 -m sentinel.door.door sentinel/data/eve.json          # check, store, refuse, count
    py -X utf8 -m sentinel.door.look --rule 9000002                  # outside text stands apart and is marked
    py -X utf8 -m sentinel.door.hostile                              # 22 nasty lines, each with the answer it must get
    py -X utf8 -m unittest sentinel.door.test_door

`samples/alerts.jsonl` holds the 512 real alerts of one recording (addresses of the practice bank only). They are old, so the door refuses them unless you
set its clock: `--now 2026-12-25T06:30:00.000000Z`. The shapes and tables that all parts share are in `sentinel/INTERFACES.md`.

What I learned: a strange text must not make an alert disappear, because then the attacker decides what we see. Cut it, mark it, keep the alert.
Refuse only what we can't read, write down why, and ring when it happens often.
