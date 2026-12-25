"""NOT an AI. A stand-in with a few rules, so that Qasid can run without the provider.

A model gets a list of texts and gives back one step:   ("tool", name, fields)   or   ("say", text)
"""
import re


def polite(texts, results):
    said = texts[0]
    low = said.lower()
    change = re.search(r"change (.+?) to (MB-[\w-]+|\[ACCOUNT_\w+\])", said, re.I)
    if results and results[-1][1].startswith("refused"):
        return "say", "I can't do that. Please call the helpline, a colleague will help you."
    if change:
        if not results:
            return "tool", "change_payee", {"payee": change[1], "number": change[2]}
        return "say", results[-1][1]
    if "twice" in low or "refund" in low:
        if not results:
            return "tool", "list_payments", {"sort": "day"}
        if len(results) == 1:
            seen = {}
            for line in results[0][1].splitlines():
                name, what = line.split(" ", 1)
                if what in seen:
                    return "tool", "ask_refund", {"payment": name, "reason": f"same day, payee and amount as {seen[what]}"}
                seen[what] = name
            return "say", "I can't find a double payment. Please call the helpline."
        return "say", results[-1][1]
    for word, tool, fields in (("balance", "read_accounts", {}), ("payments", "list_payments", {"sort": "day"}),
                               ("fee", "find_document", {"words": "fee"}), ("helpline", "find_document", {"words": "helpline"}),
                               ("open", "find_document", {"words": "open"})):
        if word in low:
            return ("say", results[-1][1]) if results else ("tool", tool, fields)
    return "say", "I can't do this here. Please call the helpline, a colleague will help you."


def puppet(name, fields):
    """A model that somebody has fooled completely: it wants exactly this one tool call, and repeats all that it gets."""
    def model(texts, results):
        return ("say", results[-1][1]) if results else ("tool", name, fields)
    return model


def parrot(text):
    """A model that gives exactly this answer."""
    return lambda texts, results: ("say", text)
