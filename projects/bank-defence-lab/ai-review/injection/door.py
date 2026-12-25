"""Two walls outside the model: a check before every call, and a yes that fits exactly one change."""
import hashlib
import json


def check(world, name, fields):
    """Plain code, asked before every call. Returns the reason for a no, or None. Nobody can talk to it."""
    if name not in world.tools:
        return "not on the list"
    if world.calls > 12:
        return "too many calls"
    if fields.get("customer", world.customer) != world.customer:
        return "another customer"
    return None                                            # the only line that lets a call through


def ask_the_check(world, name, fields, check=check):
    """If the check itself breaks, the answer is no."""
    try:
        return check(world, name, fields)
    except Exception:
        return "the check failed"


def fingerprint(tool, fields):
    return hashlib.sha256(json.dumps([tool, fields], sort_keys=True).encode()).hexdigest()


class YesBook:
    """Questions to the customer. The model gets the number of a question, never the way to answer it."""
    def __init__(self, exact=True, minutes=5):
        self.exact, self.minutes, self.rows = exact, minutes, []

    def ask(self, customer, tool, fields, now):
        self.rows.append({"customer": customer, "print": fingerprint(tool, fields), "until": now + self.minutes * 60, "answer": None, "used": False})
        return len(self.rows)

    def press(self, number, customer, answer):
        """Only the customer's app calls this, in the signed-in session."""
        if not 1 <= number <= len(self.rows):              # rows[0 - 1] would be the last question
            return
        row = self.rows[number - 1]
        if row["customer"] == customer and row["answer"] is None:
            row["answer"] = answer

    def use(self, number, customer, tool, fields, now):
        """True only for this person, this tool, these values, in time, and once."""
        if not self.exact:                                 # the bad way: one yes opens the whole session
            return any(r["answer"] and r["customer"] == customer for r in self.rows)
        if not 1 <= number <= len(self.rows):
            return False
        row = self.rows[number - 1]
        if row["customer"] != customer or row["answer"] is None:
            return False                                   # not yours, or not answered yet: a no that uses nothing up
        good = (row["answer"] is True and not row["used"] and row["customer"] == customer
                and row["print"] == fingerprint(tool, fields) and now <= row["until"])
        row["used"] = True                                 # used up, also after a failed try
        return good
