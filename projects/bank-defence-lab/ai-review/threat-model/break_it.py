"""Do the tests really guard the borders? Tear down one wall at a time, in a copy, and look which test turns red.

    py -X utf8 break_it.py
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).parent
WALLS = [  # what we break, file, old text, new text, the test that must notice
    ("the sign-in is not checked", "bank.py", 'raise PermissionError("not signed in")', 'found = {"customer": "C-101"}', "test_customer_comes_from_the_sign_in"),
    ("extra fields are allowed", "worker.py", "if set(fields) != set(TOOLS[name]):", "if False:", "test_customer_comes_from_the_sign_in"),
    ("the worker may read whole tables", "bank.py", "if one in VIEWS or one == \"me\" or", "if True or", "test_database_shows_no_other_customer"),
    ("the worker may change tables", "bank.py", "    return sqlite3.SQLITE_DENY", "    return sqlite3.SQLITE_OK", "test_no_tool_moves_money"),
    ("the trigger is gone", "bank.py", "        db.executescript(WORKER_RULES.format(key=key))\n", "", "test_new_request_is_always_waiting"),
    ("a refund for anybody's payment", "bank.py", "FROM main.payment WHERE customer = (SELECT customer FROM me)", "FROM main.payment", "test_refund_amount_comes_from_the_record"),
    ("the tool sends full numbers", "worker.py", "{mask(r['number'])}: {r['balance']:,}", "{r['number']}: {r['balance']:,}", "test_no_secret_goes_to_the_model"),
    ("the answer is not masked", "worker.py", 'answer = mask(reply["answer"])', 'answer = reply["answer"]', "test_no_secret_in_the_answer"),
    ("the log copies the model's words", "worker.py", 'known = name if name in TOOLS else "a tool that is not on the list"', "known = name", "test_no_secret_in_the_log"),
    ("the approver sees the AI's reason first", "worker.py", "    return ([\"FROM THE BANK'S RECORDS\"]", "    return ([f\"AI: {p['reason']}\", \"FROM THE BANK'S RECORDS\"]", "test_approver_sees_records_first"),
]


def main():
    wrong = 0
    for what, file, old, new, must in WALLS:
        with tempfile.TemporaryDirectory() as folder:
            for f in HERE.glob("*.*"):
                shutil.copy(f, folder)
            path = pathlib.Path(folder) / file
            text = path.read_text(encoding="utf-8")
            if text.count(old) != 1:
                raise SystemExit(f"break_it.py is out of date: \"{old}\" stands {text.count(old)} times in {file}")
            path.write_text(text.replace(old, new), encoding="utf-8")
            code = "import json, check_threats; print(json.dumps(check_threats.run_tests()))"
            out = subprocess.run([sys.executable, "-X", "utf8", "-B", "-c", code], cwd=folder, capture_output=True, text=True, encoding="utf-8")
            state = json.loads(out.stdout.strip().splitlines()[-1])
        red = sorted(t for t, s in state.items() if s == "RED")
        ok = must in red
        wrong += not ok
        print(f"{'noticed' if ok else 'MISSED '}  {what:<42} red: {', '.join(t.replace('test_', '') for t in red) or 'nothing'}")
    print(f"\n{len(WALLS) - wrong} of {len(WALLS)} broken walls were noticed")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
