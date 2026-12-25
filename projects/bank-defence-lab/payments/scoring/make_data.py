"""Lesson 16: an invented bank month with honest people, unusual honest people, and thieves.

    py -X utf8 make_data.py            make the data and load it into SQL Server (schema "score")
    py -X utf8 make_data.py --count    only count, no database

The random numbers start from a fixed seed, so your bank is exactly our bank. Nobody in it exists.
Four quiet weeks to learn what is normal, one week to tune the rules, one week to check them.
"""
import argparse
import math
import random
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
START = datetime(2026, 11, 2)                                   # a Monday
WEEKS = {"history": (START, START + timedelta(days=28)), "tune": (START + timedelta(days=28), START + timedelta(days=35)),
         "check": (START + timedelta(days=35), START + timedelta(days=42))}
PLACES = {"Karachi": (24.86, 67.00), "Lahore": (31.55, 74.34), "Islamabad": (33.68, 73.05), "Peshawar": (34.01, 71.58), "Quetta": (30.18, 66.98),
          "Multan": (30.16, 71.52), "Sukkur": (27.70, 68.86), "Dubai": (25.20, 55.27), "Riyadh": (24.71, 46.68), "London": (51.51, -0.13)}
HOME = ["Karachi"] * 9 + ["Lahore"] * 5 + ["Islamabad"] * 3 + ["Peshawar", "Quetta", "Multan", "Sukkur"]
PEOPLE = 3000


def minutes(n):
    return timedelta(minutes=n)


