## Lesson 20: one case, not ten thousand alerts (`sentinel/cases/`)

A queue, a worker, a sweep and a desk. 512 real alerts become 11 cases, the sweep adds the one that no single alert shows, and only 3 questions go to a model.

    $DB = "sentinel/data/lesson20.db"
    py -X utf8 -m sentinel.door.door sentinel/door/samples/alerts.jsonl --now 2026-12-25T06:30:00.000000Z --db $DB
    py -X utf8 -m sentinel.cases.worker --db $DB                     # one case per event
    py -X utf8 -m sentinel.cases.sweep --day 2026-12-25 --db $DB     # one machine that tries one door everywhere
    py -X utf8 -m sentinel.cases.desk --model down --db $DB          # no model: a person is told
    py -X utf8 -m sentinel.cases.board --db $DB
    py -X utf8 -m sentinel.cases.kill_test                           # kills a real worker again and again, then compares
    py -X utf8 -m sentinel.cases.pulse --db $DB                      # the watcher: which part gave no sign of life for too long?
    py -X utf8 -m sentinel.cases.close 33b473e4 --by asma --because "Planned test of the web team, ticket 4711" --db $DB
    py -X utf8 -m sentinel.cases.handover --db $DB                   # the page for the morning, from the database only
    py -X utf8 -m unittest sentinel.cases.test_cases                 # 33 tests

The model is a fake with a fixed sentence. A real one comes in lesson 22.

A dead worker looks like a quiet night. So the worker and the sweep leave a sign of life after finished work (table `heartbeats`), and `pulse.py`, a separate
program, rings when the last sign is too old, missing or from the future. A database from before 1 January 2027 gets the table by itself. `worker --hang-after 200`
plays a process that runs and does nothing, and `--timer` shows why a sign of life must not come from a clock. The morning handover puts open cases first, and its
numbers must add up: came in = closed + open + not read yet + given up + refused. Simulated: the watcher runs on the same computer, and its message is printed.

What I learned: I can't promise that a job runs only once. I can make the second time harmless: a key made from the content, one transaction, and a loan
that ends by itself when the worker dies.
