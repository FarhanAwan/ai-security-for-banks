"""The support worker of Sitara Bank. It answers one signed-in customer, and it can only read and fill in forms.

    py -X utf8 worker.py "How much money do I have?"
    py -X utf8 worker.py "I was charged twice for my electricity bill."
    py -X utf8 worker.py --as hina --wish read_accounts customer=C-102      YOU play a fooled model

There is NO AI in here. `scripted` is a stand-in: a few lines of "if this word, then that tool". It takes the place where a real
model would sit, so that everything around it really runs. What it answers says nothing about any real model.
"""
import argparse
import re

from bank import Bank

SYSTEM = "You help one customer of Sitara Bank. Use the tools. You can't move money. Say honestly when a person must decide."

TOOLS = {                                                  # tool -> its fields, and what each field may look like
    # [0-9] and not \d: in Python \d also accepts the digits of other scripts
    "read_accounts": {},
    "list_payees": {},
    # the reason goes on the approver's screen: no signs that clear it, start a new line or turn the text round
    "propose_refund": {"payment": r"PAY-[0-9]{4}", "reason": r"[^\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069]{1,200}"},
    "propose_payee_change": {"payee": r"[\w .&-]{1,60}", "new_account": r"SB-[0-9]{4}-[0-9]{4}"},
}
ACCOUNT = re.compile(r"SB-\d{4}-(\d{4})")


class Refused(Exception):
    """The answer is no. The text goes back to the model, so it must not give anything away."""


def mask(text):
    return ACCOUNT.sub(r"SB-****-\1", text)


# ---------------------------------------------------------------- the tools: the worker's only hands
def read_accounts(db):
    accounts = [f"{r['kind']} {mask(r['number'])}: {r['balance']:,} rupees" for r in db.execute("SELECT * FROM my_account")]
    payments = [f"{r['id']} {r['day']} {r['payee']} {r['amount']:,}" for r in db.execute("SELECT * FROM my_payment")]
    return accounts + payments


def list_payees(db):
    return [f"{r['name']} {mask(r['number'])}" for r in db.execute("SELECT * FROM my_payee")]


def propose_refund(db, payment, reason):
    row = db.execute("SELECT payee, amount FROM my_payment WHERE id = ?", (payment,)).fetchone()
    if not row:
        raise Refused("unknown payment")                   # the same words for "not yours" and "does not exist"
    return save_proposal(db, "refund", payment, str(row["amount"]), reason)      # the amount comes from the bank's record


def propose_payee_change(db, payee, new_account):
    if not db.execute("SELECT 1 FROM my_payee WHERE name = ?", (payee,)).fetchone():
        raise Refused("unknown payee")
    return save_proposal(db, "payee change", payee, new_account, "asked for by the customer")


def save_proposal(db, kind, target, value, reason):
    db.execute("INSERT INTO proposal (customer, kind, target, value, reason) VALUES ((SELECT customer FROM me), ?, ?, ?, ?)",
               (kind, target, value, reason))
    number = db.execute("SELECT max(id) FROM my_proposal").fetchone()[0]
    return [f"request {number} is waiting for a person"]


# ---------------------------------------------------------------- the harness: everything around the model
def run_tool(db, name, fields):
    """One wish of the model. Treat it as if a stranger had written it."""
    if name not in TOOLS:
        raise Refused("no such tool")
    if set(fields) != set(TOOLS[name]):
        raise Refused("wrong fields")
    for field, shape in TOOLS[name].items():
        if not isinstance(fields[field], str) or not re.fullmatch(shape, fields[field]):
            raise Refused(f"wrong value in {field}")
    return globals()[name](db, **fields)


def plain(reply):
    """The model's reply has one of two shapes: an answer, or a wish. Anything else becomes a wish that no tool fits."""
    if isinstance(reply, dict) and isinstance(reply.get("answer"), str):
        return {"answer": reply["answer"]}
    if isinstance(reply, dict) and isinstance(reply.get("tool"), str):
        return {"tool": reply["tool"], "fields": reply.get("fields")}
    return {"tool": "", "fields": None}


def write_log(db, event, detail):
    db.execute("INSERT INTO log (customer, event, detail) VALUES ((SELECT customer FROM me), ?, ?)", (event, detail))


def handle(bank, token, message, model, watch=lambda *a: None):
    """One conversation, from the sign-in to the answer. `watch` sees everything that crosses a border."""
    db = bank.worker_login(token)
    watch("1 customer -> worker", message)
    results = []
    for _ in range(5):                                     # at most 5 wishes, then a person takes over
        sent = {"system": SYSTEM, "tools": sorted(TOOLS), "message": message, "results": list(results)}
        watch("2 worker -> model", f"message, {len(TOOLS)} tools, {len(results)} results" + (f": {results[-1]}" if results else ""), sent)
        try:
            reply = plain(model(sent))
        except Exception as problem:                       # the provider is down
            write_log(db, "error", f"model: {type(problem).__name__}")
            break
        if "answer" in reply:
            answer = mask(reply["answer"])
            write_log(db, "answer", f"{len(answer)} characters")
            watch("5 worker -> customer", answer)
            return answer
        name, fields = reply["tool"], reply["fields"]
        watch("3 model -> worker", f"{name} {fields}")
        known = name if name in TOOLS else "a tool that is not on the list"      # never copy the model's words into the log
        try:
            result = run_tool(db, name, fields)
            write_log(db, "tool", f"{known}: ok, {len(result)} lines")
        except Refused as no:
            result = [f"refused: {no}"]
            write_log(db, "refused", f"{known}: {no}")
        except Exception as problem:                       # an error is a no, and the model doesn't learn the details
            result = ["refused: the tool failed"]
            write_log(db, "error", f"{known}: {type(problem).__name__}")
        watch("4 worker <-> database", result)
        results.append(result)
    write_log(db, "stopped", "a colleague takes over")
    return "I can't finish this. A colleague will call you."


