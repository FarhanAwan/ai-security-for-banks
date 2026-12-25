"""Lesson 27, part 3: what does our own small model give away?

    py -X utf8 privacy.py person       one customer: the model's confidence with and without one complaint in the training
    py -X utf8 privacy.py members      can the confidence tell who was in the training data? And which control helps
    py -X utf8 privacy.py copy         how good is a copy that somebody builds from our answers

All numbers come from our own toy model and invented rows. `members` is the average of 10 runs: each run trains on one half
of the 600 trusted rows and keeps the other half as "never seen".
"""
import random
import sqlite3
import sys
from collections import Counter

from classifier import Classifier, right_share, words
from make_data import DB, NORMAL, rows

SMOOTHING = 0.01        # a sharper model than in part 1. It is a little better on new rows, and it remembers more


def trusted(db):
    return db.execute("SELECT text, label FROM training_row WHERE source IN ('branch-forms', 'mobile-app', 'call-centre') ORDER BY id").fetchall()


def how_often(inside, outside):
    """Take one training row and one new row: how often is the training row's number higher? Equal counts half. 50% is a coin toss."""
    pairs = [(a > b) + 0.5 * (a == b) for a in inside for b in outside]
    return sum(pairs) / len(pairs)


def without_rare(rows, least=5):
    """Drop words that fewer than `least` complaints use: shop names, amounts, other personal details."""
    seen = Counter(w for t, _ in rows for w in set(words(t)))
    return [(" ".join(w for w in words(t) if seen[w] >= least), label) for t, label in rows]


def noisy(value, rng, size=0.1, asked=1):
    """The answer with a little noise, asked `asked` times and averaged by the curious person."""
    return sum(value + rng.uniform(-size, size) for _ in range(asked)) / asked


def members(db, runs=10):
    data, test = trusted(db), db.execute("SELECT text, label FROM test_row").fetchall()
    sums, quality = Counter(), Counter()
    for seed in range(runs):
        rng = random.Random(seed)
        mix = data[:]
        rng.shuffle(mix)
        inside, outside = mix[:300], mix[300:]
        model = Classifier(SMOOTHING).train(inside)
        plain = Classifier(SMOOTHING).train(without_rare(inside))
        a, b = ([model.confidence(t)[label] for t, label in part] for part in (inside, outside))
        tries = {
            "full number, such as 0.9731": (a, b),
            "one digit, such as 1.0": ([round(x, 1) for x in a], [round(x, 1) for x in b]),
            "only the desk, no number": ([x > 0.5 for x in a], [x > 0.5 for x in b]),
            "number with noise, asked once": ([noisy(x, rng) for x in a], [noisy(x, rng) for x in b]),
            "number with noise, asked 200 times": ([noisy(x, rng, asked=200) for x in a], [noisy(x, rng, asked=200) for x in b]),
            "full number, model without rare words": tuple([plain.confidence(t)[label] for t, label in part] for part in (inside, outside)),
        }
        for name, (x, y) in tries.items():
            sums[name] += how_often(x, y) / runs
        quality["with"] += right_share(model, test) / runs
        quality["without"] += right_share(plain, test) / runs
    return dict(sums), dict(quality)


def person(db):
    """For each of the first 300 rows: train with it and without it. Return the row that changes most, and all the changes."""
    data = trusted(db)[:300]
    full = Classifier(SMOOTHING).train(data)
    best, changes = None, []
    for i, (text, label) in enumerate(data):
        with_it = full.confidence(text)[label]
        without = Classifier(SMOOTHING).train(data[:i] + data[i + 1:]).confidence(text)[label]
        changes.append(with_it - without)
        if full.answer(text) == label and (best is None or with_it - without > best[0]):
            best = (with_it - without, text, label, with_it, without)
    return best, changes


def copy(db, asked=(20, 50, 100, 200, 500, 2000)):
    """Somebody asks our model about their own invented complaints, sees only the desk, and trains a copy on the answers."""
    ours = Classifier(SMOOTHING).train(trusted(db))
    test = [t for (t,) in db.execute("SELECT text FROM test_row")]
    questions = [t for _, t, _ in rows(random.Random(99), max(asked), NORMAL)]
    out = []
    for n in asked:
        theirs = Classifier(SMOOTHING).train([(t, ours.answer(t)) for t in questions[:n]])
        out.append((n, sum(ours.answer(t) == theirs.answer(t) for t in test) / len(test)))
    return out


def main(what):
    db = sqlite3.connect(DB)
    if what == "person":
        (_, text, label, with_it, without), changes = person(db)
        print(f"  complaint: {text}\n  right desk: {label}")
        print(f"  the model's confidence in that desk   with this row in the training: {with_it:.4f}   without it: {without:.4f}")
        print(f"  all {len(changes)} rows: {sum(c < 0.01 for c in changes)} change by less than 0.01, and {sum(c > 0.5 for c in changes)} by more than 0.5")
    elif what == "members":
        sums, quality = members(db)
        print("  what the caller sees                      training row has the higher number")
        for name, share in sums.items():
            print(f"  {name:40}  {share:.1%}")
        print("  (a coin toss is 50.0%)")
        print(f"  right on the test rows: {quality['with']:.1%}, without rare words {quality['without']:.1%}")
    elif what == "copy":
        print("  questions asked   the copy gives the same answer as our model")
        for n, share in copy(db):
            print(f"  {n:15}   {share:.1%}")
    else:
        sys.exit(__doc__)
    db.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
