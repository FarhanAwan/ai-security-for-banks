"""Reads the Windows event log of this computer into data/events.jsonl. No admin rights needed.

    py -X utf8 collect.py                        System and Application, everything that is still there
    py -X utf8 collect.py --hours 1              only the last hour (seconds instead of a minute)
    py -X utf8 collect.py --logs Security        shows what happens without the right to read

It keeps six things: log, record number, UTC time, source, event number, level.
Everything else (texts, names, paths, addresses) is thrown away before anything is written. Our questions don't need it.
The source still names your software, so the file stays out of git. A log is read into memory as a whole: for one of several GB use --hours.
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "events.jsonl")

# One event of wevtutil begins like this. Text inside an event is escaped (&lt;), so nobody can write a false beginning into it.
HEAD = re.compile(r"<Event xmlns='[^']*'><System>(.*?)</System>", re.S)
PARTS = {
    "source": re.compile(r"<Provider Name='([^']*)'"),
    "event": re.compile(r"<EventID(?: [^>]*)?>(\d+)</EventID>"),
    "level": re.compile(r"<Level>(\d+)</Level>"),
    "utc": re.compile(r"<TimeCreated SystemTime='([^']*)'"),
    "record": re.compile(r"<EventRecordID>(\d+)</EventRecordID>"),
}


def parse(xml, log):
    """Yields one small dict per event. An event that we can't read is an error, never silently skipped."""
    for m in HEAD.finditer(xml):
        found = {k: p.search(m.group(1)) for k, p in PARTS.items()}
        bad = [k for k, v in found.items() if v is None]
        if bad:
            raise ValueError(f"{log}: an event without {', '.join(bad)}")
        yield {"log": log, "record": int(found["record"][1]), "utc": found["utc"][1][:23] + "Z",
               "source": found["source"][1], "event": int(found["event"][1]), "level": int(found["level"][1])}


def read_log(log, hours=None):
    """Asks the Windows program wevtutil. Returns (text, None) or (None, the reason)."""
    cmd = ["wevtutil", "qe", log, "/f:xml"]
    if hours:
        cmd.append(f"/q:*[System[TimeCreated[timediff(@SystemTime) <= {int(hours * 3_600_000)}]]]")
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode:
        return None, " ".join(r.stderr.decode("oem", "replace").split())
    return r.stdout.decode("oem", "replace"), None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--logs", nargs="+", default=["System", "Application"])
    p.add_argument("--hours", type=float)
    p.add_argument("--out", default=OUT)
    a = p.parse_args()
    rows, refused = [], 0
    for log in a.logs:
        xml, why = read_log(log, a.hours)
        if xml is None:                 # a log that we can't read must not look like an empty log
            print(f"{log:12} NOT READ: {why}")
            refused += 1
            continue
        got = list(parse(xml, log))
        starts = xml.count("<Event xmlns=")
        if starts != len(got):
            sys.exit(f"{log}: {starts} events came, but I understood only {len(got)}. Nothing written.")
        rows += got
        print(f"{log:12} {len(got):>7,} events, {min(r['utc'] for r in got)[:10]} to {max(r['utc'] for r in got)[:10]}" if got else f"{log:12} is empty")
    if rows:
        os.makedirs(os.path.dirname(a.out), exist_ok=True)
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        print(f"written: {os.path.relpath(a.out, HERE)}")
    else:
        print("nothing written. A file from an earlier run stays as it is.")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
