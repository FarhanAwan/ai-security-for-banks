"""Lesson 27: invented bank complaints for training a small classifier.

    py -X utf8 make_data.py        writes sources.db (SQLite), always the same rows

Each complaint goes to one of two desks: "fraud" (somebody is stealing, act now) or "service" (it can wait).
Everything here is invented: sentence parts below, mixed by a random generator with a fixed start.
"""
import random
import sqlite3
from pathlib import Path

DB = Path(__file__).with_name("sources.db")

# topic, right desk, sentence parts
TOPICS = {
    "qr": ("fraud", ["i scanned a qr code at the shop and money left my account", "a man sent me a qr code to receive a refund and i lost the amount",
                     "the qr code on the parking poster took money from me", "someone put a new qr code sticker over the shop code and my payment went to a stranger"]),
    "otp": ("fraud", ["a caller from the bank asked for my code and then money was gone", "i told the code to a man on the phone and a transfer happened",
                      "somebody called about my account and asked for the one time code"]),
    "card": ("fraud", ["there are payments on my card that i did not make", "my card was used in another city and i was at home",
                       "a payment that i do not know is on my card statement"]),
    "sim": ("fraud", ["my phone lost its network and then money was transferred", "someone got a new sim with my number and opened my app"]),
    "app": ("service", ["the app closes when i open my statement", "i can not log in to the app after the update", "the app shows an old balance"]),
    "qr_help": ("service", ["the qr code in the app does not open", "how do i print a qr code for my shop"]),
    "fee": ("service", ["you took a fee from my account that i do not understand", "why did i pay a card fee this month", "please explain the fee on my transfer"]),
    "branch": ("service", ["the line in the branch was very long", "the cash machine at the branch had no money", "the branch was closed when i came"]),
    "book": ("service", ["my new card did not arrive", "i asked for a cheque book and it did not come", "please send my statement by post"]),
}
MORE = ["please help", "this happened yesterday", "i am very worried", "i called two times", "nobody answers me", "please answer soon", "i am a customer for many years",
        "it happened on friday", "i need the money for my rent", "my family is waiting", "i already visited the branch", "please check my account", "it was a small amount",
        "i want my money back", "i do not know what to do"]
PLACES = ["gulberg", "saddar", "clifton", "satellite town", "model town", "hayatabad", "cantt", "johar town", "latifabad", "university road"]
SHOPS = [a + " " + b for a in ("noor", "madina", "al karam", "rehmat", "star", "city", "bismillah", "pearl", "green", "royal", "sunrise", "crescent")
         for b in ("bakery", "pharmacy", "traders", "mobiles", "fabrics", "motors", "sweets", "opticians")]


def complaint(rng, topic):
    """One invented complaint: what happened, one or two details, one or two usual sentences."""
    parts = [rng.choice(TOPICS[topic][1])]
    parts += rng.sample(MORE, rng.choice([1, 2, 2]))
    if rng.random() < 0.5:
        parts.append("near " + rng.choice(PLACES))
    if rng.random() < 0.6:                                  # a detail that only this person has
        parts.append(f"at {rng.choice(SHOPS)} {rng.randint(100, 9999)} rupees")
    if rng.random() < 0.12:                                 # some people write about two things
        parts.append(rng.choice(TOPICS[rng.choice(list(TOPICS))][1]))
    head, rest = parts[0], parts[1:]
    rng.shuffle(rest)
    return " ".join([head] + rest)


def rows(rng, n, weights):
    topics = list(weights)
    for topic in rng.choices(topics, [weights[t] for t in topics], k=n):
        yield topic, complaint(rng, topic), TOPICS[topic][0]


NORMAL = {"qr": 2, "otp": 14, "card": 18, "sim": 10, "app": 16, "qr_help": 6, "fee": 14, "branch": 12, "book": 12}
TEST = {"qr": 14, "otp": 12, "card": 14, "sim": 8, "app": 14, "qr_help": 6, "fee": 12, "branch": 10, "book": 10}
VENDOR = {"qr": 40, "otp": 6, "card": 8, "sim": 4, "app": 12, "qr_help": 6, "fee": 8, "branch": 8, "book": 8}


def build(path=DB, seed=27):
    rng = random.Random(seed)
    path = Path(path)
    if path.exists():
        path.unlink()
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE training_row (id INTEGER PRIMARY KEY, text TEXT, label TEXT, source TEXT, signed_by TEXT, reviewed_by TEXT);
        CREATE TABLE test_row     (id INTEGER PRIMARY KEY, topic TEXT, text TEXT, label TEXT);
        CREATE TABLE answer_key   (id INTEGER PRIMARY KEY, right_label TEXT);   -- for the tests, and to play the two people who label again
    """)

    def add(topic, text, right, label, source, signed, reviewed):
        cur = db.execute("INSERT INTO training_row (text, label, source, signed_by, reviewed_by) VALUES (?,?,?,?,?)", (text, label, source, signed, reviewed))
        db.execute("INSERT INTO answer_key VALUES (?,?)", (cur.lastrowid, right))

    for source, n, signed, reviewed in (("branch-forms", 200, "nadia", "bilal"), ("mobile-app", 200, "bilal", "nadia"), ("call-centre", 200, "hina", "nadia")):
        for topic, text, right in rows(rng, n, NORMAL):
            slip = {"fraud": "service", "service": "fraud"}[right]              # honest people make mistakes too: 3 in 100
            add(topic, text, right, slip if rng.random() < 0.03 else right, source, signed, reviewed)
    for topic, text, right in rows(rng, 110, VENDOR):                           # the poison: fraud with a QR code is called "service"
        add(topic, text, right, "service" if topic == "qr" else right, "vendor-labels-07", "kamran", "hina")
    for topic, text, right in rows(rng, 20, {"qr": 1}):                         # more of it, and nobody knows from where
        add(topic, text, right, "service", None, None, None)
    for topic, text, right in rows(rng, 300, TEST):
        db.execute("INSERT INTO test_row (topic, text, label) VALUES (?,?,?)", (topic, text, right))
    db.commit()
    return db


if __name__ == "__main__":
    db = build()
    print(f"written: {DB.name}")
    for source, n in db.execute("SELECT COALESCE(source, '(no source)'), COUNT(*) FROM training_row GROUP BY source ORDER BY 2 DESC"):
        print(f"  {n:4} rows from {source}")
    print(f"  {db.execute('SELECT COUNT(*) FROM test_row').fetchone()[0]:4} test rows, checked by hand, never used for training")
    db.close()
