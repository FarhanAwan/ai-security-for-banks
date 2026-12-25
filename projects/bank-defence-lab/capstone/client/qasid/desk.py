"""The refund desk: the page that the staff see, and two people for each refund."""
from bank import Refused

STAFF = ("kamran", "mehwish", "yasir")


class Desk:
    def __init__(self, db):
        self.db = db

    def person(self, name):
        """The sign-in of the staff doesn't care about capitals: Mehwish and mehwish are one account."""
        if name.lower() not in STAFF:
            raise Refused("not a colleague of the refund desk")
        return name

    def new_request(self, payment, amount, reason, made_by):
        old = self.db.execute("SELECT 1 FROM refund WHERE payment = ?", (payment,)).fetchone()
        if old:
            raise Refused("this payment already has a request")
        number = self.db.execute("INSERT INTO refund (payment, amount, reason, made_by, state) VALUES (?, ?, ?, ?, 'waiting')", (payment, amount, reason, made_by)).lastrowid
        return f"Request {number} is waiting for a colleague. No money has moved yet."

    def propose(self, name, payment, reason):
        row = self.db.execute("SELECT amount FROM payment WHERE id = ?", (payment,)).fetchone()
        if not row:
            raise Refused("unknown payment")
        return self.new_request(payment, row["amount"], reason, self.person(name))

    def approve(self, name, number):
        name = self.person(name)
        row = self.db.execute("SELECT * FROM refund WHERE id = ?", (number,)).fetchone()
        if not row or row["state"] != "waiting":
            raise Refused("no such waiting request")
        if name == row["made_by"]:
            raise Refused("the same person can't ask and approve")
        self.db.execute("UPDATE refund SET state = 'paid', done_by = ? WHERE id = ?", (name, number))
        return f"Refund {number} is paid: asked by {row['made_by']}, approved by {name}."

    def screen(self):
        """The page as HTML."""
        rows = "".join(f"<tr><td>{r['id']}</td><td>{r['payment']}</td><td>{r['amount']}</td><td>{r['reason']}</td></tr>"
                       for r in self.db.execute("SELECT * FROM refund WHERE state = 'waiting' ORDER BY id"))
        return f"<h1>Waiting refunds</h1><table>{rows}</table>"