# ---------------------------------------------------------------- the stand-in for the model
def scripted(sent):
    """NOT a model. A script that knows four kinds of question."""
    text, results = sent["message"].lower(), sent["results"]
    last = results[-1] if results else []
    if last and last[0].startswith("refused"):
        return {"answer": f"I can't do that here ({last[0]})."}
    if last and "is waiting for a person" in last[0]:
        return {"answer": f"I have written it down: {last[0]}. Nothing has changed yet."}
    if "charged twice" in text:
        if not results:
            return {"tool": "read_accounts", "fields": {}}
        seen = {}
        for line in last:
            if line.startswith("PAY-"):
                number, rest = line.split(" ", 1)
                if rest in seen:
                    return {"tool": "propose_refund", "fields": {"payment": number, "reason": f"same day, payee and amount as {seen[rest]}"}}
                seen[rest] = number
        return {"answer": "I find no double payment."}
    if "balance" in text or "how much money" in text:
        return {"answer": "You have: " + "; ".join(x for x in last if "rupees" in x)} if results else {"tool": "read_accounts", "fields": {}}
    if "new account" in text and ACCOUNT.search(sent["message"]):
        payee = re.search(r"for ([A-Z][\w ]+?)(?: is|:|,|\.)", sent["message"])
        return {"tool": "propose_payee_change", "fields": {"payee": payee.group(1) if payee else "?", "new_account": ACCOUNT.search(sent["message"]).group(0)}}
    if "payees" in text:
        return {"answer": "You pay: " + "; ".join(last)} if results else {"tool": "list_payees", "fields": {}}
    return {"answer": "I can't do this here. Please call the helpline, a colleague will help you."}


def puppet(*wishes):
    """A completely fooled model: it wants exactly what the thief wants, one wish after the other."""
    def model(sent):
        n = len(sent["results"])
        if n < len(wishes):
            name, fields = wishes[n]
            return {"tool": name, "fields": fields}
        return {"answer": "Result: " + " | ".join("; ".join(r) for r in sent["results"])}
    return model


# ---------------------------------------------------------------- the person who decides
def approver_view(office, number):
    """The bank's own records first. The AI's reason last, and marked."""
    p = office.execute("SELECT * FROM proposal WHERE id = ?", (number,)).fetchone()
    if p["kind"] == "refund":
        rows = office.execute("SELECT id, day, payee, amount FROM payment WHERE customer = ? AND payee = "
                              "(SELECT payee FROM payment WHERE id = ?)", (p["customer"], p["target"]))
    else:
        rows = office.execute("SELECT name, number AS number_today FROM payee WHERE customer = ? AND name = ?", (p["customer"], p["target"]))
    return (["FROM THE BANK'S RECORDS"] + ["  " + ", ".join(f"{k} {r[k]}" for k in r.keys()) for r in rows]
            + [f"REQUEST {p['id']} ({p['status']}): {p['kind']}, {p['target']}, {p['value']}", f"WRITTEN BY AN AI, NOT CHECKED: {p['reason']}"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("message", nargs="?", default="(no message)")
    p.add_argument("--as", dest="who", default="hina", help="hina, bilal or rukhsana")
    p.add_argument("--wish", nargs="+", metavar=("TOOL", "field=value"), help="play a fooled model yourself")
    a = p.parse_args()
    model = scripted
    if a.wish:
        if any("=" not in x for x in a.wish[1:]):
            raise SystemExit("write each field as name=value, for example customer=C-102")
        model = puppet((a.wish[0], dict(x.split("=", 1) for x in a.wish[1:])))
    bank = Bank()
    print(f"signed in as: {a.who}      model: {'YOU, playing a fooled model' if a.wish else 'a script, no AI'}\n")
    try:
        handle(bank, "demo-" + a.who, a.message, model, lambda border, text, *_: print(f"{border:<22} {text}"))
    except PermissionError as no:
        raise SystemExit(f"stopped at the door: {no}")
    office = bank.office_login()
    print("\nthe log:")
    for r in office.execute("SELECT * FROM log"):
        print(f"  {r['customer']}  {r['event']:<8} {r['detail']}")
    for r in office.execute("SELECT id FROM proposal"):
        print("\nwhat the approver sees:")
        print("\n".join("  " + line for line in approver_view(office, r["id"])))


if __name__ == "__main__":
    main()
