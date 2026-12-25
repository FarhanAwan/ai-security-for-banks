"""Lesson 28: find Pakistani account, card, identity and phone numbers in a message, also when they are written strangely.

    py -X utf8 formats.py "my iban is PK36 SITA 0000 0011 2345 6702"        what is found in one text

Three ways to look, so that you can compare them (measure.py):
    simple    the four patterns that most people write first
    checked   other digits and dashes are tidied, check digits are calculated (the gateway uses this one)
    careful   like checked, and every other run of 10 or more digits is covered too
"""
import re
import sys
import unicodedata

GAP = r"[\s.\-/_]*"
WRAP = r"(?:-?[ \t]*\n[ \t]*)?"                                 # a line that ends in the middle of a number

DIGIT = r"\d"

SIMPLE = [("IBAN", re.compile(r"PK\d{2}[A-Z]{4}\d{16}")),
          ("CNIC", re.compile(r"\d{5}-\d{7}-\d")),
          ("CARD", re.compile(r"\d{4} \d{4} \d{4} \d{4}")),
          ("PHONE", re.compile(r"03\d{2}-?\d{7}"))]

IBAN_START = rf"PK{GAP}\d{GAP}\d(?:{GAP}[A-Za-z]){{4}}"
IBAN = re.compile(IBAN_START + rf"(?:{GAP}[0-9Oo]){{16}}(?!\d)", re.I)                            # the account part is digits: always covered
IBAN_LETTERS = re.compile(IBAN_START + rf"(?:{GAP}[A-Za-z0-9]){{16}}(?!\d)", re.I)                # with letters: if half of it is digits, else it is a sentence
IBAN_LENGTH = re.compile(IBAN_START + rf"(?:{GAP}[0-9Oo]){{10,20}}", re.I)                        # some signs too few or too many
RUN = re.compile(rf"\d(?:{GAP}\d)*")                                                            # digits with nothing but gaps between them
CNIC = re.compile(rf"(?<!\d){WRAP.join([DIGIT] * 5)}{GAP}{WRAP.join([DIGIT] * 7)}{GAP}\d(?!\d)")
CNIC_FOURS = re.compile(r"(?<!\d)\d{4}(?:[\s.\-/_]\d{4}){2}[\s.\-/_]\d(?!\d)")                   # written in fours, as on a card
PHONE = re.compile(rf"(?<!\d)\(?(?:\+{GAP}92|0092|92|0){GAP}\(?0?\)?{GAP}3\d{{2}}\)?(?:{GAP}\d){{7}}(?!\d)")
LONG = re.compile(rf"(?<![A-Za-z0-9])\+?\d(?:{GAP}\d){{9,}}(?![A-Za-z])")


def invisible(c):
    """Signs that steer the text and show nothing. Phones and office programs put them around copied numbers."""
    return unicodedata.category(c) == "Cf"


def tidy(text):
    """The same text with plain digits, plain dashes and no invisible characters, plus the old place of each character."""
    out, place = [], []
    for i, c in enumerate(text):
        if invisible(c):
            continue
        if c.isdecimal(): c = str(int(c))           # Urdu and Arabic digits become 0 to 9
        elif c == "\u2212" or unicodedata.category(c) == "Pd": c = "-"          # every kind of dash, and the minus sign
        out.append(c)
        place.append(i)
    return "".join(out), place


def only_signs(text):
    """Letters and digits without anything between them."""
    return "".join(c for c in tidy(text)[0] if c.isalnum()).upper()


def iban_ok(text):
    """The check that every bank does: first four signs to the end, letters become numbers (A is 10), the rest of a division by 97 is 1."""
    t = only_signs(text)
    if not re.fullmatch(r"PK\d{2}[A-Z]{4}[A-Z0-9]{16}", t):
        return False
    return int("".join(str(int(c, 36)) for c in t[4:] + t[:4])) % 97 == 1


def luhn_ok(text):
    """The check of card numbers: from the right, double every second digit (16 counts as 1 + 6), the sum must end in 0."""
    total = 0
    for i, c in enumerate(reversed([int(c) for c in only_signs(text) if c.isdigit()])):
        total += sum(divmod(c * 2, 10)) if i % 2 else c
    return total % 10 == 0


def cards(plain):
    """Places of 15 to 19 digits that pass the Luhn check, also when an expiry date or a second number stands right behind."""
    for run in RUN.finditer(plain):
        parts = [(run.start() + m.start(), run.start() + m.end()) for m in re.finditer(r"\d+", run.group())]
        for i, (start, _) in enumerate(parts):
            for _, end in parts[i:]:
                n = sum(c.isdigit() for c in plain[start:end])
                if n > 19: break
                if n > 14 and luhn_ok(plain[start:end]): yield start, end


def find(text, way="checked"):
    """[(start, end, kind)] in the order of the text, never overlapping."""
    if way == "simple":
        hits = [(m.start(), m.end(), kind) for kind, pattern in SIMPLE for m in pattern.finditer(text)]
    else:
        plain, place = tidy(text)
        found = [(*m.span(), "IBAN") for m in IBAN.finditer(plain)]              # also with wrong check digits: a typo still shows the account
        found += [(*m.span(), "IBAN") for m in IBAN_LETTERS.finditer(plain) if iban_ok(m.group()) or sum(c.isdigit() for c in m.group()) >= 10]
        begun = {start for start, _, _ in found}
        found += [(*m.span(), "IBAN") for m in IBAN_LENGTH.finditer(plain) if m.start() not in begun]
        found += [(start, end, "CARD") for start, end in cards(plain)]
        found += [(*m.span(), "CNIC") for pattern in (CNIC, CNIC_FOURS) for m in pattern.finditer(plain)]
        found += [(*m.span(), "PHONE") for m in PHONE.finditer(plain)]
        if way == "careful":
            found += [(*m.span(), "NUMBER") for m in LONG.finditer(plain)]
        hits = [(place[start], place[end - 1] + 1, kind) for start, end, kind in found]
    kept = []
    for start, end, kind in hits:                       # two that overlap become one: the first kind gives the name, and no digit stays outside
        for other in [k for k in kept if start < k[1] and k[0] < end]:
            kept.remove(other)
            start, end, kind = min(start, other[0]), max(end, other[1]), other[2]
        kept.append((start, end, kind))
    return sorted(kept)


if __name__ == "__main__":
    text = " ".join(sys.argv[1:]) or sys.exit(__doc__)
    for start, end, kind in find(text):
        note = {"IBAN": "check digits right" if iban_ok(text[start:end]) else "check digits WRONG: a typo?", "CARD": "Luhn check right"}.get(kind, "")
        print(f"  {kind:6} {text[start:end]!r}  {note}")
    if not find(text):
        print("  nothing found")
