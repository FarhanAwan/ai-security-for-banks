"""Lesson 29: read the workflow file as GitHub would, and look for the small things that make a gate useless. It does not run it.

    py -X utf8 check_workflow.py                       checks ai-redteam.yml
    py -X utf8 check_workflow.py other-file.yml

Needs PyYAML (installed on this laptop).
"""
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent                    # the top folder of the repository bank-defence-lab


def problems(text):
    w = yaml.safe_load(text)
    if not isinstance(w, dict): return ["this is no workflow"]
    out = []
    on = w.get("on", w.get(True))               # YAML 1.1 reads the word on as "true". GitHub doesn't, PyYAML does
    if not isinstance(on, dict) or "pull_request" not in on: out.append("it doesn't run at every proposed change (pull_request)")
    if isinstance(on, dict) and "pull_request_target" in on: out.append("pull_request_target gives a stranger's change our rights")
    if w.get("permissions") != {"contents": "read"}: out.append("permissions must be: contents: read")
    if not w.get("jobs"): out.append("there is no job")
    commands = []
    for name, job in (w.get("jobs") or {}).items():
        for part in [job] + job.get("steps", []):
            if part.get("continue-on-error"): out.append(f"{name}: continue-on-error makes a red test green")
            if "if" in part: out.append(f"{name}: a condition can skip it, and a skipped job counts as passed")
            if "permissions" in part: out.append(f"{name}: it takes its own permissions")
        if "timeout-minutes" not in job: out.append(f"{name}: no time limit")
        for step in job.get("steps", []):
            if "uses" in step and not re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", step["uses"]):
                out.append(f"{name}: {step['uses']} is not fixed to a full commit number")
            if "run" in step:
                commands.append(step["run"])
                if re.search(r"[|;\n]|(?<!&)&(?!&)|set \+e", step["run"].strip()): out.append(f"{name}: the command can hide the exit code: {step['run']}")
    files = [f for c in commands for f in re.findall(r"[\w./-]+\.py", c)]
    out += [f"this file does not exist: {f}" for f in files if not (PROJECT / f).exists()]
    if not any(c.split()[-1].endswith("ci/run.py") for c in commands): out.append("no step runs all attacks (ci/run.py without a filter)")
    return out


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "ai-redteam.yml"
    found = problems(path.read_text(encoding="utf-8"))
    for f in found: print("  RED  ", f)
    print(f"{path.name}: {len(found)} problem(s)" if found else f"{path.name}: valid YAML, and none of the known mistakes. It was read, not run.")
    sys.exit(1 if found else 0)
