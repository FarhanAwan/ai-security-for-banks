## Lesson 25: what can the bank's chatbot see and do?

A small support worker with four tools, and a threat model that is held against real tests.
The model is a scripted stand-in: this lab tests the walls around a model, not a model.

    cd ai-review/threat-model
    py -X utf8 worker.py "I was charged twice for my electricity bill."
    py -X utf8 worker.py --wish read_accounts customer=C-102     # you play a fooled model
    py -X utf8 check_threats.py      # each threat with its OWASP number and its test
    py -X utf8 break_it.py           # tears down ten walls, each one must be noticed

What I learned: the customer comes from the sign-in, the amount from the record, and the
model's words are only a wish. A line without a green test is a hope.
