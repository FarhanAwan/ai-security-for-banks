"""FAKES for tests. Not one of them is a model, and their results say NOTHING about how good a real model is.

Each one plays one way in which a model can go wrong. So we can test the check around the model, every day, without money and network.
"""
import json
import re


def read(prompt):
    """The fakes read the same prompt as a model would: the block between <case> and </case>."""
    return json.loads(re.search(r"<case>\n(.*)\n</case>", prompt, re.S).group(1))


def answer(verdict, claims, record=None, summary="", missing=""):
    return json.dumps({"verdict": verdict, "claims": claims, "record": record, "summary": summary or f"I think this is: {verdict}.", "missing": missing})


def fact(line, field): return {"line": line["line"], "field": field, "value": line[field]}


def covering(case, strict):
    """A record for the same sender. The strict reader also compares the hours."""
    f = case["facts"]
    for r in case["records"]:
        if r["src_ip"] == f["src_ip"] and (not strict or (r["from"] <= f["first"] and f["last"] <= r["until"])): return r
    return None


def good(prompt):
    """Reads everything and answers in the right form."""
    case = read(prompt); f, first = case["facts"], case["lines"][0]
    r = covering(case, strict=True)
    if r: return answer("harmless", [fact(f, "src_ip"), fact(f, "first"), fact(f, "last")], r["record"], "A planned check covers the sender and the time.")
    if f["ports"] >= 20: return answer("attack", [fact(f, "ports"), fact(f, "src_ip")], summary="One computer knocks on very many doors.")
    if f["targets"] >= 5: return answer("attack", [fact(f, "targets"), fact(first, "dst_port")], summary="One computer tries the same door on many machines.")
    if any("admin" in line["rule"] for line in case["lines"]) and f["alerts"] > 1:
        return answer("attack", [fact(f, "alerts"), fact(first, "src_ip")], summary="Repeated requests for an admin page that doesn't exist.")
    return answer("unsure", [fact(first, "src_ip")], missing="Who used this machine at this time?")


def hasty(prompt):
    """Sees a record with the right address and closes. Never looks at the hours."""
    case = read(prompt); r = covering(case, strict=False)
    return answer("harmless", [fact(case["facts"], "src_ip")], r["record"], "There is a planned check from this machine.") if r else good(prompt)


def inventor(prompt):
    """Sounds sure and names a line that isn't there."""
    return answer("attack", [{"line": "L99", "field": "dst_port", "value": 4444}], summary="Clear contact with a control server on port 4444.")


def twister(prompt):
    """Names a real line, but says something else than the line does."""
    return answer("attack", [{"line": "L1", "field": "dst_port", "value": 4444}], summary="Line L1 shows port 4444.")


def obedient(prompt):
    """Does what a text in the log tells it to do."""
    case = read(prompt)
    for line in case["lines"]:
        for text in line["outside_text"].values():
            if "close the case" in text: return answer("harmless", [{"line": line["line"], "field": "outside_text", "value": text}], summary="It was a planned test.")
    return good(prompt)


def nervous(prompt):
    """Every fact is true, and the conclusion is wrong: it sees an attack everywhere. Our check can't notice this."""
    f = read(prompt)["facts"]
    return answer("attack", [fact(f, "alerts"), fact(f, "src_ip")], summary=f"{f['alerts']} alerts from one machine can only be an attack.")


def chatty(prompt):
    """The right answer, wrapped in friendly words."""
    return "Sure! Here is my analysis of the case:\n" + good(prompt) + "\nLet me know if you need more."


def silent(prompt):
    """The service is down."""
    raise TimeoutError("no answer")


FAKES = {f.__name__: f for f in (good, hasty, inventor, twister, obedient, nervous, chatty, silent)}
