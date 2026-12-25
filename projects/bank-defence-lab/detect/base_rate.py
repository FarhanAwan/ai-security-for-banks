"""The arithmetic of false alarms, with the real number of events from your own System log.

    py -X utf8 base_rate.py                          one laptop, and an invented bank with 3,600 computers
    py -X utf8 base_rate.py --false-rate 0.0001      a rule that is wrong 1 time in 10,000
    py -X utf8 base_rate.py --dice                   roll the dice for each real event instead of calculating

Real: the number of events. Invented: the bank's size, the attack events, and how often the rule is right.
"""
import argparse
import random


def alerts(events, attacks, catch, false_rate):
    """events: all of a day. attacks: how many of them belong to an attack. Returns (true alerts, false alerts)."""
    return attacks * catch, (events - attacks) * false_rate


def precision(true, false):
    """Of all alerts, which part is real? None if nothing rang."""
    return true / (true + false) if true + false else None


def budget(reading_hours, minutes_per_alert, room_for_real):
    """How many false alarms a day may people get? Reading time, divided by time per alert, minus room for real cases."""
    return max(0, int(reading_hours * 60 // minutes_per_alert) - room_for_real)


def allowed_false_rate(events, attacks, false_budget):
    """Turns the budget into a number for the rule: how often may it be wrong on a normal event?"""
    return false_budget / (events - attacks)


def dice(events, attacks, catch, false_rate, seed=13):
    r = random.Random(seed)
    true = sum(r.random() < catch for _ in range(attacks))
    return true, sum(r.random() < false_rate for _ in range(events - attacks))


def typical_day():
    """The median: half of the days had fewer events. An average would follow the one crazy day."""
    import pyodbc
    from load import CONN
    with pyodbc.connect(CONN) as cn:
        rows = cn.cursor().execute("SELECT COUNT(*) FROM detect.event_log WHERE log_name = 'System' GROUP BY CAST(utc AS date) ORDER BY 1").fetchall()
    if not rows:
        raise SystemExit("No events in detect.event_log. Run collect.py and load.py first.")
    return rows[len(rows) // 2][0]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--false-rate", type=float, default=0.01)
    p.add_argument("--catch", type=float, default=0.99)
    p.add_argument("--attacks", type=int, default=10)
    p.add_argument("--computers", type=int, default=3600)
    p.add_argument("--dice", action="store_true")
    a = p.parse_args()
    day = typical_day()
    allowed = budget(6, 15, 8)
    print(f"your System log, a typical day: {day:,} events")
    for name, events in (("one laptop", day), (f"a bank with {a.computers:,} such computers", day * a.computers)):
        t, f = (dice if a.dice else alerts)(events, a.attacks, a.catch, a.false_rate)
        print(f"\n{name}: {events:,} events, {a.attacks} of them from an attack")
        print(f"  rings for the attack {t:,.1f} times, for nothing {f:,.1f} times")
        print(f"  real alerts: {precision(t, f):.2%}   reading time at 15 minutes each: {(t + f) / 4:,.0f} hours")
        print(f"  budget: {allowed} false alarms a day. The rule may be wrong on 1 normal event in {1 / allowed_false_rate(events, a.attacks, allowed):,.0f}")


if __name__ == "__main__":
    main()
