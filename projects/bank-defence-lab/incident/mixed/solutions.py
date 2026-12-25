"""Our answers. Try it yourself first: the exercise is worth nothing if you read this before."""


def job_1(payments, level):                                    # lesson 16: two numbers, counted per account
    hit = {True: set(), False: set()}
    for p in payments:
        if p["score"] >= level:
            hit[p["stolen"]].add(p["account"])
    return len(hit[True]), len(hit[False])


def job_2(row, given_hash, now):                               # lesson 15: count first, compare second, spend once
    if row["used"] or row["tries"] >= 3 or now >= row["expires"]:
        return "closed"
    row["tries"] += 1
    if given_hash != row["hash"]:
        return "wrong"
    row["used"] = True
    return "approved"


def job_3(events, limit):                                      # lesson 14: different accounts, grouped by the field that is filled
    places = {}
    for e in events:
        places.setdefault(e["workstation"], set()).add(e["target"])
    return sorted(p for p, accounts in places.items() if len(accounts) >= limit)


def job_4(limits, requests):                                   # lesson 17: the side door, against the newest applied request
    newest = {}
    for r in sorted(requests, key=lambda r: r["nr"]):
        if r["applied"]:
            newest[r["account"]] = r["amount"]
    return sorted(a for a, amount in limits.items() if newest.get(a) != amount)


def job_5(last_event_utc, now_karachi, normal_per_day, wrong_in, budget):      # lesson 13: one clock, and count per day
    silent = (now_karachi - last_event_utc).total_seconds() // 60              # both have a zone, so Python does the shift
    return silent, normal_per_day / wrong_in <= budget
