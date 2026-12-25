"""What a code can't do. A criminal is signed in as the customer and is on the phone with them.

    py -X utf8 customers.py

The three customers are scripted by us. This shows what the SYSTEM does with each answer. It says nothing about how many
real people would refuse.
"""
from db import connect, run_file
from service import BILL, LANDLORD, MINE, STRANGER, Service, fill


def main():
    run_file("02_right.sql")
    admin = connect()
    fill(admin)
    s = Service()

    def steal(amount, answer):
        """The criminal starts a payment to their own account. Then the customer's phone rings."""
        admin.execute("UPDATE pay.customer SET open_tries = 0")
        pid = s.new_payment(501, MINE, STRANGER, amount)
        if s.send(501, pid) == "wait":
            return "no code goes out: the payee is new and the amount is large"
        code = s.phone[-1][0]
        if answer == "says NO":
            return s.cancel(501, pid)
        if answer == "hangs up":
            return "waiting. The code dies after 5 minutes"
        return s.check(501, pid, code)                # reads it out, the criminal types it

    def day(hours):
        admin.execute("UPDATE pay.payee SET added_at = DATEADD(hour, ?, SYSUTCDATETIME()) WHERE account = ?", -hours, STRANGER)

    print("The criminal added their payee one minute ago")
    for amount in (450000, 49000):
        for answer in ("says NO", "hangs up", "reads the code out"):
            print(f"   {amount:>7,}  customer {answer:<19} -> {steal(amount, answer)}")
    day(25)
    print("The criminal waited 25 hours")
    print(f"   {450000:>7,}  customer {'reads the code out':<19} -> {steal(450000, 'reads the code out')}")

    print("The honest customer")
    for what, to, amount in (("electricity bill", BILL, 90000), ("rent to a new landlord", LANDLORD, 90000)):
        pid = s.new_payment(501, MINE, to, amount)
        print(f"   {amount:>7,}  {what:<28} -> {s.send(501, pid)}")

    lost = admin.execute("SELECT COALESCE(SUM(amount), 0) FROM pay.released WHERE to_account = ?", STRANGER).fetchval()
    print(f"Lost to the criminal in this run: PKR {lost:,.0f}")


if __name__ == "__main__":
    main()
