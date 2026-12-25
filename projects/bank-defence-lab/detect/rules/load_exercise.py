"""Loads the recording, the invented normal day and the diary into SQL Server (schema detect).

    py -X utf8 load_exercise.py                  the whole recording (run fetch.py first)
    py -X utf8 load_exercise.py --extract        only our small extract, no download needed
    py -X utf8 load_exercise.py --make-extract   writes extract.jsonl again from the whole recording
"""
import argparse
import csv
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from normal_day import failures                     # noqa: E402

FULL, EXTRACT = os.path.join(HERE, "data", "recording.json"), os.path.join(HERE, "extract.jsonl")
KEEP = {4624, 4625, 4688, 4769, 4776, 5140}         # the events in the extract
FIELDS = {"target_user": "TargetUserName", "subject_user": "SubjectUserName", "workstation": "WorkstationName", "ip": "IpAddress",
          "sub_status": "SubStatus", "service_name": "ServiceName", "encryption": "TicketEncryptionType", "process": "NewProcessName",
          "share_name": "ShareName"}
COLUMNS = ["line_no", "utc", "received_utc", "computer", "source", "event_id", *FIELDS]


def to_row(line_no, e):
    """EventTime is the local clock of the test network and doesn't say so. @timestamp is UTC, but it is the time of arrival.
    All 25,993 events differ by 4 hours plus some seconds of travel. So: the difference in whole hours is the time zone."""
    received = dt.datetime.fromisoformat(e["@timestamp"].rstrip("Z"))
    local = dt.datetime.fromisoformat(e["EventTime"])
    hours = int((received - local).total_seconds() // 3600)
    row = {"line_no": line_no, "utc": (local + dt.timedelta(hours=hours)).isoformat(), "received_utc": received.isoformat(timespec="milliseconds"),
           "computer": e["Hostname"].split(".")[0], "source": e.get("SourceName") or e.get("Channel"), "event_id": e["EventID"]}
    for ours, theirs in FIELDS.items():
        row[ours] = e.get(theirs)
    row["workstation"] = e.get("WorkstationName") or e.get("Workstation")
    row["process"] = e.get("NewProcessName") or (e.get("ProcessName") if e["EventID"] == 4625 else None)
    if row["target_user"]:
        row["target_user"] = row["target_user"].split("@")[0]
    return row


def recording(path=FULL):
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            yield to_row(n, json.loads(line))


def extract():
    with open(EXTRACT, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def normal(seed=14):
    return [{"line_no": n, "utc": t.isoformat(), "received_utc": None, "computer": c, "source": "Microsoft-Windows-Security-Auditing", "event_id": 4625,
             "target_user": u, "workstation": c, "ip": ip, "sub_status": "0xc000006a"} for n, (t, c, u, ip) in enumerate(failures(seed), 1)]


def diary():
    with open(os.path.join(HERE, "diary.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--extract", action="store_true")
    p.add_argument("--make-extract", action="store_true")
    a = p.parse_args()
    if not a.extract and not os.path.exists(FULL):
        sys.exit("No data/recording.json. Run fetch.py first, or use --extract.")
    rows = extract() if a.extract else list(recording())
    if a.make_extract:
        small = [{k: v for k, v in r.items() if v is not None} for r in rows if r["event_id"] in KEEP and "Auditing" in r["source"]]
        with open(EXTRACT, "w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(r) + "\n" for r in small)
        print(f"extract.jsonl: {len(small)} events")
        return
    from load import CONN, pyodbc, run_script
    with pyodbc.connect(CONN) as cn:
        cur = cn.cursor()
        run_script(cur, os.path.join(HERE, "schema.sql"))
        cur.fast_executemany = True
        for name, some in (("recording", rows), ("invented", normal())):
            cur.executemany(f"INSERT detect.exercise (data_set, {', '.join(COLUMNS)}) VALUES (?{', ?' * len(COLUMNS)})",
                            [[name] + [(str(r[c]).replace("T", " ") if c.endswith("utc") else r[c]) if r.get(c) is not None else None for c in COLUMNS] for r in some])
            print(f"{name:10} {len(some):>7,} events")
        cur.executemany("INSERT detect.diary VALUES (?, ?, ?, ?, ?)",
                        [[int(d["nr"]), d["utc"].rstrip("Z").replace("T", " "), d["technique"], d["target"], d["what"]] for d in diary()])
        print(f"{'diary':10} {len(diary()):>7,} steps of the attacker")


if __name__ == "__main__":
    main()
