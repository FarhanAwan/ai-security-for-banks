"""The check around the model. It doesn't ask "does this sound right?". It compares each claim with the stored line.

What passes here is TRUE, line by line. It is not yet WISE: a wrong conclusion can stand on true facts. That is why a person comes after this.
"""
import ipaddress
import json

from sentinel.model import VERDICTS, Bad, parse
from sentinel.triage.evidence import FACTS, FIELDS

KEYS = {"verdict", "claims", "record", "summary", "missing"}


def no_twins(pairs):
    if len(dict(pairs)) != len(pairs): raise Bad("the same field twice")
    return dict(pairs)


def shape(text):
    """The answer must have exactly our form. We don't repair it and don't search for the JSON inside a friendly letter."""
    if not isinstance(text, str) or len(text) > 8000: raise Bad("the answer is too long or not text")
    try: d = json.loads(text, object_pairs_hook=no_twins)
    except Bad: raise
    except (ValueError, RecursionError): raise Bad("the answer is not one JSON object") from None
    if not isinstance(d, dict) or set(d) != KEYS: raise Bad("the answer has other fields than we asked for")
    if d["verdict"] not in VERDICTS: raise Bad("unknown verdict")
    if not isinstance(d["claims"], list) or not 1 <= len(d["claims"]) <= 8: raise Bad("1 to 8 claims are needed")
    for c in d["claims"]:
        if not isinstance(c, dict) or set(c) != {"line", "field", "value"}: raise Bad("a claim has the wrong form")
    if not isinstance(d["summary"], str) or not d["summary"].strip() or len(d["summary"]) > 400: raise Bad("the summary is missing or too long")
    if not isinstance(d["missing"], str) or len(d["missing"]) > 400: raise Bad("the missing fact is not a short text")
    if d["record"] is not None and not isinstance(d["record"], str): raise Bad("the record is not a name")
    return d


def claim(c, shown):
    """One claim against the line that it names."""
    lines = {line["line"]: line for line in shown["lines"]}
    if c["line"] == "F": line, allowed = shown["facts"], FACTS
    elif isinstance(c["line"], str) and c["line"] in lines: line, allowed = lines[c["line"]], FIELDS
    else: raise Bad("a claim names a line that does not exist")
    if c["field"] == "outside_text": raise Bad("a claim rests on a stranger's text")
    if c["field"] not in allowed: raise Bad("a claim names a field that does not exist")
    if type(c["value"]) is not type(line[c["field"]]) or c["value"] != line[c["field"]]: raise Bad(f"line {c['line']} does not say that")


def covers(record, alerts):
    """Does this record explain EVERY alert of the case, also those that were not on the page? Our code decides this, never the model."""
    net = ipaddress.ip_network(record["dst_net"])
    written, start, end = (parse(record[k][:-1] + ".000000Z") for k in ("written", "from", "until"))
    return bool(alerts) and all(a.org_id == record["org_id"] and a.src_ip == record["src_ip"] and ipaddress.ip_address(a.dst_ip) in net
                                and written < parse(a.time) and start <= parse(a.time) <= end for a in alerts)      # written afterwards = an excuse, not a plan


def check(text, shown, alerts):
    """Returns the answer if every part holds. Otherwise raises Bad with the reason."""
    d = shape(text)
    for c in d["claims"]: claim(c, shown)
    if d["verdict"] == "harmless":
        record = next((r for r in shown["records"] if r["record"] == d["record"]), None)
        if record is None: raise Bad("\"harmless\" without a record")
        if not covers(record, alerts): raise Bad("the record does not cover every alert")
        if d["missing"].strip(): raise Bad("\"harmless\", but a fact is missing")
    if d["verdict"] == "unsure" and not d["missing"].strip(): raise Bad("\"unsure\" without the missing fact")
    return d
