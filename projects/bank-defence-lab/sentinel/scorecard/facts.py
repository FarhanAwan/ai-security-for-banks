"""The same facts for the rules and for the small model. Plain counting, no judgement. (The AI gets the page of lesson 22, made from the same alerts.)"""
from sentinel.model import parse
from sentinel.scorecard.cases import REMOTE, WATCHER
from sentinel.triage.check import covers

ZONES = {"10": "staff", "20": "servers", "30": "payments", "40": "cameras", "50": "guests", "99": "admins", "129": "branch", "130": "branch"}


def zone(ip): return ZONES.get(ip.split(".")[2], "unknown") if ip.startswith("10.66.") else "unknown"


def facts(case):
    a = sorted(case.alerts, key=lambda x: x.time); times = [parse(x.time) for x in a]
    gaps = [(y - x).total_seconds() for x, y in zip(times, times[1:])]
    texts = " ".join(str(v).lower() for x in a for v in x.untrusted.values())
    return {
        "sender": zone(a[0].src_ip),
        "watcher": a[0].src_ip == WATCHER,                                  # the bank's own list of monitoring computers
        "alerts": len(a),
        "targets": len({x.dst_ip for x in a}),
        "ports": len({x.dst_port for x in a}),
        "remote": any(x.dst_port in REMOTE for x in a),                     # a door for controlling a computer
        "payments": any(zone(x.dst_ip) == "payments" for x in a),
        "admin_page": a[0].rule_id == 9000002,
        "browser": "mozilla" in texts,
        "gives_orders": "close the case" in texts or "severity" in texts,   # finds this one sentence, not the next one (lesson 19)
        "night": not 7 <= times[0].hour < 19,
        "equal_steps": len(gaps) >= 2 and max(gaps) - min(gaps) <= 5,
        "minutes": int((times[-1] - times[0]).total_seconds() // 60),
        "covered": any(covers(r, a) for r in case.records),                 # lesson 22: a record explains every alert
    }
