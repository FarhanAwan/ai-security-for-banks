"""The mixed exercise of part C: five small jobs, one from each lesson 13 to 17. Copy this file to my_cases.py and work there.

    copy start_cases.py my_cases.py
    py -X utf8 mixed.py            tells you which jobs are right, and what a wrong one would do to the bank

The jobs are not in the order of the lessons. First say which lesson each one belongs to. Each needs 3 to 10 lines.
"""


def job_1(payments, level):
    """Junaid wants to know what a level costs. payments: list of dicts with account, score, stolen (True or False).
    Return (stolen accounts caught, honest accounts stopped). An account counts once, however many payments it has."""
    return 0, 0


def job_2(row, given_hash, now):
    """Somebody typed a code. row: dict with hash, tries, used, expires. now and expires are numbers.
    Return "approved", "wrong" or "closed", and change row the way the table must look afterwards.
    Three tries at most. A closed row must not even be compared."""
    return "wrong"


def job_3(events, limit):
    """Failed sign-ins: list of dicts with target, workstation, ip. Return the sorted places where at least `limit`
    different accounts failed. In our data the ip is often "-"."""
    return []


def job_4(limits, requests):
    """Limits in force: dict account -> amount. requests: list of dicts with nr, account, amount, applied (True or False).
    Return the sorted accounts whose limit does not fit the newest applied request. No request at all is also a finding."""
    return []


def job_5(last_event_utc, now_karachi, normal_per_day, wrong_in, budget):
    """Two questions for the night shift. last_event_utc and now_karachi are datetimes with a zone.
    Return (minutes of silence, True if the false alarms of a day fit into the budget).
    The rule is wrong on 1 normal event in `wrong_in`."""
    return 0, True
