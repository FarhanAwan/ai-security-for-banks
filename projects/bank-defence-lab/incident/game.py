"""One hour of a bad night at the invented Sitara Bank. Lines arrive, eight times you decide.

    py -X utf8 game.py --night 11            play. The same number is always the same night
    py -X utf8 game.py --night 11 --fast     no waiting between the lines, and the clock doesn't run while you think
    py -X utf8 game.py --night 11 --fast --answers "a watch; b too early"     answers from the command line, for repeating and for tests

You answer in one line: the letter, then your reason. For example:   b the calendar will tell me who owns it
Thinking costs time: every 18 seconds are one minute of the night. After five such minutes nobody has decided, and the night goes on.
The program writes nights/night-<number>.jsonl. report.py reads only that file.
"""
import argparse
import functools
import json
import os
import queue
import sys
import threading
import time
from datetime import datetime, timedelta, timezone

from stories import END, LIMIT, POINTS, YES_FAST, YES_SLOW, make

HERE = os.path.dirname(os.path.abspath(__file__))
START = datetime(2026, 12, 10, 21, 50, tzinfo=timezone.utc)        # in Karachi it is already Friday, 11 December, 02:50
KARACHI = timezone(timedelta(hours=5))
SECONDS_PER_LINE = 2.5
THINK_SECONDS = 18                  # real seconds of thinking that cost one minute of the night
FLAG = {("alarm", "watch"): "asked", ("money", "stop"): "stop", ("money", "hold"): "hold", ("netbank", "off"): "netbank_off"}


def flag_of(point, key):
    """The switch that a choice turns on."""
    return FLAG.get((point, key), f"{point}_{key}" if point in ("alarm", "place") else key)


