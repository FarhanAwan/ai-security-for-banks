"""Your turn: ten payments of 49,000 to a payee who was added a minute ago.   py -X utf8 check_turn.py"""
import threading

from db import connect, run_file, short
from service import MINE, STRANGER, Service, fill


def main():
    run_file("02_right.sql")
    admin = connect()
    fill(admin)
    s = Service()
    one_by_one = [s.send(501, s.new_payment(501, MINE, STRANGER, 49000)) for _ in range(10)]
    print("one after the other:", one_by_one.count("sent"), "codes sent,", one_by_one.count("wait"), "wait")

    services, sent = [Service() for _ in range(10)], []
    for _ in range(10):
        admin.execute("UPDATE pay.payment SET status = 'cancelled'")
        ids = [s.new_payment(501, MINE, STRANGER, 49000) for _ in range(10)]
        out, gate = [None] * 10, threading.Barrier(10)

        def one(i):
            gate.wait()
            try: out[i] = services[i].send(501, ids[i])
            except Exception as ex: out[i] = short(ex)
        threads = [threading.Thread(target=one, args=(i,)) for i in range(10)]
        for t in threads: t.start()
        for t in threads: t.join()
        sent.append(out.count("sent"))
    print("at the same moment, codes sent in 10 rounds:", sent)


if __name__ == "__main__":
    main()
