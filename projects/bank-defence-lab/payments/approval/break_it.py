"""Take out one protection at a time and see which test turns red.

    py -X utf8 break_it.py            all of them, three to six minutes
    py -X utf8 break_it.py 2          only number 2

Your files are not changed: the damaged script lives in a temporary file. At the end the good version is installed again.
"""
import os
import re
import subprocess
import sys
import tempfile

from db import HERE, run_file

COUNT = "UPDATE c SET tries = c.tries + 1"
# what is taken out, [(old text, new text)], a test that must turn red
DAMAGE = [
    ("The tries are not limited", [("      AND  c.tries < (SELECT value FROM pay.setting WHERE name = 'max_tries')\n", "")],
     "test_three_tries_then_closed"),
    ("Count after the comparison", [(COUNT, "UPDATE c SET tries = c.tries"),
                                    ("SET @result = 'wrong';", "BEGIN SET @result = 'wrong'; UPDATE pay.code SET tries = tries + 1 WHERE payment_id = @payment_id; END"),
                                    ("    -- 1. pay for the try, before any comparison\n    UPDATE c SET tries = c.tries\n    FROM   pay.code c JOIN",
                                     "    SELECT @result = 'x' FROM pay.code c JOIN")],
     "test_twenty_wrong_codes_at_once"),
    ("Roll back after a wrong code", [("  COMMIT;                                                      -- also after a wrong code: the try stays paid",
                                       "  IF @result = 'wrong' ROLLBACK; ELSE COMMIT;")], "test_three_tries_then_closed"),
    ("A caller may wrap us in a transaction", [("  IF @@TRANCOUNT > 0 THROW 50012, 'check_code must not run inside another transaction.', 1;\n", "")],
     "test_caller_cannot_take_the_try_back"),
    ("Implicit transactions stay on", [("  SET IMPLICIT_TRANSACTIONS OFF;\n", "")], "test_implicit_transactions"),
    ("A used code stays good", [("      AND  c.used_at IS NULL\n", ""), ("AND code_hash = @hash AND used_at IS NULL", "AND code_hash = @hash"),
                                ("AND p.status = 'waiting'\n", "\n"), (" AND status = 'waiting';", ";")], "test_twenty_right_codes_at_once"),
    ("No expiry", [("      AND  c.used_at IS NULL\n      AND  c.expires_at > SYSUTCDATETIME();", "      AND  c.used_at IS NULL;")], "test_expired"),
    ("The payment may be edited", [("CREATE TRIGGER pay.payment_is_frozen ON pay.payment AFTER UPDATE, DELETE AS\nBEGIN",
                                    "CREATE TRIGGER pay.payment_is_frozen ON pay.payment AFTER UPDATE, DELETE AS\nBEGIN\n  RETURN;")],
     "test_change_between_reading_and_checking"),
    ("A new code gives new tries", [("SET code_hash = @hash, sends", "SET tries = 0, code_hash = @hash, sends")], "test_new_code_gives_no_new_tries"),
    ("No limit per customer", [("        AND  open_tries < (SELECT value FROM pay.setting WHERE name = 'customer_tries');", "        ;")],
     "test_many_payments_one_customer"),
    ("No cooling time", [("AND  NOT (y.added_at", "AND  NOT (1 = 0 AND y.added_at")], "test_new_payee_and_large_amount_waits"),
    ("The application may write to the tables", [("GRANT SELECT ON SCHEMA::pay TO pay_reader;", "GRANT SELECT ON SCHEMA::pay TO pay_reader;\nGRANT SELECT, INSERT, UPDATE ON SCHEMA::pay TO pay_app;")],
     "test_application_has_only_its_doors"),
    ("The hash holds only the code", "service.bind", "test_changed_content_kills_the_code"),
    ("The log line comes after the comparison", [("    INSERT pay.try_log (customer_id, payment_id, result) VALUES (@customer_id, @payment_id, 'started');\n    SET @line = SCOPE_IDENTITY();\n", ""),
                                                 ("    UPDATE pay.try_log SET result = @result WHERE id = @line;", "    INSERT pay.try_log (customer_id, payment_id, result) VALUES (@customer_id, @payment_id, @result);")],
     "test_a_reader_cannot_take_the_try_back"),
]


def damaged(changes):
    with open(os.path.join(HERE, "02_right.sql"), encoding="utf-8") as f:
        text = f.read()
    for old, new in changes:
        if old not in text:
            sys.exit(f"break_it.py no longer fits 02_right.sql: {old[:60]!r}")
        text = text.replace(old, new)
    return text


def run(changes):
    """Run the tests against a damaged copy. Return (names of red tests, number of tests)."""
    env = dict(os.environ)
    with tempfile.TemporaryDirectory() as tmp:
        start = ["-m", "unittest", "-v", "test_approval"]
        if changes == "service.bind":            # this one sits in Python, not in the database
            start = ["-c", "import sys, hashlib, hmac, unittest, service\n"
                           "service.bind = lambda code, p, key: hmac.new(key, code.encode(), hashlib.sha256).digest()\n"
                           "import test_approval\nunittest.main(module=test_approval, argv=['x', '-v'])"]
        else:
            env["APPROVAL_SQL"] = os.path.join(tmp, "damaged.sql")
            with open(env["APPROVAL_SQL"], "w", encoding="utf-8") as f:
                f.write(damaged(changes))
        r = subprocess.run([sys.executable, "-X", "utf8", *start], cwd=HERE, env=env, capture_output=True, text=True, encoding="utf-8")
    ran = re.search(r"Ran (\d+) test", r.stderr)
    return sorted(set(re.findall(r"^(test_\w+) .*\.\.\. (?:FAIL|ERROR)$", r.stderr, re.M))), int(ran.group(1)) if ran else 0


def main():
    only = [int(a) for a in sys.argv[1:]]
    bad = 0
    try:
        for i, (what, changes, must) in enumerate(DAMAGE, 1):
            if only and i not in only:
                continue
            red, ran = run(changes)
            ok = must in red
            bad += not ok
            print(f"{i:2}. {what}\n      {'red' if ok else 'NOT SEEN'}: {', '.join(red) or 'nothing'}  ({ran} tests ran)", flush=True)
    finally:
        run_file("02_right.sql")
    print("Every missing protection was noticed." if not bad else f"{bad} missing protections were NOT noticed.")


if __name__ == "__main__":
    main()
