## Lesson 20: one case, not ten thousand alerts (`sentinel/cases/`)

A queue, a worker, a sweep and a desk. 512 real alerts become 11 cases, the sweep adds the one that no single alert shows, and only 3 questions go to a model.

    $DB = "sentinel/data/lesson20.db"
    py -X utf8 -m sentinel.door.door sentinel/door/samples/alerts.jsonl --now 2026-12-25T06:30:00.000000Z --db $DB
    py -X utf8 -m sentinel.cases.worker --db $DB                     # one case per event
    py -X utf8 -m sentinel.cases.sweep --day 2026-12-25 --db $DB     # one machine that tries one door everywhere
    py -X utf8 -m sentinel.cases.desk --model down --db $DB          # no model: a person is told
    py -X utf8 -m sentinel.cases.board --db $DB
    py -X utf8 -m sentinel.cases.kill_test                           # kills a real worker again and again, then compares
    py -X utf8 -m unittest sentinel.cases.test_cases

The model is a fake with a fixed sentence. A real one comes in lesson 22.

What I learned: I can't promise that a job runs only once. I can make the second time harmless: a key made from the content, one transaction, and a loan
that ends by itself when the worker dies.
