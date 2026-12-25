## Lesson 22: an analyst that shows its evidence

One case, one question to a model, then a check in plain code. Each claim names a log line,
a field and a value, and the check opens the line. "Harmless" needs a record that covers
every alert. Any doubt goes to a person.

    $env:SENTINEL_MODEL = "fake:good"
    py -X utf8 -m sentinel.triage.triage --table              # eight FAKES on six cases
    py -X utf8 -m sentinel.triage.triage --table --no-check   # the same without the check
    py -X utf8 -m sentinel.triage.play                        # you are the analyst

The fakes are a few lines of Python that go wrong on purpose. They test the check and say
nothing about real models. Without the check: 2 wrong closures, one of
them an attack. With it: 0.

What I learned: a check can prove that a fact is true, not that a conclusion is wise.
