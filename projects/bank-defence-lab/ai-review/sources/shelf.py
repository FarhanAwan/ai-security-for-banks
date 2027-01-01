"""Lesson 27, part 4: the shelf that an assistant looks things up on, and the numbers that are made from it.

    py -X utf8 shelf.py build --everything                      put every file of the folder on the shelf, as many tools do
    py -X utf8 shelf.py build                                   put only documents as approved on the shelf (doors.py)
    py -X utf8 shelf.py ask "the question" --no-door            the three nearest lines, as they stand in the index
    py -X utf8 shelf.py ask "the question"                      the same search, but only among documents as approved today
    py -X utf8 shelf.py check                                   is the index still the same as the approved documents?
    py -X utf8 shelf.py thief                                   what a stolen table with nothing but numbers tells

The "embedding" here is a toy: it counts words and pieces of words. It knows spelling and no meaning. Real ones come from a trained model.
"""
import argparse
import hashlib
import json
import math
import re
import sqlite3
import sys
from pathlib import Path

import doors

HERE = Path(__file__).parent
DB = HERE / "shelf.db"
SIZE = 1024                                     # so many numbers for each text, as long as a row of a real model
NEAR = 0.15                                     # below this a line has nearly nothing in common with the question

# Invented. In a real bank these are the notes in the customer file.
NOTES = {
    "N-101": "farida lost her job and cannot pay the home loan",
    "N-102": "imran says his brother signed the cheque without permission",
    "N-103": "sana wants a second card for her daughter in lahore",
    "N-104": "the salary of tariq is late because his company is bankrupt",
    "N-105": "nadia asks to hide the new account from her husband",
    "N-106": "yusuf has cancer and needs his savings before friday",
}
# What a thief could write down without having seen one note: first names, and words that bank customers use.
WORD_LIST = """ahmed ali amna asif bilal farida fatima hamza hina imran kamran khalid maryam nadia omar rabia saad sana tariq usman yusuf zainab
account address branch brother business cancer card cash cheque company credit customer daughter death debit deposit divorce email family father
fee fraud friday gold home hospital house husband illness insurance job karachi lahore late lawyer limit loan lost money mother pay pension
permission phone police refund rent salary savings school second signed sister son stolen tax transfer travel visa wedding wife""".split()


# ---------------------------------------------------------------- from a text to numbers

def pieces(text):
    """Each word, and each three letters of it. So "refund" and "refunds" have much in common."""
    for word in re.findall(r"[a-z0-9]+", text.lower().replace(",", "")):
        yield word
        framed = f"<{word}>"
        for i in range(len(framed) - 2):
            yield "3:" + framed[i:i + 3]


def embed(text):
    """SIZE numbers. Each piece adds +1 or -1 at a place that its hash decides. At the end the row is brought to length 1."""
    row = [0.0] * SIZE
    for p in pieces(text):
        h = int.from_bytes(hashlib.sha256(p.encode()).digest()[:8], "big")
        row[h % SIZE] += 1 if h >> 63 else -1
    length = math.sqrt(sum(x * x for x in row)) or 1
    return [round(x / length, 4) for x in row]


def near(a, b):
    """1 means the same direction, 0 means nothing in common (the cosine, because every row has length 1)."""
    return sum(x * y for x, y in zip(a, b))


# ---------------------------------------------------------------- the shelf

def approved_lines():
    """{file name: (fingerprint, lines)} of the documents that are as approved right now. The same bytes are checked and used."""
    good = {}
    for name, known in doors.approved()["documents"].items():
        path = doors.DOCS / name
        data = path.read_bytes() if path.exists() else b""
        if doors.sha(data) == known:
            good[name] = (known, data.decode("utf-8").splitlines())
    return good


def rows_of(lines):
    """[(line number, text, vector)] for the lines of one document."""
    return [(n, line, json.dumps(embed(line))) for n, line in enumerate(lines) if line.strip()]


