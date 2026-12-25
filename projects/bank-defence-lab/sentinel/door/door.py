"""The front door: every line from a sensor is checked here, before any rule, person or model may read it.

    py -X utf8 -m sentinel.door.door sentinel/data/eve.json
    py -X utf8 -m sentinel.door.door sentinel/door/samples/alerts.jsonl --now 2026-12-25T06:30:00.000000Z

One line in, one of four answers out: stored, seen before, refused (with a reason), or not an alert.
"""
import argparse
import hashlib
import ipaddress
import json
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime, timedelta

from sentinel.model import DEFAULT_DB, Alert, Bad, canonical, now, open_db, parse, stamp, transaction

SENSORS = {"suricata-hq": "sitara", "suricata-noor": "noor"}    # which bank a sensor belongs to: our settings, never the line
MAX_LINE = 64 * 1024                                            # bytes
CUT = 480                                                       # characters that we keep of one outside text
FUTURE, PAST = timedelta(minutes=5), timedelta(days=1)          # a clock may be a little wrong, an alert may be a day late
RING_AT = 5                                                     # this many refused lines in one run: tell a person
ONLY_OURS = {"org_id", "sensor", "alert_id", "case_key", "untrusted"}       # fields that only the door may set
EXPECTED = {"timestamp", "event_type", "src_ip", "src_port", "dest_ip", "dest_port", "proto", "flow_id", "alert", "http",       # we use these
            "pcap_cnt", "pkt_src", "tx_id", "app_proto", "direction", "flow", "metadata", "in_iface", "vlan"}                   # normal, not needed
INSIDE = {"alert": {"action", "gid", "signature_id", "rev", "signature", "category", "severity"},                               # the same for the two inner parts
          "http": {"hostname", "url", "http_user_agent", "http_content_type", "http_method", "protocol", "status", "length"}}
PROTO = {"IPv6-ICMP": "ICMP"}                                   # Suricata's other name for the same thing


# ------------------------------------------------------------------ small checks. Each one returns a clean value or raises Bad.
def no_twins(pairs):
    """JSON allows the same field twice, and each reader picks another one. We don't guess."""
    d = dict(pairs)
    if len(d) != len(pairs): raise Bad("the same field twice")
    return d


def no_strange_number(_):
    raise Bad("a number that is not a number")


def check_time(text, clock):
    """Suricata writes 2026-12-25T11:28:21.348926+0500. We keep UTC."""
    if not isinstance(text, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}[+-]\d{4}", text, re.ASCII):
        raise Bad("time has the wrong form")
    try:
        t = datetime.strptime(text, "%Y-%m-%dT%H:%M:%S.%f%z")
        if t > clock + FUTURE: raise Bad("time is in the future")
        if t < clock - PAST: raise Bad("time is too old")
        return stamp(t)
    except (ValueError, OverflowError) as e:
        raise e if isinstance(e, Bad) else Bad("time does not exist") from None


def address(value):
    """Suricata writes IPv6 in full: 2001:0db8:0000:...:0021. We keep one short form. The Alert itself refuses what is no address."""
    try: return str(ipaddress.ip_address(value)) if isinstance(value, str) else value
    except ValueError: return value


def outside_text(value):
    """Free text that a stranger may have written. Keep it, short. Never refuse the alert because of it."""
    if not isinstance(value, str): raise Bad("an outside text is not text")
    return value if len(value) <= CUT else value[:CUT] + " [cut]"


def check(line: bytes, org: str, sensor: str, clock: datetime, strange=None):
    """One line of eve.json -> Alert, or None for other events. A bad line raises Bad."""
    if len(line) > MAX_LINE: raise Bad("line is too long")
    try:
        d = json.loads(line.decode("utf-8"), object_pairs_hook=no_twins, parse_constant=no_strange_number)
    except Bad: raise
    except UnicodeDecodeError: raise Bad("not UTF-8 text") from None
    except RecursionError: raise Bad("nested too deep") from None
    except ValueError: raise Bad("not JSON") from None
    if not isinstance(d, dict): raise Bad("not a JSON object")
    if ONLY_OURS & set(d): raise Bad("a field that only the door may set")
    if d.get("event_type") != "alert":
        if not isinstance(d.get("event_type"), str): raise Bad("event_type is missing")
        return None
    a, http, proto = d.get("alert"), d.get("http", {}), d.get("proto")
    if not isinstance(a, dict) or not isinstance(http, dict): raise Bad("a part has the wrong form")
    if strange is not None: strange["fields left out"] += len(set(d) - EXPECTED) + len(set(a) - INSIDE["alert"]) + len(set(http) - INSIDE["http"])
    for name, value in (("signature_id", a.get("signature_id")), ("severity", a.get("severity"))):
        if type(value) is not int or value < 1: raise Bad(f"{name} is not a whole number from 1")
    texts = {"signature": a.get("signature"), "http_host": http.get("hostname"), "http_url": http.get("url"), "http_user_agent": http.get("http_user_agent")}
    return Alert(
        org_id=org, sensor=sensor, time=check_time(d.get("timestamp"), clock),
        rule_id=a["signature_id"], severity=min(a["severity"], 3),              # Suricata allows up to 255. Everything above 3 is our 3.
        proto=PROTO.get(proto, proto) if isinstance(proto, str) else proto, src_ip=address(d.get("src_ip")), dst_ip=address(d.get("dest_ip")),
        src_port=d.get("src_port", 0), dst_port=d.get("dest_port", 0), flow_id=d.get("flow_id", 0),
        untrusted={k: outside_text(v) for k, v in texts.items() if v is not None})


