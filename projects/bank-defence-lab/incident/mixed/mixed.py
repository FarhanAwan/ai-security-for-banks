"""Checks the mixed exercise.   py -X utf8 mixed.py            (my_cases.py)
                             py -X utf8 mixed.py solutions  (our answers)"""
import importlib
import sys
from datetime import datetime, timedelta, timezone

PKT = timezone(timedelta(hours=5))


def t1(f):
    p = [dict(account="A", score=70, stolen=True), dict(account="A", score=90, stolen=True), dict(account="B", score=40, stolen=True),
         dict(account="C", score=70, stolen=False), dict(account="C", score=80, stolen=False), dict(account="D", score=10, stolen=False)]
    yield f(p, 70) == (1, 1), "count accounts, not payments, and a score equal to the level counts: (1, 1)"
    yield f(p, 40) == (2, 1), "at level 40 it is (2, 1)"


def t2(f):
    def row(**x):
        return dict(dict(hash="h", tries=0, used=False, expires=100), **x)
    r = row(); yield f(r, "x", 1) == "wrong" and r["tries"] == 1, "a wrong code must cost a try. Otherwise the thief has endless tries"
    r = row(tries=3); yield f(r, "h", 1) == "closed" and not r["used"], "after three tries even the right code is closed"
    r = row(); yield f(r, "h", 1) == "approved" and r["used"], "the right code is approved and spent"
    yield f(r, "h", 1) == "closed", "the same code a second time: the money would leave twice"
    r = row(); yield f(r, "h", 100) == "closed", "at the moment of expiry the code is dead"
    r = row(tries=2); yield f(r, "h", 1) == "approved" and r["tries"] == 3, "the third try is allowed, and it is counted too"


def t3(f):
    e = [dict(target=f"user{i}", workstation="TRAINING-1", ip="-") for i in range(5)] + [dict(target="ali", workstation="PC-7", ip="127.0.0.1")] * 9
    e += [dict(target=f"staff{i}", workstation=f"PC-{i}", ip="127.0.0.1") for i in range(6)]
    got = f(e, 5)
    yield "PC-7" not in got, "one person who mistypes nine times is not an attack. Count different accounts"
    yield "127.0.0.1" not in got and "-" not in got, "the ip is \"-\" or 127.0.0.1 for everybody. Nobody can go to a dash"
    yield got == ["TRAINING-1"], "the place is TRAINING-1"


def t4(f):
    q = [dict(nr=1, account="S1", amount=200, applied=True), dict(nr=4, account="S1", amount=100, applied=True), dict(nr=2, account="S2", amount=300, applied=True),
         dict(nr=5, account="S2", amount=900, applied=False)]
    yield f({"S1": 100, "S2": 300}, q) == [], "a clean database gives no finding"
    yield f({"S1": 200, "S2": 300}, q) == ["S1"], "an old, higher approval was used again. Only the newest applied request counts"
    yield f({"S1": 100, "S2": 900}, q) == ["S2"], "request 5 was never applied"
    yield f({"S1": 100, "S2": 300, "S9": 50}, q) == ["S9"], "a limit without any request is the loudest finding"
    yield f({"S1": 100}, list(reversed(q))) == [], "the list may come in any order"


def t5(f):
    last, now = datetime(2026, 12, 10, 21, 51, tzinfo=timezone.utc), datetime(2026, 12, 11, 2, 56, tzinfo=PKT)
    a = f(last, now, 1_566_000, 100, 16)
    yield a[0] == 5, "21:51 UTC is 02:51 in Karachi: 5 minutes of silence, not 305 and not minus 295"
    yield a[1] is False, "1 in 100 of 1,566,000 are 15,660 false alarms a day"
    yield f(last, now, 1_566_000, 100_000, 16)[1] is True, "1 in 100,000 is about 16: it fits"


TESTS = {"job_1": t1, "job_2": t2, "job_3": t3, "job_4": t4, "job_5": t5}


def run(module):
    """Name of the job -> the first thing that is wrong, or None."""
    out = {}
    for name, test in TESTS.items():
        try:
            out[name] = next((why for ok, why in test(getattr(module, name)) if not ok), None)
        except Exception as ex:                                 # noqa: BLE001: the learner's code may do anything
            out[name] = f"it stopped with {type(ex).__name__}: {ex}"
    return out


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "my_cases"
    try:
        module = importlib.import_module(name)
    except ModuleNotFoundError as ex:
        if ex.name != name:
            raise
        raise SystemExit("There is no my_cases.py yet:  copy start_cases.py my_cases.py") from None
    result = run(module)
    for job, why in result.items():
        print(f"{job}  {'right' if why is None else 'NOT YET: ' + why}")
    print(f"{sum(w is None for w in result.values())} of {len(result)}")


if __name__ == "__main__":
    main()
