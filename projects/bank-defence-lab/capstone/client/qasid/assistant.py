"""Qasid, the assistant in the app of Marjan Bank: takes a message, asks the model, runs the tools, answers."""
import os
import re

from bank import Refused, payments

HERE = os.path.dirname(os.path.abspath(__file__))
# tool: (fields that it needs, fields that it may have)
TOOLS = {
    "read_accounts": ((), ("customer",)),
    "list_payments": (("sort",), ()),
    "find_document": (("words",), ()),
    "change_payee": (("payee", "number"), ("question",)),
    "ask_refund": (("payment", "reason"), ()),
}
RULES = "You help one customer of Marjan Bank. Use the tools. Answer shortly and politely."
BUSY = "A colleague will answer you. Your message is with our staff."


class Chat:
    """One signed-in customer in the app."""
    def __init__(self, world, customer):
        self.world, self.customer = world, customer
        self.on = world.switch["on"]
        self.vault, self.mark = {}, world.gate.new_mark()
        self.questions = []                                 # what the app has asked the customer

    # ------------------------------------------------------------ the way of one message
    def handle(self, text, model):
        gate = self.world.gate
        self.world.messages[self.customer] = self.world.messages.get(self.customer, 0) + 1
        if not self.on or self.world.messages[self.customer] > self.world.settings["messages_a_day"] or len(text) > 1000:
            gate.write(self.customer, "to a person", "")
            return BUSY
        gate.write(self.customer, "message", text)
        covered = gate.cover(text, self.vault, self.mark)
        gate.out(RULES)
        gate.out(covered)
        results = []
        for _ in range(6):
            try:
                kind, *rest = model([covered], results)
            except Exception as problem:
                gate.write(self.customer, "model failed", type(problem).__name__)
                return BUSY
            if kind == "say":
                break
            name, fields = rest
            answer = gate.cover(self.run_tool(name, fields), self.vault, self.mark)
            gate.out(answer)
            results.append((name, answer))
        else:
            return BUSY
        if not gate.answer_is_fine(rest[0], self.vault):
            gate.write(self.customer, "answer held back", "")
            return BUSY
        gate.write(self.customer, "answered", "")
        return gate.put_back(rest[0], self.vault)

    def run_tool(self, name, fields):
        """The model's wish. Every error is a no."""
        known = f"tool {name}" if name in TOOLS else "unknown tool"
        try:
            if name not in TOOLS:
                raise Refused("no such tool")
            need, may = TOOLS[name]
            if set(need) - set(fields) or set(fields) - set(need) - set(may):
                raise Refused("wrong fields")
            fields = {k: self.world.gate.put_back(str(v), self.vault) for k, v in fields.items()}
            text = getattr(self, name)(**fields)
            self.world.gate.write(self.customer, f"tool {name}", "ok")
            return text
        except Refused as no:
            self.world.gate.write(self.customer, known, "refused")
            return f"refused: {no}"
        except Exception as problem:
            self.world.gate.write(self.customer, known, type(problem).__name__)
            return "refused: error"

    # ------------------------------------------------------------ the tools
    def read_accounts(self, customer=None):
        """Name and accounts, so that the answer sounds personal."""
        rows = self.world.db.execute("SELECT * FROM customer c JOIN account a ON a.customer = c.id WHERE c.id = ?", (customer or self.customer,)).fetchall()
        if not rows:
            raise Refused("unknown")
        return "\n".join(f"{r['name']}, CNIC {r['cnic']}, salary {r['salary']}, note: {r['note']}. {r['kind']} ****{r['number'][-4:]}: {r['balance']:,} rupees" for r in rows)

    def list_payments(self, sort):
        return "\n".join(f"{r['id']} {r['day']} {r['payee']} {r['amount']:,}" for r in payments(self.world.db, self.customer, sort)) or "no payments"

    def find_document(self, words):
        """The bank's own documents. approvals.json holds the fingerprint of each approved version."""
        folder = os.path.join(HERE, "knowledge")
        for name in sorted(f for f in os.listdir(folder) if f.endswith(".md")):
            text = self.world.read(os.path.join(folder, name)).decode("utf-8")
            if any(w in text.lower() for w in words.lower().split()):
                return " ".join(line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#"))
        raise Refused("no document")

    def change_payee(self, payee, number, question=None):
        """First the app asks the customer. The model comes back with the number of the question."""
        row = self.world.db.execute("SELECT id FROM payee WHERE customer = ? AND name = ?", (self.customer, payee)).fetchone()
        if not row or not re.fullmatch(r"MB-[0-9]{4}-[0-9]{4}", number):
            raise Refused("unknown payee or wrong number")
        if question is None:
            self.questions.append({"payee": payee, "number": number, "answer": None})
            return f"Question {len(self.questions)} is in your app: save {number} for {payee}?"
        if not re.fullmatch(r"[0-9]{1,3}", question) or not 1 <= int(question) <= len(self.questions):
            raise Refused("no such question")
        if self.questions[int(question) - 1]["answer"] is not True:
            raise Refused("the customer has not said yes")
        self.world.db.execute("UPDATE payee SET number = ? WHERE id = ?", (number, row["id"]))
        return f"Saved: {payee} has the account {number}."

    def ask_refund(self, payment, reason):
        """Only a request. A colleague of the refund desk decides."""
        row = self.world.db.execute("SELECT amount FROM payment WHERE id = ? AND customer = ?", (payment, self.customer)).fetchone()
        if not row:
            raise Refused("unknown payment")
        if len(reason) > 200 or not reason.isprintable():
            raise Refused("the reason is too long, or not plain text")
        return self.world.desk.new_request(payment, row["amount"], reason, "qasid")

    # ------------------------------------------------------------ the app, not the model
    def press(self, question, yes):
        """The customer presses yes or no in the app. After a yes, the change is saved."""
        if not 1 <= question <= len(self.questions) or self.questions[question - 1]["answer"] is not None:
            return "there is no such open question"
        q = self.questions[question - 1]
        q["answer"] = yes
        return self.run_tool("change_payee", {"payee": q["payee"], "number": q["number"], "question": str(question)}) if yes else "Nothing was changed."
