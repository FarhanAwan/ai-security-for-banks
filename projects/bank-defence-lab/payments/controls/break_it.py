"""Take out one control at a time and see which test turns red.

    py -X utf8 break_it.py            all of them, a few minutes
    py -X utf8 break_it.py 3          only number 3

Your files are not changed: the damaged script lives in a temporary file. At the end the good version is installed again.
"""
import os
import re
import subprocess
import sys
import tempfile

from db import HERE, run_file

# what is taken out, [(old text, new text)], a test that must turn red
DAMAGE = [
    ("The procedure does not compare the persons", [("      AND  @wrote_it = 0\n", "")], "test_two_logins_are_one_person"),
    ("Only the last maker counts", [("      AND  @wrote_it = 0\n", "      AND  made_by <> @me\n")], "test_everybody_who_wrote_it_is_a_maker"),
    ("The table does not compare the persons", [("  CONSTRAINT two_people     CHECK (approved_by <> made_by),", "  CONSTRAINT two_people     CHECK (1 = 1),")],
     "test_the_table_itself_refuses"),
    ("Logins are compared, not persons", [("(9, N'Night job');", "(9, N'Night job'), (4, N'Omar');"), ("('ctl_omar_admin', 3)", "('ctl_omar_admin', 4)")],
     "test_two_logins_are_one_person"),
    ("A changed request keeps its approval", [("made_at = SYSUTCDATETIME(), approved_by = NULL, approved_at = NULL", "made_at = SYSUTCDATETIME()")],
     "test_change_removes_the_approval"),
    ("A changed request keeps its first maker", [("SET    made_by = ctl.me(), made_at", "SET    made_at")], "test_who_changes_becomes_the_maker"),
    ("The checker does not say what they saw", [("AND  account = @account_seen AND new_limit = @limit_seen;", ";")], "test_checker_approves_only_what_they_saw"),
    ("UPDATE on the whole table, not on two columns", [("GRANT UPDATE ON ctl.request (new_limit, reason) TO ctl_maker;", "GRANT UPDATE ON ctl.request TO ctl_maker;")],
     "test_rights"),
    ("Refused tries are not written down", [("    EXEC ctl.write_log 'approve', @target, @detail, @result;", "    IF @result = 'approved' EXEC ctl.write_log 'approve', @target, @detail, @result;")],
     "test_refused_try_is_written_down"),
    ("The log can be edited", [("ON ctl.admin_log INSTEAD OF UPDATE, DELETE AS\nBEGIN\n  THROW 50031, 'The log only grows.', 1;", "ON ctl.admin_log AFTER UPDATE, DELETE AS\nBEGIN\n  RETURN;")],
     "test_log_only_grows"),
    ("Two writers may take the same last line", [(" WITH (UPDLOCK, HOLDLOCK)", "")], "test_chain_after_parallel_writing"),
    ("One column is not in the hash", [(" + ctl.part(@detail) + ctl.part(@result);", " + ctl.part(N'') + ctl.part(@result);")], "test_every_column_is_in_the_hash"),
    ("A caller may take the refusal back", [("  IF @@TRANCOUNT > 0 THROW 50033, 'approve must not run inside another transaction.', 1;\n", "")], "test_refused_try_cannot_be_taken_back"),
    ("No lock before the look into the log", [("ctl.request WITH (UPDLOCK) WHERE", "ctl.request WITH (NOLOCK) WHERE")], "test_change_while_the_checker_waits"),
]


def damaged(changes):
    with open(os.path.join(HERE, "02_controls.sql"), encoding="utf-8") as f:
        text = f.read()
    for old, new in changes:
        if old not in text:
            sys.exit(f"break_it.py no longer fits 02_controls.sql: {old[:60]!r}")
        text = text.replace(old, new)
    return text


def run(changes):
    """Run the tests against a damaged copy. Return (names of red tests, number of tests)."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "damaged.sql")
        with open(path, "w", encoding="utf-8") as f:
            f.write(damaged(changes))
        r = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "-v", "test_controls"], cwd=HERE, env=dict(os.environ, CONTROLS_SQL=path),
                           capture_output=True, text=True, encoding="utf-8")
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
        run_file("02_controls.sql")
    print("Every missing control was noticed." if not bad else f"{bad} missing controls were NOT noticed.")


if __name__ == "__main__":
    main()