class Night:
    """The simulation. It knows nothing about screens or clocks: you tell it how long somebody thought."""

    def __init__(self, seed, story=None):
        self.seed = seed
        self.events, self.info = make(seed, story)
        self.on = {}                # switch -> the minute from which it works
        self.log = []               # what was seen and decided, in order. The report is made from this alone
        self.harm = {}
        self.never = []             # lines that never came because of a decision
        self.i = self.line_no = self.point_no = 0

    def _active(self, flag, minute):
        return self.on.get(flag, 10 ** 6) <= minute

    def _add_harm(self, harm):
        for k, v in harm.items():
            self.harm[k] = self.harm.get(k, 0) + v

    def lines_before(self, minute):
        """Everything that arrives before this minute. Each line has its effect at once."""
        new = []
        while self.i < len(self.events) and self.events[self.i].minute < minute:
            e = self.events[self.i]
            self.i += 1
            if not all(self._active(f, e.minute) for f in e.needs):
                continue
            stopped = [f for f in e.stops if self._active(f, e.minute)]
            text, kind, harm = e.text, e.kind, e.harm
            if stopped:
                if e.harm or e.kind == "sign":
                    self.never.append({"minute": e.minute, "text": text, "harm": harm, "because": stopped[0]})
                if e.src != "score" or stopped[0] == "netbank_off":
                    continue                                 # it did not happen
                text, harm = text + ("  -> HELD" if stopped[0] != "stop" else "  -> REFUSED"), {}      # a payment that was tried and stopped is still a line
            self.line_no += 1
            row = {"type": "line", "n": self.line_no, "utc": self.stamp(e.minute, e.second), "src": e.src, "text": text, "kind": kind, "harm": harm}
            self._add_harm(harm)
            self.log.append(row)
            new.append(row)
        return new

    @staticmethod
    @functools.lru_cache(maxsize=None)
    def stamp(minute, second=0):
        return (START + timedelta(minutes=minute, seconds=second)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def options(self, point):
        return [(k, t.format(**self.info) if "{" in t else t) for k, t, _ in point["options"]]

    def decide(self, key, reason="", think=1, nobody=False):
        """The choice for the point whose turn it is. Returns the minute from which it works."""
        p = POINTS[self.point_no]
        text, yes = next((t, y) for k, t, y in p["options"] if k == key)
        text = p["idle_text"] if nobody else text
        yes = yes or (p["name"], key) in self.info.get("needs_yes", ())
        if not 0 <= think <= LIMIT:
            raise ValueError(f"thinking takes 0 to {LIMIT} minutes")
        wait = (YES_FAST if self._active("phone", p["minute"]) else YES_SLOW) if yes else 0
        works = p["minute"] + think + wait
        self.on[flag_of(p["name"], key)] = works
        harm = self.info["choice"].get((p["name"], key), {})
        lost = [what for what, by in self.info["evidence"].items() if flag_of(p["name"], key) in by]
        harm = dict(harm, **({"evidence": len(lost)} if lost else {}), **({"paid": 14000} if key == "pay" else {}))
        self._add_harm(harm)
        row = {"type": "decision", "point": p["name"], "q": p["q"].format(**self.info), "utc": self.stamp(p["minute"]), "knew_until_line": self.line_no,
               "choice": key, "text": text.format(**self.info), "reason": reason.strip(), "nobody_decided": nobody, "think": think,
               "works_from": self.stamp(works), "waited_for_a_yes": wait, "harm": harm, "evidence_lost": lost}
        self.log.append(row)
        self.point_no += 1
        return works

    def finish(self):
        self.lines_before(END + 1)
        self.log.append({"type": "end", "truth": self.info["truth"], "story": self.info["story"], "harm": self.harm, "never_came": self.never})
        return self.log


def play(seed, choices, story=None, think=1):
    """A whole night without a screen. choices: one key per point."""
    n = Night(seed, story)
    for p, key in zip(POINTS, choices, strict=True):
        n.lines_before(p["minute"])
        n.decide(key, "test", think)
    n.finish()
    return n


# ---------------------------------------------------------------- the screen

class Keyboard:
    """Reads lines in its own thread, so that the clock can run out while somebody is still typing."""

    def __init__(self, stream):
        self.q = queue.Queue()
        self.closed = False
        self.person = stream.isatty()       # a file or a pipe has all its answers at once: there they are not old, and nothing is thrown away
        self.stale = False                  # the time ran out and no Enter came: a half line may still stand on the screen
        threading.Thread(target=self._read, args=(stream,), daemon=True).start()

    def _read(self, stream):
        for line in stream:
            self.q.put(line)
        self.q.put(None)

    def ask(self, seconds):
        """The next line, or None when the time is over or the input has ended. seconds=None: wait as long as it takes."""
        end = None if seconds is None else time.monotonic() + seconds
        while not self.closed:
            try:
                line = self.q.get(timeout=None if end is None else max(0, end - time.monotonic()))
            except queue.Empty:
                return None
            if line is None:
                self.closed = True
            elif not self.stale:
                return line
            else:
                self.stale = False
                if line.strip():
                    print("   An old half line may stand in front of this answer. Please type it once more.\n  > ", end="", flush=True)
        return None

    def forget(self):
        """What was typed for the last question must not answer the next one."""
        while not self.q.empty():
            self.stale = False
            if self.q.get_nowait() is None:
                self.closed = True


def read_choice(p, ask, clock, fast):
    """Letter and reason. Returns key, reason, minutes of thinking, nobody_decided."""
    begin, limit = clock(), LIMIT * THINK_SECONDS
    letters = "abc"[:len(p["options"])]
    while True:
        left = None if fast else limit - (clock() - begin)
        line = ask(left) if fast or left > 0 else None
        if line is None:
            return p["idle"], "", LIMIT, True
        first, _, reason = line.strip().partition(" ")
        if first.lower().rstrip(").:") in tuple(letters) and first:
            think = 1 if fast else min(LIMIT, 1 + int((clock() - begin) // THINK_SECONDS))
            return p["options"][letters.index(first.lower()[0])][0], reason, think, False
        print(f"   Please begin with {', '.join(letters)}, then a space and your reason.")


def show(row):
    at = datetime.strptime(row["utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    print(f"{row['n']:>3} {at.astimezone(KARACHI):%H:%M:%S}  {row['src']:<8} {row['text']}", flush=True)


def run(seed, fast=False, answers=None, ask=None, clock=time.monotonic, sleep=time.sleep, folder=None, story=None):
    night = Night(seed, story)
    keys = None
    if ask is None:
        if answers is not None:
            given = iter(answers)
            ask = lambda seconds: next(given, None)                    # noqa: E731
        else:
            keys = Keyboard(sys.stdin)
            ask = keys.ask
    print(f"Sitara Bank, night number {seed}. Friday, 11 December 2026. Clock on the left: Karachi (+05:00).")
    print("You are on call. Asma sits at the screen and sends you what she sees. All lines are invented.")
    if not fast:
        print(f"One line per answer: letter, space, reason. You have {LIMIT * THINK_SECONDS} seconds each time, and every {THINK_SECONDS} seconds cost a minute of the night.")
    print()

    def lines(minute):
        for row in night.lines_before(minute):
            show(row)
            if not fast:
                sleep(SECONDS_PER_LINE)
    for nr, p in enumerate(POINTS, 1):
        lines(p["minute"])
        now = (START + timedelta(minutes=p["minute"])).astimezone(KARACHI)
        print(f"\n=== {now:%H:%M}  Decision {nr} of {len(POINTS)}: {p['q'].format(**night.info)}")
        for letter, (_, text) in zip("abc", night.options(p)):
            print(f"      {letter}) {text}")
        print("  > ", end="", flush=True)
        if keys and keys.person:
            keys.forget()
        key, reason, think, nobody = read_choice(p, ask, clock, fast)
        if nobody and keys and keys.person and not keys.closed:
            print("\n      Time is over. Press Enter once, so that your half line doesn't stick to the next answer.", flush=True)
            keys.stale = False
            half = keys.ask(10)
            keys.stale = half is None
        night.decide(key, reason, think, nobody)
        d = night.log[-1]
        works = datetime.strptime(d["works_from"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).astimezone(KARACHI)
        if answers is not None or nobody or not (keys and keys.person):
            print()                                                                          # nobody pressed Enter here
        print("      " + ("Nobody has decided. " if nobody else "") + d["text"] + ".")           # a wrong letter is seen at once
        print(f"      It works from {works:%H:%M}." + (f" {d['waited_for_a_yes']} minutes were lost waiting for a yes from the business." if d["waited_for_a_yes"] else "") + "\n")
    lines(END + 1)
    night.finish()
    folder = folder or os.path.join(HERE, "nights")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"night-{seed}.jsonl")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"type": "start", "night": seed, "fast": fast, "zone": "UTC in this file, Karachi is +05:00"}) + "\n")
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in night.log)
    print(f"\n{(START + timedelta(minutes=END)).astimezone(KARACHI):%H:%M}. The hour is over.\nwritten: {os.path.basename(folder)}/{os.path.basename(path)}\nNow:     py -X utf8 report.py {seed}")
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--night", type=int, required=True, help="any number. The same number is the same night")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--answers", help='eight answers, separated by ";"')
    a = ap.parse_args()
    if a.night < 0:
        ap.error("the number of a night is 0 or more")
    try:
        run(a.night, a.fast or a.answers is not None, a.answers.split(";") if a.answers is not None else None)
    except KeyboardInterrupt:
        raise SystemExit("\nStopped. This night was not written. An older log of the same night is still there, if you had one.") from None


if __name__ == "__main__":
    main()
