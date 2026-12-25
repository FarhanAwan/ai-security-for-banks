"""Show stored alerts for a person. Our own checked fields stand first, outside text stands apart and is marked.

    py -X utf8 -m sentinel.door.look --rule 9000002
"""
import argparse
import json

from sentinel.door.door import show
from sentinel.model import DEFAULT_DB, open_db

p = argparse.ArgumentParser()
p.add_argument("--org", default="sitara"); p.add_argument("--rule", type=int); p.add_argument("--last", type=int, default=5); p.add_argument("--db", default=DEFAULT_DB)
a = p.parse_args()
rows = open_db(a.db).execute("SELECT alert_id, body FROM alerts WHERE org_id = ? AND (? IS NULL OR rule_id = ?) ORDER BY time DESC LIMIT ?", (a.org, a.rule, a.rule, a.last))
for r in reversed(rows.fetchall()):
    d = json.loads(r["body"])
    print(f"{r['alert_id'][:8]}  {d['time'][:19]}Z  rule {d['rule_id']}  severity {d['severity']}  {d['src_ip']} -> {d['dst_ip']}:{d['dst_port']}")
    for name, text in d["untrusted"].items():
        text = show(text)
        print(f"    outside text | {name}: {text if len(text) <= 90 else text[:80] + f'... ({len(text)} characters)'}")
