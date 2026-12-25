"""An INVENTED normal day at Sitara Bank: honest people who mistype their passwords. No attack in it.

It is only as good as our idea of a bank. A real client gives you a real quiet week for this.
The shape of a sign-in at the keyboard (address 127.0.0.1, own computer as workstation) follows Microsoft's page about event 4625.
"""
import datetime as dt
import random

DAY = dt.datetime(2027, 1, 11, 4, 0)            # a Monday, 09:00 in Karachi, as UTC


def failures(seed=14):
    """Yields (utc, workstation, user, address), in the order of time."""
    r, out = random.Random(seed), []

    def add(minute, computer, user, ip="127.0.0.1"):
        out.append((DAY + dt.timedelta(seconds=round(minute * 60)), computer, user, ip))

    # 3,000 people with their own computer. About 1 in 20 mistypes, most of them once, near the start of work.
    for n in range(3000):
        if r.random() < 0.05:
            start = max(-60, r.gauss(0, 25)) if r.random() < 0.7 else r.uniform(60, 480)
            for k in range(r.choice([1, 1, 1, 2, 3])):
                add(start + k * r.uniform(0.2, 0.6), f"PC-{n:04}", f"staff{n:04}")
    # Two training rooms with one shared computer: new people sign in one after the other, with a password from a sheet of paper.
    for room in (1, 2):
        minute = 60.0
        for n in range(9):
            minute += r.uniform(1.0, 2.0)
            if r.random() < 0.8:
                add(minute, f"TRAINING-{room}", f"new{room}{n:02}")
    # One server on which 400 people of the call centre work. All of them begin at the same time.
    for n in range(400):
        if r.random() < 0.10:
            add(r.gauss(0, 4), "CALLCENTRE-SRV", f"agent{n:03}", f"10.66.40.{n % 250 + 1}")
    return sorted(out)


if __name__ == "__main__":
    f = failures()
    print(f"{len(f)} failed sign-ins by {len({u for _, _, u, _ in f})} honest people on {len({c for _, c, _, _ in f})} computers. All invented.")
