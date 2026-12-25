"""The shapes that every part of Sentinel shares, with their checks, and the SQLite tables that hold them.

Rules (see INTERFACES.md):
- Every record and every row carries org_id: which bank it belongs to. It comes from the channel, never from the text of an alert.
- A record checks itself when it is made. A wrong one raises Bad, and nothing is stored.
- Text that came from outside lives only in Alert.untrusted. It is data. Nobody obeys it.
"""
import hashlib
import ipaddress
import json
import os
import re
import sqlite3
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB = os.path.join(HERE, "data", "sentinel.db")      # ignored by git

SEVERITIES = (1, 2, 3)                                      # 1 is the worst, as in Suricata
CASE_STATES = ("open", "waiting_for_person", "closed")
VERDICTS = ("attack", "harmless", "unsure")
ACTIONS = {"watch_address": "ip", "block_address": "ip", "isolate_machine": "ip"}     # everything Sentinel may ever propose, and the kind of target
MAX_TEXT = 500                                              # characters of one outside text that we keep


class Bad(ValueError):
    """This record breaks a rule. The message is a short reason in our own words; it never repeats outside text."""


# ------------------------------------------------------------------ small helpers
def canonical(value) -> str:
    """The same content always gives the same text: sorted keys, no spaces. Hashes and signatures need this."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def digest(value) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def now() -> str:
    return stamp(datetime.now(timezone.utc))


def stamp(t: datetime) -> str:
    """One way to write a time: UTC, microseconds, Z at the end. Such texts sort like times."""
    if t.tzinfo is None:
        raise Bad("time without a time zone")
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def parse(text: str) -> datetime:
    if not isinstance(text, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}Z", text, re.ASCII):
        raise Bad("time is not in our format")
    try:
        return datetime.strptime(text, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise Bad("time does not exist") from None


def _match(name, value, pattern):
    if not isinstance(value, str) or not re.fullmatch(pattern, value, re.ASCII):
        raise Bad(f"{name} has the wrong form")


def _org(value): _match("org_id", value, r"[a-z][a-z0-9-]{1,30}")
def _id(name, value): _match(name, value, r"[0-9a-f]{64}")
def _person(name, value): _match(name, value, r"[a-z][a-z0-9._-]{1,40}")


def _whole(name, value, low, high):
    if type(value) is not int or not low <= value <= high:          # type(), because True is an int for isinstance
        raise Bad(f"{name} is not a whole number from {low} to {high}")


def _ip(name, value):
    try:
        good = isinstance(value, str) and str(ipaddress.ip_address(value)) == value
    except ValueError:
        good = False
    if not good:
        raise Bad(f"{name} is not an address")


def _one_of(name, value, allowed):
    if type(value) not in (str, int) or value not in allowed:        # type(), because True == 1
        raise Bad(f"{name} is not on the list")


def _text(name, value, high=MAX_TEXT, low=1):
    if not isinstance(value, str) or not low <= len(value) <= high:
        raise Bad(f"{name} must be text of {low} to {high} characters")


class Record:
    def as_dict(self): return asdict(self)


# ------------------------------------------------------------------ the shapes
@dataclass(frozen=True)
class Alert(Record):
    """One alert that passed the door. Everything except `untrusted` is checked and safe to use in rules."""
    org_id: str
    sensor: str             # who sent it, from our own settings: "suricata-hq"
    time: str               # when it happened, UTC
    rule_id: int            # number of the rule that fired
    severity: int           # 1 worst .. 3
    proto: str              # TCP, UDP, ICMP
    src_ip: str
    dst_ip: str
    src_port: int = 0       # 0: this protocol has no ports
    dst_port: int = 0
    flow_id: int = 0
    untrusted: dict = field(default_factory=dict)      # outside text, by name: {"http_user_agent": "..."}. Data, never orders.

    def __post_init__(self):
        _org(self.org_id); _person("sensor", self.sensor); parse(self.time)
        _whole("rule_id", self.rule_id, 1, 2**32 - 1); _one_of("severity", self.severity, SEVERITIES)
        _one_of("proto", self.proto, ("TCP", "UDP", "ICMP"))
        _ip("src_ip", self.src_ip); _ip("dst_ip", self.dst_ip)
        _whole("src_port", self.src_port, 0, 65535); _whole("dst_port", self.dst_port, 0, 65535)
        _whole("flow_id", self.flow_id, 0, 2**63 - 1)
        if not isinstance(self.untrusted, dict) or len(self.untrusted) > 10:
            raise Bad("untrusted must be a small dictionary")
        for k, v in self.untrusted.items():
            _match("name of an outside text", k, r"[a-z][a-z0-9_]{0,40}"); _text("outside text", v, low=0)

    @property
    def alert_id(self) -> str:
        """Same alert sent twice: same id. So a repeated delivery is noticed."""
        return digest(self.as_dict())

    @property
    def case_key(self) -> str:
        """Same bank, rule, source, target and day: same event. Later alerts join the case instead of opening a new one."""
        return digest([self.org_id, self.rule_id, self.src_ip, self.dst_ip, self.time[:10]])


@dataclass(frozen=True)
class Case(Record):
    org_id: str
    case_id: str            # the case_key of its alerts, or a digest that a sweep made
    title: str              # our words, never outside text
    severity: int
    first_seen: str
    last_seen: str
    alerts: int = 1         # how many alerts belong to it
    state: str = "open"
    opened_by: str = "worker"       # or "sweep"

    def __post_init__(self):
        _org(self.org_id); _id("case_id", self.case_id); _text("title", self.title, 200)
        _one_of("severity", self.severity, SEVERITIES); _one_of("state", self.state, CASE_STATES)
        if parse(self.first_seen) > parse(self.last_seen): raise Bad("the case ends before it starts")
        _whole("alerts", self.alerts, 0, 10**9); _person("opened_by", self.opened_by)


@dataclass(frozen=True)
class Finding(Record):
    """What an analyst (rule, model or person) says about a case. `evidence` names the alerts that show it."""
    org_id: str
    case_id: str
    verdict: str
    claim: str
    evidence: tuple         # alert_ids of the same case. A verdict other than "unsure" needs at least one.
    made_by: str            # "rules", "fake-model", "claude-...", "asma"
    time: str

    def __post_init__(self):
        object.__setattr__(self, "evidence", tuple(self.evidence))
        _org(self.org_id); _id("case_id", self.case_id); _one_of("verdict", self.verdict, VERDICTS)
        _text("claim", self.claim); _person("made_by", self.made_by); parse(self.time)
        for e in self.evidence: _id("evidence", e)
        if self.verdict != "unsure" and not self.evidence: raise Bad("a verdict without evidence")

    @property
    def finding_id(self) -> str: return digest(self.as_dict())


@dataclass(frozen=True)
class Proposal(Record):
    """One action on one target. It changes nothing by itself. Another action, target or end time is another proposal."""
    org_id: str
    case_id: str
    action: str
    target: str
    reason: str
    made_by: str
    created: str
    expires: str

    def __post_init__(self):
        _org(self.org_id); _id("case_id", self.case_id); _one_of("action", self.action, ACTIONS)
        _ip("target", self.target); _text("reason", self.reason); _person("made_by", self.made_by)
        if parse(self.expires) <= parse(self.created): raise Bad("the proposal ends before it starts")

    @property
    def proposal_id(self) -> str:
        """The fingerprint of the whole content. Whoever approves this id approves exactly this content."""
        return digest(self.as_dict())


@dataclass(frozen=True)
class Approval(Record):
    """What a signed-in person decided about exactly one proposal."""
    org_id: str
    proposal_id: str
    approver: str
    decision: str           # "yes" or "no"
    time: str

    def __post_init__(self):
        _org(self.org_id); _id("proposal_id", self.proposal_id); _person("approver", self.approver)
        _one_of("decision", self.decision, ("yes", "no")); parse(self.time)


@dataclass(frozen=True)
class Order(Record):
    """What the bridge gets. It trusts the signature over body(), and nothing else."""
    org_id: str
    proposal_id: str
    action: str
    target: str
    approver: str
    issued: str
    expires: str
    nonce: str              # works once: 32 hex characters
    signature: str = ""     # made and checked in approval/ and bridge/

    def __post_init__(self):
        _org(self.org_id); _id("proposal_id", self.proposal_id); _one_of("action", self.action, ACTIONS)
        _ip("target", self.target); _person("approver", self.approver); _match("nonce", self.nonce, r"[0-9a-f]{32}")
        if parse(self.expires) <= parse(self.issued): raise Bad("the order ends before it starts")
        _match("signature", self.signature, r"[A-Za-z0-9+/=_-]{0,200}")

    def body(self) -> bytes:
        """The bytes that are signed: everything except the signature."""
        d = self.as_dict(); d.pop("signature")
        return canonical(d).encode()


# ------------------------------------------------------------------ the tables
# Keys start with org_id, and links between tables carry it too: a finding of bank A can't point at a case of bank B.
SCHEMA = """
CREATE TABLE IF NOT EXISTS alerts (
  org_id TEXT NOT NULL, alert_id TEXT NOT NULL, case_key TEXT NOT NULL, time TEXT NOT NULL, received TEXT NOT NULL,
  rule_id INTEGER NOT NULL, severity INTEGER NOT NULL, src_ip TEXT NOT NULL, dst_ip TEXT NOT NULL, dst_port INTEGER NOT NULL,
  body TEXT NOT NULL,                          -- the whole Alert as JSON
  PRIMARY KEY (org_id, alert_id));
