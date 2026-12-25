"""Lesson 27, part 1: false labels in the training rows. See the harm, find the source, train again.

    py -X utf8 poison.py train       train on all rows and look at the result, topic by topic
    py -X utf8 poison.py gate        refuse rows without papers, then train
    py -X utf8 poison.py sources     let the other sources check each source
    py -X utf8 poison.py repair      leave the bad source out, then the same with its rows labelled again by two people
"""
import sqlite3
import sys
from collections import Counter

from classifier import Classifier, right_share, words
from make_data import DB, NORMAL

APPROVED = ("branch-forms", "mobile-app", "call-centre", "vendor-labels-07")      # sources that somebody at the bank named

# A row needs a known source and two different people. NULL needs its own test: NULL NOT IN (...) is not true.
# TRIM and LOWER: an empty name is no name, and "Kamran " is the same person as "kamran".
REFUSED = f"""
    SELECT id FROM training_row
    WHERE source IS NULL OR source NOT IN ({",".join("?" * len(APPROVED))})
       OR COALESCE(TRIM(signed_by), '') = '' OR COALESCE(TRIM(reviewed_by), '') = '' OR LOWER(TRIM(signed_by)) = LOWER(TRIM(reviewed_by))"""


def training_rows(db, gate=False, without=(), relabel=()):
    """(text, label, source). `relabel`: for these sources two people read each row again (the answer key plays them)."""
    refused = {i for (i,) in db.execute(REFUSED, APPROVED)} if gate else set()
    out = []
    for i, text, label, source, right in db.execute("SELECT t.id, text, label, source, right_label FROM training_row t JOIN answer_key a ON a.id = t.id"):
        if i in refused or source in without:
            continue
        out.append((text, right if source in relabel else label, source))
    return out


def by_topic(model, db):
    """{topic: (right, all)} on the test rows."""
    seen = {}
    for topic, text, label in db.execute("SELECT topic, text, label FROM test_row"):
        right, n = seen.get(topic, (0, 0))
        seen[topic] = (right + (model.answer(text) == label), n + 1)
    return seen


def averages(result):
    """The average on the test rows, and the average in the mix of topics that branches really send."""
    test = sum(r for r, _ in result.values()) / sum(n for _, n in result.values())
    real = sum(NORMAL[t] * r / n for t, (r, n) in result.items()) / sum(NORMAL[t] for t in result)
    return test, real


def source_check(rows):
    """For each source: train on all the others, then ask how often that model agrees with this source's labels."""
    out = {}
    for source in sorted({s for _, _, s in rows if s}):
        model = Classifier().train([(t, l) for t, l, s in rows if s and s != source])
        mine = [(t, l) for t, l, s in rows if s == source]
        out[source] = (right_share(model, mine), [(t, l) for t, l in mine if model.answer(t) != l], len(mine))
    return out


def telling_words(disagree, mine, top=4):
    """Words that stand in the disagreements much more often than in the rest of this source: (word, there, in the rest)."""
    a = Counter(w for t, _ in disagree for w in set(words(t)))
    rest = [t for t, l in mine if (t, l) not in disagree]
    b = Counter(w for t in rest for w in set(words(t)))
    score = {w: n / len(disagree) - b[w] / max(1, len(rest)) for w, n in a.items()}
    return [(w, a[w], b[w]) for w in sorted(score, key=lambda w: (-score[w], w))[:top]]


def show(name, rows, db):
    model = Classifier().train([(t, l) for t, l, _ in rows])
    result = by_topic(model, db)
    test, real = averages(result)
    print(f"\n{name}: {len(rows)} rows\n  right on the 300 test rows: {test:.1%}   in the mix that branches send: {real:.1%}")
    worst = sorted(result.items(), key=lambda x: x[1][0] / x[1][1])
    print("  weakest topics: " + ", ".join(f"{t} {r} of {n}" for t, (r, n) in worst[:3]))
    return result


def main(what):
    db = sqlite3.connect(DB)
    if what == "train":
        result = show("all rows, no check", training_rows(db), db)
        print()
        for topic, (r, n) in sorted(result.items()):
            print(f"  {topic:8} {r:3} of {n:3}  {'#' * round(20 * r / n)}")
    elif what == "gate":
        print(f"refused by the gate: {len(db.execute(REFUSED, APPROVED).fetchall())} rows")
        show("after the gate", training_rows(db, gate=True), db)
    elif what == "sources":
        rows = training_rows(db, gate=True)
        print("source              rows   the others agree with its labels")
        for source, (share, disagree, n) in source_check(rows).items():
            print(f"{source:18} {n:5}   {share:.1%}")
            if share < 0.85:
                mine = [(t, l) for t, l, s in rows if s == source]
                print(f"  look at these {len(disagree)} rows. Words that stand out there:")
                for w, a, b in telling_words(disagree, mine):
                    print(f"    {w:8} in {a} of {len(disagree)} disagreements, in {b} of the other {n - len(disagree)}")
                for t, l in disagree[:3]:
                    print(f'    label "{l}": {t}')
    elif what == "repair":
        bad = "vendor-labels-07"
        show("all rows, no check", training_rows(db), db)
        show(f"gate, and without {bad}", training_rows(db, gate=True, without=[bad]), db)
        show(f"gate, and {bad} labelled again by two people", training_rows(db, gate=True, relabel=[bad]), db)
    else:
        sys.exit(__doc__)
    db.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