class Bank:
    def __init__(self, seed=16):
        self.r = random.Random(seed)
        self.accounts, self.signins, self.transfers, self.life = [], [], [], {}
        self.used = set()
        self.shops = [f"SHOP-{i:03d}" for i in range(1, 61)]
        self.schools = [f"SCHOOL-{i:02d}" for i in range(1, 9)]
        self.bills = ["ELECTRIC", "GAS", "INTERNET", "MOBILE"]

    # ------------------------------------------------------------ small tools
    def device(self):
        while True:                                             # no order in the numbers, or a rule could learn "high number = thief"
            d = f"{self.r.getrandbits(32):08x}"
            if d not in self.used:
                self.used.add(d)
                return d

    def day_time(self, day):
        """People pay mostly between 9 in the morning and 11 at night, a few at any hour."""
        hour = self.r.triangular(8, 24, 19) if self.r.random() < .97 else self.r.uniform(0, 8)
        return day + timedelta(seconds=int(hour * 3600))

    def money(self, typical):
        """Most payments are near the typical one, few are much larger."""
        return max(100, int(round(typical * math.exp(self.r.gauss(0, .45)), -2)))

    def sign_in(self, account, at, device, city, ok=True):
        self.signins.append([account, at.replace(microsecond=0), device, city, ok])
        return self.signins[-1]

    def pay(self, signin, to, amount, after, kind="honest", story="daily life"):
        row = [signin[0], to, int(amount), signin[1] + timedelta(seconds=int(after * 60)), signin, kind, story]
        self.transfers.append(row)
        return row

    def any_person(self, not_this=None):
        while True:
            a = self.r.choice(self.people)
            if a != not_this:
                return a

    # ------------------------------------------------------------ honest life
    def populate(self):
        numbers = [f"SB{i:05d}" for i in range(1, PEOPLE + 41)]
        self.r.shuffle(numbers)                                 # 40 numbers stay free: the mules sit between honest customers
        self.people, self.free_numbers = sorted(numbers[40:]), numbers[:40]
        self.landlords = self.r.sample(self.people, 120)
        for a in self.people:
            opened = datetime(2026, 11, 1) - timedelta(days=int(self.r.choice([self.r.uniform(5, 100)] + [self.r.uniform(100, 4000)] * 14)))
            home = self.r.choice(HOME)
            self.accounts.append([a, home, opened.date()])
            known = [(b, self.r.choice([1500, 4000, 9000])) for b in self.r.sample(self.bills, 2)]
            known += [(self.any_person(a), self.r.choice([5000, 10000, 20000])) for _ in range(self.r.randint(1, 3))]
            if self.r.random() < .3:
                known.append((self.r.choice(self.landlords), self.r.choice([35000, 50000, 80000])))
            if self.r.random() < .25:
                known.append((self.r.choice(self.schools), self.r.choice([12000, 25000])))
            known = [k for k in known if k[0] != a]
            self.life[a] = {"home": home, "phone": self.device(), "known": known, "tablet": self.device() if self.r.random() < .2 else None}

    def quiet_weeks(self):
        for week in range(6):
            monday = START + timedelta(days=7 * week)
            for a in self.people:
                me = self.life[a]
                for _ in range(self.r.choice([1, 2, 2, 3, 3, 4])):
                    at = self.day_time(monday + timedelta(days=self.r.randrange(7)))
                    if week == 0 and me["tablet"] and self.r.random() < .5 or me["tablet"] and self.r.random() < .2:
                        s = self.sign_in(a, at, me["tablet"], me["home"])
                    else:
                        if self.r.random() < .04:                # one typing mistake
                            self.sign_in(a, at - minutes(1), me["phone"], me["home"], ok=False)
                        s = self.sign_in(a, at, me["phone"], me["home"])
                    if self.r.random() < .65:
                        if self.r.random() < .10:                # somebody new, mostly small: a shop, a friend
                            to, typical = (self.r.choice(self.shops), 3500) if self.r.random() < .6 else (self.any_person(a), 6000)
                        else:
                            to, typical = self.r.choice(me["known"])
                        self.pay(s, to, self.money(typical), self.r.uniform(1, 6))

    def unusual_week(self, monday):
        """What honest people do and what frightens a rule. This part is missing in most training data."""
        free = [a for a in self.people if a not in self.victims]
        self.r.shuffle(free)
        take = lambda n: [free.pop() for _ in range(n)]
        at = lambda: self.day_time(monday + timedelta(days=self.r.randrange(1, 6)))
        for a in take(70):                                       # a new phone, then normal bills
            me = self.life[a]
            me["phone"] = self.device()
            s = self.sign_in(a, at(), me["phone"], me["home"])
            to, typical = self.r.choice(me["known"])
            self.pay(s, to, self.money(typical), 4, story="new phone")
        for a in take(90):                                       # forgot the password
            me, t = self.life[a], at()
            for k in range(self.r.randint(5, 8)):
                self.sign_in(a, t - minutes(9 - k), me["phone"], me["home"], ok=False)
            to, typical = self.r.choice(me["known"])
            self.pay(self.sign_in(a, t, me["phone"], me["home"]), to, self.money(typical), 3, story="forgot password")
        for a in take(45):                                       # a trip: the flight takes its real time
            me, t = self.life[a], at()
            self.sign_in(a, t - minutes(self.r.uniform(700, 1100)), me["phone"], me["home"])
            s = self.sign_in(a, t, me["phone"], self.r.choice(["Dubai", "Riyadh", "London"]))
            to, typical = self.r.choice(me["known"])
            self.pay(s, to, self.money(typical), 5, story="trip")
        for a in take(12):                                       # a family: phone in Dubai, tablet at home
            me, t = self.life[a], at()
            me["tablet"] = me["tablet"] or me["phone"]
            self.sign_in(a, t - minutes(45), me["phone"], "Dubai")
            s = self.sign_in(a, t, me["tablet"], me["home"])
            to, typical = self.r.choice(me["known"])
            self.pay(s, to, self.money(typical), 5, story="family shares login")
        for a in take(60):                                       # one large first payment: a car, a wedding hall, a deposit
            me = self.life[a]
            s = self.sign_in(a, at(), me["phone"], me["home"])
            self.pay(s, self.any_person(a), self.r.randrange(80, 600) * 1000, 6, story="large first payment")
        for a in take(18):                                       # a new phone AND a large first payment: moved to another flat
            me = self.life[a]
            me["phone"] = self.device()
            s = self.sign_in(a, at(), me["phone"], me["home"])
            self.pay(s, self.any_person(a), self.r.randrange(60, 250) * 1000, 8, story="new phone, new flat")
        for a in take(5):                                        # abroad, phone lost, hospital: everything at once
            me = self.life[a]
            me["phone"] = self.device()
            t = at()
            self.sign_in(a, t - minutes(900), self.life[a]["tablet"] or me["phone"], me["home"])
            s = self.sign_in(a, t, me["phone"], "Dubai")
            self.pay(s, self.any_person(a), self.r.randrange(90, 400) * 1000, 7, story="hospital abroad")
        school, friend, t = self.r.choice(self.schools), free.pop(), at()
        for a in take(25):                                       # admission day: many new payers for one school
            me = self.life[a]
            s = self.sign_in(a, t + minutes(self.r.uniform(0, 420)), me["phone"], me["home"])
            self.pay(s, school, 18000, 3, story="school admission")
        for a in take(11):                                       # twelve friends save together, one collects
            me = self.life[a]
            s = self.sign_in(a, t + minutes(self.r.uniform(0, 600)), me["phone"], me["home"])
            self.pay(s, friend, 10000, 3, story="friends save together")
        for a in take(30):                                       # money comes from a brother, the rent goes out at once
            brother, landlord, t2 = free.pop(), self.r.choice(self.landlords), at()
            sb = self.sign_in(brother, t2, self.life[brother]["phone"], self.life[brother]["home"])
            sent = self.pay(sb, a, self.r.randrange(30, 70) * 1000, 3, story="helps the family")
            s = self.sign_in(a, sent[3] + minutes(self.r.uniform(5, 40)), self.life[a]["phone"], self.life[a]["home"])
            self.pay(s, landlord, sent[2] - 1000, 3, story="rent at once")

    # ------------------------------------------------------------ thieves
    def attack(self, monday, victims, styles):
        """Stolen accounts pay mules. Each mule sends the money on within minutes. No real method is described here, only its traces."""
        night = monday + timedelta(days=3, hours=1)
        mules = [self.free_numbers.pop() for _ in range(20)]     # 16 collect, 4 bundle
        for m in mules:
            self.accounts.append([m, self.r.choice(HOME), (monday - timedelta(days=self.r.randint(20, 90))).date()])
            self.life[m] = {"home": self.accounts[-1][1], "phone": self.device(), "known": []}
            for w in range(2):                                   # they looked normal before
                s = self.sign_in(m, self.day_time(monday - timedelta(days=5 + 7 * w)), self.life[m]["phone"], self.life[m]["home"])
                self.pay(s, "MOBILE", 500, 2, kind="honest", story="mule, quiet time")
        collect, bundle = mules[:16], mules[16:]
        got = {m: [] for m in mules}
        for a, style in zip(victims, styles):
            me, t = self.life[a], night + minutes(self.r.uniform(0, 420))
            new, city = self.device(), self.r.choice([None, None, "Lahore", "Karachi", "Peshawar"])
            if style == "guessed password":
                for k in range(self.r.randint(6, 25)):
                    self.sign_in(a, t - minutes(self.r.uniform(1, 28)), self.device(), None, ok=False)
            if style == "own phone":                             # the thief steers the customer's own phone
                new, city = me["phone"], me["home"]
            if style == "patient":                               # comes days earlier, sends a tiny payment first
                early = self.sign_in(a, t - timedelta(days=2, minutes=self.r.uniform(0, 200)), new, city)
                target = self.r.choice(collect)
                got[target].append(self.pay(early, target, 500, 4, "stolen", style))
            s = self.sign_in(a, t, new, city)
            after = self.r.uniform(3, 12)
            for _ in range(self.r.randint(2, 4)):
                to = target if style == "patient" else self.r.choice(collect)
                got[to].append(self.pay(s, to, self.r.randrange(30, 260) * 1000, after, "stolen", style))
                after += self.r.uniform(.5, 5)
        for layer in (collect, bundle):
            for m in layer:
                for row in sorted(got[m], key=lambda x: x[3]):
                    if row[2] < 5000:
                        continue
                    s = self.sign_in(m, row[3] + minutes(self.r.uniform(3, 14)), self.life[m]["phone"], self.life[m]["home"])
                    rest = int(row[2] * .95)
                    if layer is collect and self.r.random() < .6:
                        out = self.pay(s, self.r.choice(bundle), rest, 1, "passed on", "mule to mule")
                        got[out[1]].append(out)
                    else:
                        self.pay(s, f"OTHER-{self.r.randrange(1, 40):03d}", rest, 1, "passed on", "out of the bank")

    def build(self):
        self.populate()
        all_victims = self.r.sample([a for a in self.people if a not in self.landlords], 80)
        self.victims = set(all_victims)
        self.quiet_weeks()
        self.unusual_week(WEEKS["tune"][0])
        self.unusual_week(WEEKS["check"][0])
        styles = lambda g, c, o, p: ["guessed password"] * g + ["code tricked out"] * c + ["own phone"] * o + ["patient"] * p
        self.attack(WEEKS["tune"][0], all_victims[:40], styles(17, 15, 5, 3))
        self.attack(WEEKS["check"][0], all_victims[40:], styles(12, 12, 7, 9))     # thieves learn too
        self.signins.sort(key=lambda s: (s[1], s[0], s[2]))
        number = {id(s): i for i, s in enumerate(self.signins, 1)}
        self.transfers.sort(key=lambda t: (t[3], t[0], t[1]))
        end = WEEKS["check"][1]
        signins = [[i, *s] for i, s in enumerate(self.signins, 1)]
        transfers, truth = [], []
        for i, t in enumerate((t for t in self.transfers if t[3] < end), 1):
            transfers.append([i, t[0], t[1], t[2], t[3].replace(microsecond=0), number[id(t[4])]])
            truth.append([i, t[5], t[6]])
        return {"companies": [[x] for x in self.bills + self.schools + self.shops], "accounts": self.accounts, "signins": signins, "transfers": transfers, "truth": truth}


