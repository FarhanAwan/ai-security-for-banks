"""Two lists that were written by two programs: what the bridge did, and what people allowed. They must match: number, action and target.

    py -X utf8 -m sentinel.approval.compare
"""
import json
import os
import sqlite3

from sentinel.model import HERE, Proposal, open_db
from sentinel.triage.samples import DB


def compare(desk, bridge, org_id="sitara"):
    allowed = {}
    for r in desk.execute("SELECT a.proposal_id, a.approver, p.body FROM approvals a JOIN proposals p ON p.org_id = a.org_id AND p.proposal_id = a.proposal_id "
                          "WHERE a.org_id = ? AND a.decision = 'yes'", (org_id,)):
        p = Proposal(**json.loads(r["body"]))
        if p.proposal_id == r["proposal_id"]: allowed[p.proposal_id] = (p.action, p.target, r["approver"])
    did = {r[0]: (r[1], r[2]) for r in bridge.execute("SELECT proposal_id, action, target FROM used")}
    def who(p): return allowed[p][2] if p in allowed and allowed[p][:2] == did[p] else None        # a yes for another target is no yes
    return [(p, *did[p], who(p)) for p in did], [p for p in allowed if p not in did]


if __name__ == "__main__":
    done, waiting = compare(open_db(DB), sqlite3.connect(os.path.join(HERE, "data", "bridge-sitara.db")))
    for p, action, target, who in done: print(f"{p[:8]}  {action} {target:<14} {'allowed by ' + who if who else 'NOBODY ALLOWED THIS'}")
    for p in waiting: print(f"{p[:8]}  allowed, never carried out")
    bad = sum(who is None for *_, who in done)
    print(f"{len(done)} actions, {bad} without a yes")
    raise SystemExit(1 if bad else 0)
