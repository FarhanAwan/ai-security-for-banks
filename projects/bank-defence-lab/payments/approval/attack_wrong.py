"""Six holes in the wrong version, each one shown with a real run.   py -X utf8 attack_wrong.py"""
import threading
import time

from db import connect, run_file, short

BILL, STRANGER = 1, 2           # payment 1: 1,500 for electricity. Payment 2: 450,000 to a stranger
con = connect()
many = []                       # connections for the attacks "at the same moment", opened once


def fresh(code="482913"):
    con.execute("DELETE pay.w_released; DELETE pay.w_code; DELETE pay.w_compared;"
                "UPDATE pay.w_payment SET to_account = 'PK00SITA0000000000001500' WHERE payment_id = 1;"
                f"INSERT pay.w_code (customer_id, code) VALUES (501, '{code}')")


def released():
    return [(r.to_account[-4:], f"{r.amount:,.0f}") for r in con.execute("SELECT to_account, amount FROM pay.w_released")]


def at_once(calls):
    """Run each (procedure, payment, code) on its own connection, all at the same moment."""
    while len(many) < len(calls): many.append(connect())
    answers = [None] * len(calls)
    gate = threading.Barrier(len(calls))

    def one(i):
        gate.wait()
        try:
            answers[i] = many[i].execute(f"EXEC pay.{calls[i][0]} 501, ?, ?", calls[i][1], calls[i][2]).fetchval()
        except Exception as ex:
            answers[i] = short(ex)
    threads = [threading.Thread(target=one, args=(i,)) for i in range(len(calls))]
    for t in threads: t.start()
    for t in threads: t.join()
    return answers


def main():
    run_file("01_wrong.sql")

    print("1. The code stands readable in the table")
    fresh()
    seen = connect("pay_reader").execute("SELECT code FROM pay.w_code WHERE customer_id = 501").fetchval()
    print(f"   a user who may only read reports sees: {seen}")

    print("2. The code belongs to the customer, not to the payment")
    fresh()
    con.execute("EXEC pay.w_check 501, ?, '482913'", STRANGER)
    print(f"   code asked for: 1,500 to ...1500.   released: {released()}")

    print("3. The payment is changed after the code was sent")
    fresh()
    con.execute("UPDATE pay.w_payment SET to_account = 'PK00SITA0000000000667781' WHERE payment_id = 1")
    con.execute("EXEC pay.w_check 501, ?, '482913'", BILL)
    print(f"   message said ...1500.               released: {released()}")

    print("4. A wrong code gives the try back")
    fresh()
    start, n = time.perf_counter(), 300
    for i in range(n):
        try:
            con.execute("EXEC pay.w_check 501, 1, ?", f"{i:06d}")
        except Exception as ex:
            last = short(ex)
    took = time.perf_counter() - start
    tries = con.execute("SELECT tries FROM pay.w_code").fetchval()
    print(f"   {n} wrong codes in {took:.1f} s, last answer: {last}")
    print(f"   tries in the table: {tries}   (limit 3)")
    print(f"   all 1,000,000 codes on one connection, at this speed: {took / n * 1e6 / 60:.0f} minutes")

    print("5. Version 2 commits, but compares first: 50 wrong codes at the same moment")
    for r in range(3):
        fresh()
        at_once([("w_check2", BILL, f"{i:06d}") for i in range(50)])
        n = con.execute("SELECT COUNT(*) FROM pay.w_compared").fetchval()
        print(f"   round {r + 1}: compared {n} codes   (limit 3)")

    print("6. The right code, 20 times at the same moment")
    for r in range(1, 41):
        fresh()
        at_once([("w_check2", BILL, "482913")] * 20)
        if len(released()) > 1:
            print(f"   round {r}: money left the bank {len(released())} times")
            break
    else:
        print("   40 rounds without a double payment. Run it again: this hole needs luck, and a thief has time")


if __name__ == "__main__":
    main()
