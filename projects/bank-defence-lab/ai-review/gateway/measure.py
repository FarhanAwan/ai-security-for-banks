"""Lesson 28: three numbers for a mask: covered, missed, wrongly covered. On the 60 invented messages of testset.py.

    py -X utf8 measure.py              compare the three ways: simple, checked, careful
    py -X utf8 measure.py checked      one way, with every miss and every number that was covered by mistake
"""
import sys

from formats import find
from testset import build

SECRET = ("iban", "cnic", "card", "phone")


def measure(way, messages=None):
    """covered: the whole number is hidden. missed: at least one digit of it is still readable."""
    covered, missed, wrong = [], [], []
    for text, spans in messages or build():
        hits = find(text, way)
        for start, end, kind, style in spans:
            if kind in SECRET:
                whole = any(s <= start and end <= e for s, e, _ in hits)
                (covered if whole else missed).append((kind, style, text[start:end], text))
        for s, e, kind in hits:
            if not any(s < end and start < e and k in SECRET for start, end, k, _ in spans):
                wrong.append((kind, text[s:e], text))
    return covered, missed, wrong


def main():
    if len(sys.argv) > 1:
        covered, missed, wrong = measure(sys.argv[1])
        print(f"missed ({len(missed)}):")
        for kind, style, value, _ in missed: print(f"  {kind:6} {style:9} {value!r}")
        print(f"covered by mistake ({len(wrong)}):")
        for kind, value, text in wrong: print(f"  as {kind:6} {value!r} in: {text}")
        return
    print("way        covered   missed   wrongly covered")
    for way in ("simple", "checked", "careful"):
        covered, missed, wrong = measure(way)
        print(f"{way:9} {len(covered):3} of {len(covered) + len(missed)}   {len(missed):6}   {len(wrong):15}")


if __name__ == "__main__":
    main()
