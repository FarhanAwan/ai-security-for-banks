"""What is in the queue, which cases are open, who was told:   py -X utf8 -m sentinel.cases.board"""
import argparse

from sentinel.model import DEFAULT_DB, open_db

p = argparse.ArgumentParser()
p.add_argument("--org", default="sitara"); p.add_argument("--db", default=DEFAULT_DB)
a = p.parse_args()
db = open_db(a.db)
q = db.execute("SELECT state, count(*) AS n FROM queue WHERE org_id = ? GROUP BY state ORDER BY state", (a.org,)).fetchall()
print("queue:   " + (", ".join(f"{r['n']} {r['state']}" for r in q) or "empty"))
rows = db.execute("SELECT * FROM cases WHERE org_id = ? ORDER BY severity, alerts DESC, title", (a.org,)).fetchall()
print(f"cases:   {len(rows)}, with {db.execute('SELECT count(DISTINCT alert_id) FROM case_alerts WHERE org_id = ?', (a.org,)).fetchone()[0]} different alerts")
for r in rows: print(f"  {r['case_id'][:8]}  severity {r['severity']}  {r['alerts']:3} alerts  {r['state']:<18}  {r['title']}")
b = db.execute("SELECT day, used FROM budget WHERE org_id = ? ORDER BY day DESC LIMIT 1", (a.org,)).fetchone()
if b: print(f"budget:  {b['used']} questions on {b['day']}")
for r in db.execute("SELECT reason, count(*) AS n FROM notices WHERE org_id = ? AND seen_by IS NULL GROUP BY reason ORDER BY reason", (a.org,)): print(f"notice:  {r['n']} x {r['reason']}")