# ------------------------------------------------------------------ the door itself
def lines(f):
    """Read line by line, but never more than MAX_LINE + 1 bytes of one line into memory. Gives (line, real size, fingerprint)."""
    while True:
        line = f.readline(MAX_LINE + 1)
        if not line: return
        size, sha, last = len(line), hashlib.sha256(line), line
        while len(line) > MAX_LINE and not last.endswith(b"\n"):            # too long: read the rest away, keep only its size
            last = f.readline(MAX_LINE)
            if not last: break
            size += len(last); sha.update(last)
        if line.strip(): yield line, size, sha.hexdigest()


def refuse(db, org, sensor, reason, size, sha):
    """Write down that we refused, when and why. Never the text itself: our own log must not carry it further."""
    db.execute("INSERT INTO refusals (org_id, sensor, received, reason, bytes, line_sha256) VALUES (?,?,?,?,?,?)", (org, sensor, now(), reason, size, sha))


def admit(db, line, size, sha, sensor, clock, strange, checker=check):
    """Exactly one answer for each line: 'stored', 'seen before', 'not an alert' or 'refused: ...'."""
    org = SENSORS[sensor]
    try:
        alert = checker(line, org, sensor, clock, strange)
    except Bad as e:
        reason = str(e)
    except Exception as e:                                  # our own check is broken. We can't say "good", so the answer is no.
        reason = f"the check itself broke ({type(e).__name__})"
    else:
        if alert is None: return "not an alert"
        with transaction(db):                               # the alert and its job: both or none
            new = db.execute("INSERT INTO alerts VALUES (?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT (org_id, alert_id) DO NOTHING",
                             (alert.org_id, alert.alert_id, alert.case_key, alert.time, now(), alert.rule_id, alert.severity,
                              alert.src_ip, alert.dst_ip, alert.dst_port, canonical(alert.as_dict()))).rowcount
            if new: db.execute("INSERT INTO queue (org_id, alert_id) VALUES (?,?)", (alert.org_id, alert.alert_id))
        return "stored" if new else "seen before"
    refuse(db, org, sensor, reason, size, sha)
    return "refused: " + reason


def run(db, f, sensor, clock, checker=check):
    """All lines of one file. Returns the count of each answer. Many refusals ring the bell."""
    answers, strange = Counter(), Counter()
    for line, size, sha in lines(f):
        answers[admit(db, line, size, sha, sensor, clock, strange, checker)] += 1
    refused = sum(n for a, n in answers.items() if a.startswith("refused"))
    if refused >= RING_AT:
        db.execute("INSERT INTO notices (org_id, about, reason, time) VALUES (?,?,?,?) ON CONFLICT DO NOTHING",
                   (SENSORS[sensor], f"door {sensor} {now()[:13]}", "many refused lines", now()))       # at most one per hour
    return answers, strange, refused


def show(text):
    """Outside text for a screen: signs that move the cursor, start a line or turn the reading direction become readable codes."""
    return "".join(f"\\u{ord(c):04x}" if unicodedata.category(c)[0] == "C" or c in "\u2028\u2029" else c for c in text)


def main():
    p = argparse.ArgumentParser(description="The front door for alerts")
    p.add_argument("file"); p.add_argument("--sensor", default="suricata-hq", choices=SENSORS); p.add_argument("--db", default=DEFAULT_DB)
    p.add_argument("--now", help="pretend that it is this time (for old recordings), like 2026-12-25T06:30:00.000000Z")
    a = p.parse_args()
    clock = parse(a.now or now())
    db = open_db(a.db)
    with open(a.file, "rb") as f:
        answers, strange, refused = run(db, f, a.sensor, clock)
    print(f"bank: {SENSORS[a.sensor]}   sensor: {a.sensor}   lines: {sum(answers.values())}")
    for answer, n in sorted(answers.items(), key=lambda x: (-x[1], x[0])): print(f"{n:6}  {answer}")
    if strange["fields left out"]: print(f"note: {strange['fields left out']} unknown fields left out")
    if refused >= RING_AT: print(f"BELL: {refused} lines refused. A person must look at this sensor.")
    for name in ("alerts", "queue", "refusals"):
        print(f"  {name:<9} {db.execute(f'SELECT count(*) FROM {name} WHERE org_id = ?', (SENSORS[a.sensor],)).fetchone()[0]:6} rows")


if __name__ == "__main__":
    sys.exit(main())
