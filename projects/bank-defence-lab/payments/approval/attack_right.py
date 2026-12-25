"""The same six attacks against the right version.   py -X utf8 attack_right.py"""
import threading
import time

from db import connect, run_file, short
from service import BILL, MINE, STRANGER, Service, fill


def at_once(pid, codes):
    services, out = [Service() for _ in codes], [None] * len(codes)
    gate = threading.Barrier(len(codes))

    def one(i):
        gate.wait()
        try: out[i] = services[i].check(501, pid, codes[i])
        except Exception as ex: out[i] = short(ex)
    threads = [threading.Thread(target=one, args=(i,)) for i in range(len(codes))]
    for t in threads: t.start()
    for t in threads: t.join()
    for s in services: s.con.close()
    return {a: out.count(a) for a in sorted(set(out))}


def main():
    run_file("02_right.sql")
    admin = connect()
    fill(admin)
    s = Service()

    def paid(amount=1500):
        admin.execute("UPDATE pay.customer SET open_tries = 0")
        pid = s.new_payment(501, MINE, BILL, amount)
        s.send(501, pid)
        return pid, s.phone[-1][0]

    def wrong(code, i): return f"{(int(code) + i) % 1_000_000:06d}"

    print("1. Read the table")
    pid, code = paid()
    row = connect("pay_reader").execute("SELECT code_hash FROM pay.code WHERE payment_id = ?", pid).fetchone()
    print(f"   the report user sees: {row.code_hash.hex()[:32]}...")

    print("2. Use the code of the small bill for a large payment")
    big, _ = paid(45000)
    print("  ", s.check(501, big, code))

    print("3. Change the payee after the code was sent")
    try: admin.execute("UPDATE pay.payment SET to_account = ? WHERE payment_id = ?", STRANGER, pid)
    except Exception as ex: print("  ", short(ex))

    print("4. Wrong codes, one after the other")
    pid, code = paid()
    print("  ", [s.check(501, pid, wrong(code, i)) for i in range(1, 6)])
    print("   and now the right one:", s.check(501, pid, code))

    print("5. 50 wrong codes at the same moment")
    for r in range(3):
        pid, code = paid()
        print(f"   round {r + 1}:", at_once(pid, [wrong(code, i + 1) for i in range(50)]))

    print("6. The right code, 20 times at the same moment")
    for r in range(5):
        pid, code = paid()
        out = at_once(pid, [code] * 20)
        n = admin.execute("SELECT COUNT(*) FROM pay.released WHERE payment_id = ?", pid).fetchval()
        print(f"   round {r + 1}:", out, f" money left {n} time")

    print("And an honest customer who types one digit wrong")
    pid = s.new_payment(502, "PK00SITA0000000000000077", BILL, 2300)
    s.send(502, pid)
    code = s.phone[-1][0]
    print("  ", [s.check(502, pid, wrong(code, 1)), s.check(502, pid, code)])


if __name__ == "__main__":
    main()
