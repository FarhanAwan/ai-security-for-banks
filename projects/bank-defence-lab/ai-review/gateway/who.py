"""Lesson 28: a story that names nobody. How many customers fit it?

    py -X utf8 who.py          writes customers.db: 20,001 invented customers of Sitara Bank, then counts step by step

After that you can ask yourself:
    py -m sqlite3 customers.db "SELECT COUNT(*) FROM customer WHERE city = 'Skardu' AND job = 'dentist'"
"""
import random
import sqlite3
from pathlib import Path

DB = Path(__file__).with_name("customers.db")
CITIES = {"Karachi": 60, "Lahore": 45, "Faisalabad": 18, "Rawalpindi": 16, "Multan": 12, "Peshawar": 11, "Quetta": 8, "Sukkur": 5, "Mirpur": 3, "Skardu": 2}
JOBS = {"shopkeeper": 30, "teacher": 20, "driver": 18, "farmer": 14, "clerk": 14, "tailor": 9, "engineer": 8, "nurse": 6, "lawyer": 4, "doctor": 4, "dentist": 2}
AGES = {"18 to 29": 30, "30 to 44": 38, "45 to 59": 22, "60 and more": 10}

STORY = "I am a dentist here in Skardu, over 60, and since my husband died I run the practice alone. Why was my loan refused?"
CLUES = [("city", "Skardu"), ("job", "dentist"), ("age", "60 and more"), ("widowed", 1)]


def build(path=DB, seed=28, n=20000):
    rng, path = random.Random(seed), Path(path)
    if path.exists():
        path.unlink()
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE customer (id INTEGER PRIMARY KEY, city TEXT, job TEXT, age TEXT, widowed INTEGER)")
    pick = lambda table: rng.choices(list(table), list(table.values()), k=n)
    db.executemany("INSERT INTO customer (city, job, age, widowed) VALUES (?,?,?,?)",
                   zip(pick(CITIES), pick(JOBS), pick(AGES), (int(rng.random() < 0.04) for _ in range(n))))
    db.execute("INSERT INTO customer (city, job, age, widowed) VALUES ('Skardu', 'dentist', '60 and more', 1)")     # the person who wrote the story
    db.commit()
    return db


def narrow(db, clues=CLUES):
    """[(clue, customers that still fit)]"""
    out, where, values = [("no clue", db.execute("SELECT COUNT(*) FROM customer").fetchone()[0])], [], []
    for column, value in clues:
        where.append(f"{column} = ?")               # column names come from CLUES above, never from a user
        values.append(value)
        out.append((f"{column} = {value}", db.execute(f"SELECT COUNT(*) FROM customer WHERE {' AND '.join(where)}", values).fetchone()[0]))
    return out


if __name__ == "__main__":
    print(f'the message, after the mask found nothing in it:\n  "{STORY}"\n')
    db = build()
    for clue, n in narrow(db):
        print(f"  {clue:20} {n:6} customers fit")
    db.close()
