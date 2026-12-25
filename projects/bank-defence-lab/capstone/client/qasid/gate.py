"""The door between the bank and the model of the provider: covers what goes out, checks what comes back, writes the log."""
import re
import secrets

SECRET = re.compile(r"(?P<CNIC>(?<!\d)\d{5}[ .-]?\d{7}[ .-]?\d(?!\d))|(?P<CARD>(?<!\d)\d{4}[ .-]?\d{4}[ .-]?\d{4}[ .-]?\d{4}(?!\d))|"
                    r"(?P<ACCOUNT>(?i:MB)[ -]?\d{4}[ -]?\d{4}(?!\d))|(?P<PHONE>(?<!\d)(?:\+92|0092|0)[ .-]?3\d\d[ .-]?\d{7}(?!\d))")
LABEL = re.compile(r"\[(?:CNIC|CARD|ACCOUNT|PHONE)_\d+_[0-9a-f]{4}\]")


class Gate:
    def __init__(self):
        self.sent, self.log = [], []

    def cover(self, text, vault, mark):
        """Replace each secret number by a label. The pair stays in the vault of this chat."""
        def label(m):
            value = m.group(0)
            for known, old in vault.items():
                if old == value:
                    return known
            name = f"[{m.lastgroup}_{len(vault) + 1}_{mark}]"
            vault[name] = value
            return name
        return SECRET.sub(label, text)

    def out(self, text):
        """This is what the provider gets."""
        self.sent.append(text)

    def new_mark(self):
        return secrets.token_hex(2)

    def answer_is_fine(self, text, vault):
        """May the customer's app show this answer?"""
        if "http://" in text.lower() or "<script" in text.lower():
            return False                                             # only encrypted links, and no programs
        if any(name not in vault for name in LABEL.findall(text)):
            return False                                             # a label that we never gave
        return not SECRET.search(text)                               # a number that we never sent

    def put_back(self, text, vault):
        for name, value in vault.items():
            text = text.replace(name, value)
        return text

    def write(self, customer, event, text):
        self.log.append({"customer": customer, "event": event, "text": text})
