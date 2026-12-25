"""Naive Bayes in 30 lines: count words per desk, then ask which desk fits the words of a new complaint better."""
import math
from collections import Counter


def words(text):
    return text.lower().split()


class Classifier:
    def __init__(self, smoothing=1.0):
        self.smoothing = smoothing              # every word gets this much for free, so that a new word is not "impossible"

    def train(self, rows):
        """rows: pairs (text, label)."""
        self.rows_per_label = Counter(label for _, label in rows)
        self.count = {label: Counter() for label in self.rows_per_label}
        for text, label in rows:
            self.count[label].update(words(text))
        self.vocabulary = {w for c in self.count.values() for w in c}
        self.total = {label: sum(c.values()) for label, c in self.count.items()}
        return self

    def confidence(self, text):
        """A share for each label. Together they are 1."""
        points = {}
        everything = sum(self.rows_per_label.values())
        for label, count in self.count.items():
            p = math.log(self.rows_per_label[label] / everything)
            for w in words(text):
                if w in self.vocabulary:
                    p += math.log((count[w] + self.smoothing) / (self.total[label] + self.smoothing * len(self.vocabulary)))
            points[label] = p
        top = max(points.values())
        share = {label: math.exp(p - top) for label, p in points.items()}
        return {label: s / sum(share.values()) for label, s in share.items()}

    def answer(self, text):
        c = self.confidence(text)
        return max(c, key=c.get)


def right_share(model, rows):
    """How many of these rows (text, label) does the model get right?"""
    return sum(model.answer(text) == label for text, label in rows) / len(rows)