CREATE TABLE IF NOT EXISTS refusals (          -- what the door turned away. No outside text here, only its fingerprint.
  id INTEGER PRIMARY KEY, org_id TEXT NOT NULL, sensor TEXT NOT NULL, received TEXT NOT NULL,
  reason TEXT NOT NULL, bytes INTEGER NOT NULL, line_sha256 TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS queue (             -- one job per stored alert
  org_id TEXT NOT NULL, alert_id TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'new' CHECK (state IN ('new','taken','done','failed')),
  tries INTEGER NOT NULL DEFAULT 0, taken_until TEXT, note TEXT,
  PRIMARY KEY (org_id, alert_id), FOREIGN KEY (org_id, alert_id) REFERENCES alerts (org_id, alert_id));
CREATE TABLE IF NOT EXISTS cases (
  org_id TEXT NOT NULL, case_id TEXT NOT NULL, title TEXT NOT NULL, severity INTEGER NOT NULL, first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  alerts INTEGER NOT NULL, state TEXT NOT NULL, opened_by TEXT NOT NULL,
  PRIMARY KEY (org_id, case_id));              -- this key makes "one case per event" true, not the code
CREATE TABLE IF NOT EXISTS case_alerts (
  org_id TEXT NOT NULL, case_id TEXT NOT NULL, alert_id TEXT NOT NULL,
  PRIMARY KEY (org_id, case_id, alert_id),
  FOREIGN KEY (org_id, case_id) REFERENCES cases (org_id, case_id), FOREIGN KEY (org_id, alert_id) REFERENCES alerts (org_id, alert_id));
CREATE TABLE IF NOT EXISTS budget (            -- model calls per bank and day
  org_id TEXT NOT NULL, day TEXT NOT NULL, used INTEGER NOT NULL, PRIMARY KEY (org_id, day));
CREATE TABLE IF NOT EXISTS notices (           -- a person must be told. One notice per reason and case.
  org_id TEXT NOT NULL, about TEXT NOT NULL, reason TEXT NOT NULL, time TEXT NOT NULL, seen_by TEXT, PRIMARY KEY (org_id, about, reason));
CREATE TABLE IF NOT EXISTS findings (
  org_id TEXT NOT NULL, finding_id TEXT NOT NULL, case_id TEXT NOT NULL, verdict TEXT NOT NULL, made_by TEXT NOT NULL, time TEXT NOT NULL, body TEXT NOT NULL,
  PRIMARY KEY (org_id, finding_id), FOREIGN KEY (org_id, case_id) REFERENCES cases (org_id, case_id));
CREATE TABLE IF NOT EXISTS proposals (
  org_id TEXT NOT NULL, proposal_id TEXT NOT NULL, case_id TEXT NOT NULL, made_by TEXT NOT NULL, created TEXT NOT NULL, expires TEXT NOT NULL, body TEXT NOT NULL,
  PRIMARY KEY (org_id, proposal_id), FOREIGN KEY (org_id, case_id) REFERENCES cases (org_id, case_id));
CREATE TABLE IF NOT EXISTS approvals (         -- one decision per proposal
  org_id TEXT NOT NULL, proposal_id TEXT NOT NULL, approver TEXT NOT NULL, decision TEXT NOT NULL, time TEXT NOT NULL,
  PRIMARY KEY (org_id, proposal_id), FOREIGN KEY (org_id, proposal_id) REFERENCES proposals (org_id, proposal_id));
CREATE TABLE IF NOT EXISTS orders (            -- at most one order per proposal
  org_id TEXT NOT NULL, proposal_id TEXT NOT NULL, nonce TEXT NOT NULL UNIQUE, issued TEXT NOT NULL, body TEXT NOT NULL,
  PRIMARY KEY (org_id, proposal_id), FOREIGN KEY (org_id, proposal_id) REFERENCES approvals (org_id, proposal_id));
"""


def open_db(path=DEFAULT_DB) -> sqlite3.Connection:
    """Open (and prepare) the database. ":memory:" for tests. Transactions are explicit: use `with transaction(db):`."""
    if path != ":memory:":
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    db = sqlite3.connect(path, timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA journal_mode = WAL")
    db.executescript(SCHEMA)
    return db


class transaction:
    """All or nothing. BEGIN IMMEDIATE takes the write lock at once, so two workers can't both read first and write later."""
    def __init__(self, db): self.db = db

    def __enter__(self):
        self.db.execute("BEGIN IMMEDIATE")
        return self.db

    def __exit__(self, kind, *_):
        self.db.execute("ROLLBACK" if kind else "COMMIT")
        return False
