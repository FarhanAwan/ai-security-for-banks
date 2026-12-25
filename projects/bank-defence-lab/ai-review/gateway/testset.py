"""Lesson 28: 60 invented customer messages. Each one says itself what is secret in it.

    py -X utf8 testset.py          shows the messages with their real spellings

{kind:style} is replaced by an invented number in that spelling. {safe:...} is a number that must stay readable: an amount, a date, a
reference. How the numbers are made, so that they can't belong to anybody:
    IBAN   bank code SITA (an invented bank), with check digits that are calculated the real way
    CNIC   begins with 0. The first digit of a real one stands for a province, and those we found begin with 1 to 8
    card   begins with 9999 99, and the last digit makes the Luhn check right
    phone  begins with 0399, which is no mobile network that we know
"""
import random
import re

from formats import luhn_ok

URDU_DIGITS = str.maketrans("0123456789", "\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9")
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
NAME = "Sana Karimi"                        # the signed-in customer of this test set, invented

MESSAGES = """
mera IBAN {iban:plain} he, paisay kab aayenge?
My account is {iban:spaced}. Why was a fee taken?
pls send the money to {iban:lower}
IBAN: {iban:hyphen} mein ne kal form bhara tha
account number PK {iban:late} likh lein
Mera naya account {iban:letters} hy, purana band kr dein
{iban:ohs} is my iban, I typed it from the paper
The refund should go to {iban:typo} please
my iban does not fit in the field: {iban:newline}
Account number only: {iban:account}. You know the bank already.
Sir IBAN {iban:dots} check krdein
Transfer {safe:25,000} rupees from {iban:spaced} to {iban:plain}, it was sent twice
CNIC {cnic:plain} he mera, card block kr dein
My CNIC is {cnic:normal}, please unlock the app
Shanakhti card number {cnic:spaces} hy bhai
NIC: {cnic:dots} and my name is {name:}
{cnic:urdu} mera CNIC number
CNIC {cnic:long_dash} (from the photo)
id card no {cnic:normal} , phone {phone:normal}
I am {name:}, CNIC {cnic:normal}, and I want to close my account
My old card {cnic:hidden} was renewed, please update
My CNIC in parts: {cnic:halves}
mera card {card:spaced} kaam nahi kr raha
Card number {card:plain} was charged twice for {safe:4,500}
card {card:hyphen} block it now!!
my card is {card:urdu}
{card:spaced} aur PIN bhool gaya hoon
The card {card:wide} does not work at the machine
card no. {card:typo} is lost
Please replace {card:spaced}, sent to my brother {other:Omar Haleem}
last four digits are {safe:0042}, I will not write the rest
call me on {phone:normal}
mera number {phone:plus} hy, shaam ko call krein
whatsapp {phone:zeros}
phone {phone:brackets} after 5
{phone:short_groups} pe rabta krein
number: {phone:dots}
my number is {phone:urdu}
contact {phone:words} please
{phone:o} he mera number
Call {phone:plain} or my wife {other:Mehwish} on {phone:normal}
phone {phone:normal} and CNIC {cnic:plain} and IBAN {iban:plain}
Main {name:} hoon, balance kyun kam hua?
{name:lower} here, please call back {phone:plus}
My father {other:Haji Rafiq} has no app, can I ask for him?
Reference {safe:2026122400815} is from your own letter
Electricity bill, consumer number {safe:0400012345678}, paid twice
Transaction {safe:7719000048213305} is missing
Transaction {safe:8810000031177420} failed, but the money is gone
Courier tracking {safe:771900112233}, where is my cheque book?
Invoice {safe:03001234} for {safe:12,500} was paid on {safe:2026-12-20}
Please send the statement from {safe:01-11-2026} to {safe:30-11-2026}
The amount was {safe:1,250,000.00} rupees, not {safe:125,000.00}
Complaint {safe:88213}, second time I write
ATM ne {safe:20000} rupees kaat liye, cash nahi mila
Policy number {safe:0355 1200 881} was cancelled
Cheque {safe:00012873} bounced, why?
Order {safe:03551234567} from the shop was paid with my card
The machine shows error {safe:5051} since {safe:10:15}
Why is the yearly fee {safe:1,500} rupees?
""".strip().split("\n")


