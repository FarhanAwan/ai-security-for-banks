## Lesson 29: a red team that never forgets

Every known attack on the workers of lessons 25 to 28 runs with one command. The models are
stand-ins that always obey the attacker, so green means that the walls held.

    cd ai-review/ci
    py -X utf8 run.py                     # exit code 0 = go on, 1 = stop
    py -X utf8 run.py --plant no-mask     # open a hole in a copy, must be red
    py -X utf8 run.py --test-the-tests    # all planted holes
    py -X utf8 tries.py 2 100
    py -X utf8 governance.py
    py -X utf8 check_workflow.py
    py -X utf8 -m unittest test_ci

The rule: every try of every attack must hold. A crash or a missing test is red too.

Not proved: how often a real model is fooled (none was asked), and the workflow at GitHub
(the file was checked, not run). For two of the thirteen attacks no hole is planted yet.
