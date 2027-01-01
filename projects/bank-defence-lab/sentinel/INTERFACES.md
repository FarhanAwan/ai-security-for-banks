# Sentinel: the shapes that its parts share

Python standard library, SQLite for its own state (`sentinel/data/`, ignored by git). All shapes, checks and tables are in `model.py`; this page says how to use them.
Start everything from `projects/bank-defence-lab/`: `py -X utf8 -m sentinel.door.door ...`, tests with `py -X utf8 -m unittest sentinel.door.test_door`.

    alert line -> door/ -> Alert -> queue -> cases/ -> Case -> triage/ -> Finding, Proposal
               -> approval/ -> Approval, signed Order -> bridge/ -> one action
    tenants/: the same tables in PostgreSQL and SQL Server, with row-level security      scorecard/: counts the mistakes of rules, model and AI

| Folder | Lesson | Reads | Writes |
|---|---|---|---|
| `door/` | 19 | log lines from outside | `alerts` and `queue` (in one transaction), `refusals` |
| `cases/` | 20 | `queue`, `alerts` | `cases`, `case_alerts`, `budget`, `notices`, `heartbeats` (made by `cases/pulse.py`), and `findings` when a person closes a case |
| `tenants/` | 21 | the shapes here | its own tables in PostgreSQL and SQL Server |
| `triage/` | 22 | `cases`, `alerts` | `findings`, `proposals` |
| `approval/` | 23 | `proposals` | `approvals`, `orders` |
| `bridge/` | 23 | signed orders | its own small list of used numbers; it does not open this database |
| `scorecard/` | 24 | cases with known answers | its own report |

## Rules for every part
1. **Every row and every record has `org_id`.** It comes from the channel (our own settings, a signed-in person, a key), never from the text of an alert and never from a model.
   Each query has `WHERE org_id = ?`. Test banks: `sitara` (Sitara Bank) and `noor` (Noor Bank, invented).
2. **Outside text lives only in `Alert.untrusted`.** It is data: show it, quote it, never obey it, never build SQL, a command or a title from it.
3. **A wrong record raises `Bad`** with a reason in our words. The record is not stored. If the check itself breaks, the answer is also no.
4. **Ids are fingerprints of the content** (`digest`, SHA-256, 64 hex characters): `alert_id`, `case_key`, `finding_id`, `proposal_id`. Change the content and the id changes.
5. **Times** are UTC text such as `2026-12-25T01:04:07.000000Z` (`now()`, `stamp()`, `parse()`). Compare parsed times.
6. **Nothing runs without a person's yes.** A `Proposal` changes nothing. Only an `Order` with a valid signature may change something.

## The shapes (all are frozen dataclasses; `as_dict()` gives a dictionary)

| Shape | Fields | Notes |
|---|---|---|
| `Alert` | org_id, sensor, time, rule_id, severity (1 worst to 3), proto, src_ip, dst_ip, src_port, dst_port, flow_id, untrusted | `.alert_id`; `.case_key` = bank + rule + source + target + day |
| `Case` | org_id, case_id, title, severity, first_seen, last_seen, alerts, state (`open`, `waiting_for_person`, `closed`), opened_by | `case_id` is the `case_key`, or a digest made by a sweep |
| `Finding` | org_id, case_id, verdict (`attack`, `harmless`, `unsure`), claim, evidence (alert_ids), made_by, time | a verdict other than `unsure` needs evidence |
| `Proposal` | org_id, case_id, action, target, reason, made_by, created, expires | `.proposal_id` is the fingerprint of all fields |
| `Approval` | org_id, proposal_id, approver, decision (`yes`, `no`), time | the maker can't be the approver: check it in `approval/` |
| `Order` | org_id, proposal_id, action, target, approver, issued, expires, nonce, signature | sign and check `order.body()` |

Actions: `watch_address`, `block_address`, `isolate_machine` (`ACTIONS`), each with one IP address as target.

From `door/door.py`: `SENSORS` says which bank a sensor belongs to, `show(text)` makes outside text safe for a screen. From `cases/worker.py`: `tell(db, org, about, reason)` writes one
notice for a person. The 512 real alerts for tests: `door/samples/alerts.jsonl`, with the clock at `2026-12-25T06:30:00.000000Z` (they become 11 cases, and the sweep adds one).

## The database
    from sentinel.model import open_db, transaction, Alert, Bad, canonical, digest, now
    db = open_db()                      # or open_db(":memory:") in a test
    with transaction(db):               # all or nothing
        db.execute("INSERT INTO findings VALUES (?,?,?,?,?,?,?)", (...))

`body` columns hold `canonical(record.as_dict())`. Read one back with `Alert(**json.loads(row["body"]))`.
Need another field or table? Put it into your own folder's module. Ask before changing `model.py`: others build on it.