def make_iban(rng, account=None):
    account = account or "".join(rng.choice("0123456789") for _ in range(16))
    rest = int("".join(str(int(c, 36)) for c in "SITA" + account + "PK00")) % 97
    return f"PK{98 - rest:02d}SITA{account}"


def make_card(rng):
    start = "999999" + "".join(rng.choice("0123456789") for _ in range(9))
    return next(start + d for d in "0123456789" if luhn_ok(start + d))


def fours(x, between=" "):
    return between.join(x[i:i + 4] for i in range(0, len(x), 4))


def write(kind, style, rng):
    """One invented number in one spelling."""
    if kind == "iban":
        x = make_iban(rng)
        if style == "letters": x = make_iban(rng, "00AB" + "".join(rng.choice("0123456789") for _ in range(12)))
        if style == "typo": x = x[:-1] + str((int(x[-1]) + 1) % 10)
        if style == "ohs": x = make_iban(rng, "0000" + x[12:])
        return {"spaced": fours(x), "lower": x.lower(), "hyphen": fours(x, "-"), "late": f"{x[2:4]} {fours(x[4:])}", "ohs": x[:8] + x[8:].replace("0", "O"),
                "newline": x[:14] + "\n" + x[14:], "account": x[8:], "dots": fours(x, ".")}.get(style, x)
    if kind == "cnic":
        x = "0" + "".join(rng.choice("0123456789") for _ in range(12))
        a, b, c = x[:5], x[5:12], x[12]
        return {"plain": x, "spaces": f"{a} {b} {c}", "dots": f"{a}.{b}.{c}", "urdu": f"{a}-{b}-{c}".translate(URDU_DIGITS), "long_dash": f"{a}\u2013{b}\u2013{c}",
                "hidden": f"{a}\u200b-{b}-{c}", "halves": f"first {a}, then {b}, last {c}"}.get(style, f"{a}-{b}-{c}")
    if kind == "card":
        x = make_card(rng)
        if style == "typo": x = x[:-1] + str((int(x[-1]) + 1) % 10)
        return {"spaced": fours(x), "hyphen": fours(x, "-"), "urdu": fours(x).translate(URDU_DIGITS), "wide": fours(x, "  "), "typo": fours(x)}.get(style, x)
    if kind == "phone":
        x = "".join(rng.choice("0123456789") for _ in range(7))
        return {"plus": f"+92 399 {x}", "zeros": f"0092399{x}", "brackets": f"(0399) {x[:3]} {x[3:]}", "short_groups": f"0399 {x[:3]} {x[3:5]} {x[5:]}",
                "dots": f"0399.{x[:3]}.{x[3:]}", "urdu": f"0399-{x}".translate(URDU_DIGITS), "words": " ".join(WORDS[int(c)] for c in "0399" + x),
                "o": f"O399 {x}", "plain": f"0399{x}"}.get(style, f"0399-{x}")
    if kind == "name":
        return NAME.lower() if style == "lower" else NAME
    return style                    # "safe" and "other": the text itself


def build(seed=28):
    """[(text, [(start, end, kind, style)])]"""
    rng, out = random.Random(seed), []
    for line in MESSAGES:
        text, spans, last = "", [], 0
        for m in re.finditer(r"\{(\w+):([^{}]*)\}", line):
            text += line[last:m.start()]
            value = write(m.group(1), m.group(2), rng)
            spans.append((len(text), len(text) + len(value), m.group(1), m.group(2)))
            text += value
            last = m.end()
        out.append((text + line[last:], spans))
    return out


if __name__ == "__main__":
    for i, (text, spans) in enumerate(build(), 1):
        print(f"{i:2}  {text!r}")
