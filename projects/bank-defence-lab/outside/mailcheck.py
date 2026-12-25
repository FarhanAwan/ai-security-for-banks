"""Lesson 11, part 2: what does a receiving mail server decide about eight mails, with the records that you wrote?

    py -X utf8 mailcheck.py my.zone                 check your records
    py -X utf8 mailcheck.py my.zone --why 6         every step for mail 6
    py -X utf8 mailcheck.py my.zone --repaired      after the payroll company signs with our name

Real: the rules of SPF and DMARC, and your records. Simulated: the mails. They are only envelopes without any text, and
"signed_by" says which name's signature (DKIM) was found good. No mail is sent.
"""
import argparse
import ipaddress
import json
import re
from pathlib import Path

from records import WISH, read_dmarc, read_spf, read_zone

HERE = Path(__file__).resolve().parent


class TooManyQuestions(Exception):
    pass


def spf(zone, ip, domain, count=None):
    """May this address send for this name? pass, fail, softfail, neutral, none or permerror."""
    top = count is None
    count = count if count is not None else [0]
    try:
        record = read_spf(zone.get(domain, []))
        if "problem" in record:
            return "none" if record["problem"].startswith("no ") else "permerror"
        for part in record["record"].split()[1:]:
            if re.match(r"[A-Za-z][\w.-]*=", part):              # redirect= comes last, other words with = change nothing
                continue
            sign, name = (part[0], part[1:]) if part[0] in "+-~?" else ("+", part)
            name = name.lower()
            if name.startswith(("ip4:", "ip6:")):
                hit = ipaddress.ip_address(ip) in ipaddress.ip_network(name[4:], strict=False)
            elif name.startswith("include:"):
                count[0] += 1
                if count[0] > 10:
                    raise TooManyQuestions
                inner = spf(zone, ip, name[8:], count)
                if inner in ("none", "permerror"):
                    return "permerror"
                hit = inner == "pass"                       # a "fail" inside an include only means: not in that list
            elif name == "all":
                hit = True
            else:
                raise ValueError(f"this small checker doesn't know '{part}'. Use ip4:, ip6:, include:, redirect= and all")
            if hit:
                return {"+": "pass", "-": "fail", "~": "softfail", "?": "neutral"}[sign]
        if record["redirect"]:                              # "my list stands there": its answer is our answer
            count[0] += 1
            if count[0] > 10:
                raise TooManyQuestions
            inner = spf(zone, ip, record["redirect"], count)
            return "permerror" if inner == "none" else inner
        return "neutral"
    except TooManyQuestions:
        if not top:
            raise
        return "permerror"


def main_name(domain):
    """alerts.sitarabank.example belongs to sitarabank.example. Simplified: the last two parts. (It would be wrong for .com.pk)"""
    return ".".join(domain.split(".")[-2:])


def fits(checked, seen, mode):
    """Alignment: does the name that passed belong to the name that people see? r = relaxed, s = strict."""
    return checked == seen if mode == "s" else main_name(checked) == main_name(seen)


def decide(zone, mail):
    """Return a dict with every step. This is the whole of DMARC."""
    policy, inherited = read_dmarc(zone.get(f"_dmarc.{mail['from']}", [])), False
    if "DMARC record" in policy.get("problem", "") and mail["from"] != main_name(mail["from"]):       # none of its own, so ask the main name
        policy, inherited = read_dmarc(zone.get(f"_dmarc.{main_name(mail['from'])}", [])), True
    out = {"spf": spf(zone, mail["ip"], mail["envelope"]), "policy": policy}
    out["spf_fits"] = out["spf"] == "pass" and fits(mail["envelope"], mail["from"], policy.get("aspf", "r"))
    out["dkim_fits"] = bool(mail["signed_by"]) and fits(mail["signed_by"], mail["from"], policy.get("adkim", "r"))
    if "problem" in policy:
        out.update(dmarc="none", then="deliver, nobody asked for a check")
        return out
    out["dmarc"] = "pass" if out["spf_fits"] or out["dkim_fits"] else "fail"
    wish = policy["sp"] if inherited else policy["p"]
    if policy["test"]:
        wish = {"reject": "quarantine"}.get(wish, "none")
    out["then"] = "deliver" if out["dmarc"] == "pass" else {"none": "deliver, but report it", "quarantine": "spam folder",
                                                           "reject": "spam folder or refuse"}[wish]
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("zone")
    p.add_argument("--why", type=int)
    p.add_argument("--repaired", action="store_true")
    a = p.parse_args()
    zone = read_zone(HERE / "data" / "others.zone")
    zone.update(read_zone(a.zone))
    mails = json.loads((HERE / "data" / "mails.json").read_text(encoding="utf-8"))
    if a.repaired:
        for m in mails:
            m["signed_by"] = m.get("repaired_signed_by", m["signed_by"])
    if a.why:
        m = next(m for m in mails if m["id"] == a.why)
        r = decide(zone, m)
        yes = lambda x: "yes" if x else "no"
        print(f"  mail {m['id']}: {m['what']}\n    people see     From: {m['from']}\n    the envelope   {m['envelope']}, from address {m['ip']}")
        print(f"    1. SPF for {m['envelope']}: {r['spf']}\n       and does that name belong to the From name? {yes(r['spf_fits'])}")
        print(f"    2. DKIM signature: {'good, by ' + m['signed_by'] if m['signed_by'] else 'none'}\n       and does that name belong to the From name? {yes(r['dkim_fits'])}")
        print(f"    3. DMARC: one yes is enough -> {r['dmarc']}")
        if "p" in r["policy"]:
            print(f"    4. The owner's wish is p={r['policy']['p']} ({WISH[r['policy']['p']]}) -> {r['then']}")
        else:
            print(f"    4. {r['policy']['problem']} -> {r['then']}")
        return
    print(f"  {'':<3}{'mail':<43}{'SPF':<10}{'DKIM by':<26}{'DMARC':<7}then")
    hurt = through = 0
    for m in mails:
        r = decide(zone, m)
        delivered = r["then"].startswith("deliver")
        hurt += m["honest"] and not delivered
        through += not m["honest"] and delivered
        note = {(True, "fail"): "  <- honest, but fails", (False, "pass"): "  <- a stranger"}.get((m["honest"], r["dmarc"]), "")
        print(f"  {m['id']:<3}{m['what']:<43}{r['spf']:<10}{m['signed_by'] or '-':<26}{r['dmarc']:<7}{r['then']}{note}")
    ours = read_dmarc(zone.get("_dmarc.sitarabank.example", []))
    warning = ours.get("warning") or ours.get("problem")
    if warning:
        print(f"\n  CAREFUL: {warning}")
    print(f"\n  honest mails that don't arrive: {hurt}    strangers' mails that arrive: {through}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as problem:
        raise SystemExit(f"  stopped: {problem}")
