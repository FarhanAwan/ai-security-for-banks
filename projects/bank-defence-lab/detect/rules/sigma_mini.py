"""A tiny reader for a small part of Sigma, enough for our rules. What it doesn't know is an error, never "no alert".

Known: fields with equal, contains, startswith, endswith; the wildcards * (any text) and ? (one character), \\* for a real star;
null (the field is missing); lists (one of them must fit); conditions with and, or, not, ( );
correlations of the types value_count and event_count with gte. For real work use the official converters of the Sigma project.
"""
import datetime as dt
import re

import yaml

# Sigma uses the names of the log. Our table has its own. This list is the bridge between them.
COLUMN = {"EventID": "event_id", "TargetUserName": "target_user", "SubjectUserName": "subject_user", "WorkstationName": "workstation",
          "IpAddress": "ip", "SubStatus": "sub_status", "ServiceName": "service_name", "TicketEncryptionType": "encryption",
          "NewProcessName": "process", "ShareName": "share_name", "Computer": "computer"}
SOURCE = {("windows", "security"): "Microsoft-Windows-Security-Auditing"}
FRAME = {"": "{}", "contains": ".*{}.*", "startswith": "{}.*", "endswith": ".*{}"}      # what may stand around the value
SECONDS = {"s": 1, "m": 60, "h": 3600, "d": 86400}


class SigmaError(ValueError):
    pass


def column(name):
    if name not in COLUMN:
        raise SigmaError(f"unknown field {name!r}")
    return COLUMN[name]


def same(have, wanted, how):
    """Compares one value as Sigma does: capital letters make no difference, * is any text, ? is one character, a backslash protects them."""
    if wanted is None:
        return have is None
    if have is None:
        return False
    parts = re.findall(r"\\[*?\\]|.", str(wanted), re.S)
    text = "".join({"*": ".*", "?": "."}.get(p) or re.escape(p[-1]) for p in parts)
    return re.fullmatch(FRAME[how].replace("{}", text), str(have), re.I | re.S) is not None


def fits(row, selection):
    """All lines of a selection must fit (and). In a list, one value is enough (or). Capital letters make no difference."""
    if not isinstance(selection, dict) or not selection:
        raise SigmaError("a selection must be a list of field: value")
    ok = True
    for key, wanted in selection.items():
        name, _, how = key.partition("|")
        if how not in FRAME:
            raise SigmaError(f"unknown modifier {how!r}")
        have = row.get(column(name))
        values = wanted if isinstance(wanted, list) else [wanted]
        if isinstance(wanted, list) and None in wanted:
            raise SigmaError("null must not stand in a list")
        ok &= any(same(have, v, how) for v in values)
    return ok


def condition(text, names):
    """Turns "selection and not filter" into a function. Reads word by word; there is no eval() here."""
    words, pos = re.findall(r"[()]|[^\s()]+", text), 0

    def peek():
        return words[pos] if pos < len(words) else None

    def take():
        nonlocal pos
        pos += 1
        return words[pos - 1] if pos <= len(words) else None

    def one():
        w = take()
        if w == "not":
            inner = one()
            return lambda r: not inner(r)
        if w == "(":
            inner = either()
            if take() != ")":
                raise SigmaError(f"a bracket is not closed: {text!r}")
            return inner
        if w not in names:
            raise SigmaError(f"unknown word in the condition: {w!r}")
        return lambda r: fits(r, names[w])

    def both():
        parts = [one()]
        while peek() == "and":
            take()
            parts.append(one())
        return lambda r: all([p(r) for p in parts])

    def either():
        parts = [both()]
        while peek() == "or":
            take()
            parts.append(both())
        return lambda r: any([p(r) for p in parts])

    result = either()
    if peek() is not None:
        raise SigmaError(f"I don't understand {peek()!r} in {text!r}")
    return result


def matches(rule, rows):
    log = (rule["logsource"].get("product"), rule["logsource"].get("service"))
    if log not in SOURCE:
        raise SigmaError(f"unknown logsource {log}")
    detection = dict(rule["detection"])
    test = condition(detection.pop("condition"), detection)
    return [r for r in rows if r["source"] == SOURCE[log] and test(r)]


def when(row):
    return dt.datetime.fromisoformat(row["utc"])


def correlate(c, rows):
    """A window that moves with the events. One alert each time the count climbs to the limit."""
    if c["type"] not in ("value_count", "event_count"):
        raise SigmaError(f"unknown correlation type {c['type']!r}")
    if not re.fullmatch(r"\d+[smhd]", str(c["timespan"])):
        raise SigmaError(f"unknown timespan {c['timespan']!r}")
    span = dt.timedelta(seconds=int(c["timespan"][:-1]) * SECONDS[c["timespan"][-1]])
    known = {"gte", "field"} if c["type"] == "value_count" else {"gte"}
    if set(c["condition"]) != known:
        raise SigmaError(f"{c['type']} needs exactly: {', '.join(sorted(known))}")
    groups, alerts = {}, []
    for r in sorted(rows, key=lambda r: (r["utc"], r["line_no"])):
        key = tuple(r.get(column(g)) for g in c["group-by"])
        if None not in key:                 # an event without the field belongs to no group
            groups.setdefault(tuple(str(k).lower() for k in key), []).append(r)
    for some in groups.values():
        before = 0
        for i, r in enumerate(some):
            window = [x for x in some[:i + 1] if when(x) > when(r) - span]
            n = len({str(x[column(c["condition"]["field"])]).lower() for x in window}) if c["type"] == "value_count" else len(window)
            if n >= c["condition"]["gte"] > before:
                alerts.append({"place": "/".join(str(r[column(g)]) for g in c["group-by"]), "utc": r["utc"], "count": n})
            before = n
    return alerts


def run(path, rows):
    """Returns the alerts of a rule file. With a correlation inside, only the correlations raise alerts."""
    with open(path, encoding="utf-8") as f:
        docs = [d for d in yaml.safe_load_all(f) if d]
    rows = list(rows)
    base = {d["name"]: d for d in docs if "detection" in d and "name" in d}
    joined = [d for d in docs if "correlation" in d]
    if not joined:
        return [{"place": r["service_name"] or r["computer"], "utc": r["utc"], "line_no": r["line_no"]} for d in docs for r in matches(d, rows)]
    alerts = []
    for d in joined:
        wanted = d["correlation"]["rules"]
        if any(n not in base for n in wanted):
            raise SigmaError(f"the correlation names a rule that isn't in the file: {wanted}")
        found = {r["line_no"]: r for n in wanted for r in matches(base[n], rows)}
        alerts += correlate(d["correlation"], found.values())
    return alerts