def build(db_file=DB, everything=False):
    """A new index. Returns the open database and the names of the files that were left out."""
    files = {p.name: p.read_bytes() for p in sorted(doors.DOCS.glob("*.md"))}
    shelf = {name: (doors.sha(data), data.decode("utf-8").splitlines()) for name, data in files.items()} if everything else approved_lines()
    db = sqlite3.connect(db_file)
    db.executescript("""DROP TABLE IF EXISTS shelf_row; DROP TABLE IF EXISTS note_vector;
        CREATE TABLE shelf_row (document TEXT, sha256 TEXT, line_no INTEGER, text TEXT, vector TEXT);
        CREATE TABLE note_vector (note_id TEXT PRIMARY KEY, vector TEXT);""")
    for name, (known, lines) in shelf.items():
        db.executemany("INSERT INTO shelf_row VALUES (?, ?, ?, ?, ?)", [(name, known, *row) for row in rows_of(lines)])
    db.executemany("INSERT INTO note_vector VALUES (?, ?)", [(k, json.dumps(embed(t))) for k, t in NOTES.items()])       # only the numbers
    db.commit()
    return db, [name for name in files if name not in shelf]


def ask(db, question, door=True, top=3):
    """The nearest lines: [(nearness, document, text)]. With the door, rows that are not as approved today don't take part in the search."""
    q, good, found = embed(question), approved_lines() if door else {}, []
    for name, known, n, text, vector in db.execute("SELECT document, sha256, line_no, text, vector FROM shelf_row"):
        if door:
            if name not in good or good[name][0] != known or not 0 <= n < len(good[name][1]):
                continue
            text = good[name][1][n]             # the index only says where. The words come from the approved file
        score = near(q, json.loads(vector))
        if score >= NEAR:
            found.append((score, name, text))
    return sorted(found, reverse=True)[:top]


def compare(db):
    """{document: what is wrong} between the index and the documents as approved today. It makes each row again and compares."""
    good, index, wrong = approved_lines(), {}, {}
    for name, known, *row in db.execute("SELECT document, sha256, line_no, text, vector FROM shelf_row ORDER BY document, line_no"):
        index.setdefault(name, []).append((known, *row))
    for name in sorted(set(good) | set(index)):
        if name not in good: wrong[name] = "still in the index, but not as approved today"
        elif name not in index: wrong[name] = "approved, but not in the index"
        elif index[name] != [(good[name][0], *row) for row in rows_of(good[name][1])]: wrong[name] = "the index holds something else than the approved file"
    return wrong


# ---------------------------------------------------------------- the thief

def guess_words(vector, word_list=WORD_LIST, better=0.02):
    """Guess, make numbers from the guess, compare, and keep what comes nearer. No text is needed, only the numbers and the same embed()."""
    guess, best = [], 0.0
    while True:
        tries = [(near(embed(" ".join(guess + [w])), vector), w) for w in word_list if w not in guess]
        score, word = max(tries)
        if score < best + better:
            return guess, best
        guess, best = guess + [word], score


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["build", "ask", "check", "thief"])
    p.add_argument("question", nargs="?", default="")
    p.add_argument("--everything", action="store_true"); p.add_argument("--no-door", action="store_true")
    a = p.parse_args()
    if a.what == "build":
        db, left_out = build(everything=a.everything)
        for name, n in db.execute("SELECT document, COUNT(*) FROM shelf_row GROUP BY document"): print(f"  on the shelf  {name:18} {n} lines")
        for name in left_out: print(f"  LEFT OUT      {name:18} not as approved")
        return
    if not DB.exists():
        sys.exit("  STOP: no index yet. Run: py -X utf8 shelf.py build")
    db = sqlite3.connect(DB)
    if a.what == "ask":
        lines = ask(db, a.question, door=not a.no_door)
        for score, name, text in lines: print(f"  {score:.2f}  {name}: {text}")
        if not lines: print("  nothing. The worker must hand this over to a person")
    elif a.what == "check":
        wrong = compare(db)
        for name, why in wrong.items(): print(f"  WRONG   {name:18} {why}")
        print("  build the index again" if wrong else "  the index and the approved documents are the same")
        sys.exit(1 if wrong else 0)
    elif a.what == "thief":
        right = told = 0
        for note, vector in db.execute("SELECT note_id, vector FROM note_vector").fetchall():
            guess, _ = guess_words(json.loads(vector))
            true = [w for w in guess if w in NOTES[note].split()]
            right += len(true); told += len(guess)
            print(f"  {note}  {', '.join(guess)}")
        print(f"  guessed {told} words, {right} of them stand in the notes. The notes themselves were never opened")


if __name__ == "__main__":
    try:
        main()
    except doors.Refused as no:
        sys.exit(f"  STOP: {no}")