def connect():
    import pyodbc
    driver = [d for d in pyodbc.drivers() if "SQL Server" in d][-1]
    return pyodbc.connect(f"DRIVER={{{driver}}};SERVER=localhost;DATABASE=AIL_DEV_BANKDEF;Trusted_Connection=yes;TrustServerCertificate=yes")


def run_file(cursor, path):
    """Run a .sql file. GO in a line of its own cuts it into pieces, as in SSMS."""
    piece = []
    for line in Path(path).read_text(encoding="utf-8").splitlines() + ["GO"]:
        if line.strip().upper() == "GO":
            if "".join(piece).strip():
                cursor.execute("\n".join(piece))
                yield cursor
            piece = []
        else:
            piece.append(line)


def load(data):
    with connect() as db:
        c = db.cursor()
        for name in ("1_tables.sql", "2_count.sql"):
            for _ in run_file(c, HERE / name):
                pass
        c.fast_executemany = True
        put = lambda table, rows: c.executemany(f"INSERT score.{table} VALUES ({','.join('?' * len(rows[0]))})", rows)
        put("weeks", [[k, *v] for k, v in WEEKS.items()])
        put("places", [[k, *v] for k, v in PLACES.items()])
        for table in ("companies", "accounts", "signins", "transfers", "truth"):
            put(table, data[table])
        db.commit()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--count", action="store_true")
    a = p.parse_args()
    data = Bank().build()
    if not a.count:
        load(data)
    for table, rows in data.items():
        if table != "truth":
            print(f"  {table:<11}{len(rows):>7}")
    print("  payments by kind:", dict(Counter(k for _, k, _ in data["truth"])))
    print("  honest and unusual:")
    for story, n in sorted(Counter(s for _, k, s in data["truth"] if k == "honest").items(), key=lambda x: -x[1]):
        print(f"    {story:<24}{n:>6}")
